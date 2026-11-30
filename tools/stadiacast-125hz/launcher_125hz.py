"""Patched entry point for stadiacast (1.2.0 / 1.4.0+) enabling 125 Hz Wi-Fi mode
and restoring Capture / Assistant button functionality on Windows.

Stock stadiacast sends DisplayToController #8 (StartGame) but never sends
DisplayToController #4 (focus_game), leaving the Stadia controller firmware in
FOCUS_MENU (YetiMenuPollMs = 50 ms / 20 Hz) over the display link instead of
switching to FOCUS_GAME (game session UDP input at 125 Hz / 8 ms).

This wrapper applies runtime patches before invoking stadiacast.cli.main():
1. Send DisplayToController #4 (focus_game) once StartGame succeeds (code == 0).
2. Deduplicate redundant historical events in InputMessageSeries by
   (session_id, gamepad_id, t_us) and reset tracking cleanly on session reset.
3. Preserve omitted sparse-delta fields in GamepadMessage_V2 via HasField(),
   preventing constant stick axes from snapping to 0 when only another axis moves.
4. While the 125 Hz game session is active, prevent display-link rpc_input
   reports from overwriting sticks/triggers/buttons on ViGEm while preserving
   the Stadia (Xbox Guide) button bit.
5. On Windows, restore Capture and Assistant buttons (which have no XInput bits):
   - Capture short press (< 0.6 s): Win + PrtScn (save screenshot)
   - Capture long press (>= 0.6 s): Win + Alt + R (toggle Game Bar recording)
   - Assistant: native Push-to-Talk in --mic ptt mode; Mic Mute/Unmute toggle
     when mic is configured in --mic on/off mode; Win + H (voice typing) when
     no mic output is enabled.
"""

import asyncio
import contextlib
import ctypes
from ctypes import wintypes
import dataclasses
import sys
import threading
import time


# ---- Windows SendInput helper for Capture / Assistant / Fn hotkeys ----------------
_VK_LWIN = 0x5B
_VK_MENU = 0x12
_VK_SNAPSHOT = 0x2C
_VK_H = 0x48
_VK_R = 0x52
_VK_VOLUME_MUTE = 0xAD
_VK_VOLUME_DOWN = 0xAE
_VK_VOLUME_UP = 0xAF
_VK_MEDIA_NEXT = 0xB0
_VK_MEDIA_PREV = 0xB1
_VK_MEDIA_PLAY_PAUSE = 0xB3
_EXTENDED_VKS = frozenset({
    _VK_LWIN, _VK_SNAPSHOT, _VK_VOLUME_MUTE, _VK_VOLUME_DOWN,
    _VK_VOLUME_UP, _VK_MEDIA_NEXT, _VK_MEDIA_PREV, _VK_MEDIA_PLAY_PAUSE,
})


def _send_win_hotkey(*vks):
    """Send a simultaneous key chord (press all in order, release in reverse) on Windows."""
    if sys.platform != "win32" or not vks:
        return False

    class _MOUSEINPUT(ctypes.Structure):
        _fields_ = [
            ("dx", wintypes.LONG),
            ("dy", wintypes.LONG),
            ("mouseData", wintypes.DWORD),
            ("dwFlags", wintypes.DWORD),
            ("time", wintypes.DWORD),
            ("dwExtraInfo", ctypes.c_size_t),
        ]

    class _KEYBDINPUT(ctypes.Structure):
        _fields_ = [
            ("wVk", wintypes.WORD),
            ("wScan", wintypes.WORD),
            ("dwFlags", wintypes.DWORD),
            ("time", wintypes.DWORD),
            ("dwExtraInfo", ctypes.c_size_t),
        ]

    class _HARDWAREINPUT(ctypes.Structure):
        _fields_ = [
            ("uMsg", wintypes.DWORD),
            ("wParamL", wintypes.WORD),
            ("wParamH", wintypes.WORD),
        ]

    class _INPUT_UNION(ctypes.Union):
        _fields_ = [("mi", _MOUSEINPUT), ("ki", _KEYBDINPUT), ("hi", _HARDWAREINPUT)]

    class _INPUT(ctypes.Structure):
        _fields_ = [("type", wintypes.DWORD), ("union", _INPUT_UNION)]

    user32 = ctypes.windll.user32
    down_arr = (_INPUT * len(vks))()
    up_arr = (_INPUT * len(vks))()
    for i, vk in enumerate(vks):
        ext = 0x0001 if vk in _EXTENDED_VKS else 0
        scan = user32.MapVirtualKeyW(vk, 0) & 0xFF
        down_arr[i].type = 1  # INPUT_KEYBOARD
        down_arr[i].union.ki = _KEYBDINPUT(wVk=vk, wScan=scan, dwFlags=ext, time=0, dwExtraInfo=0)
    for i, vk in enumerate(reversed(vks)):
        ext = 0x0001 if vk in _EXTENDED_VKS else 0
        scan = user32.MapVirtualKeyW(vk, 0) & 0xFF
        up_arr[i].type = 1  # INPUT_KEYBOARD
        up_arr[i].union.ki = _KEYBDINPUT(wVk=vk, wScan=scan, dwFlags=ext | 0x0002, time=0, dwExtraInfo=0)

    def _fire():
        user32.SendInput(len(down_arr), down_arr, ctypes.sizeof(_INPUT))
        time.sleep(0.035)
        user32.SendInput(len(up_arr), up_arr, ctypes.sizeof(_INPUT))

    threading.Thread(target=_fire, daemon=True).start()
    return True


def _install_125hz_patch():
    import stadiacast.controller as _cs
    import stadiacast.game_session as _gs
    import stadiacast.gamepad as _gp
    import stadiacast.input_protocol as _ip
    import stadiacast.virtual_gamepad as _vg

    # 1. Request focus_game once StartGame succeeds (code == 0)
    _orig_start = _gs.GameSession.on_start_game_response

    def _on_start_game_response(self, ticket, rpc):
        _orig_start(self, ticket, rpc)
        if (rpc.get("code") or 0) == 0:
            msg = self.protos.DisplayToController()
            msg.focus_game.SetInParent()
            ft = self.ctl.send_rpc("request", msg, purpose="focus_game")
            self.log("game_focus_requested", key=self.state.get("key"), ticket=ft)

    _orig_gs_reset = _gs.GameSession.reset

    def _gs_reset(self):
        _orig_gs_reset(self)
        dedup = getattr(self.input, "_dedup_t_us", None)
        if dedup is not None:
            dedup.clear()

    _gs.GameSession.on_start_game_response = _on_start_game_response
    _gs.GameSession.reset = _gs_reset

    # 2 & 3. Deduplicate replayed history frames and preserve sparse-delta fields
    _orig_slim = _ip.InputDecoder._slim

    def _dedup_slim(self, slim, series):
        if slim.HasField("gamepad_message_v2"):
            key = (series.session_id, slim.gamepad_message_v2.id)
            t_us = series.base_timestamp_us + slim.relative_time_us
            seen = getattr(self, "_dedup_t_us", None)
            if seen is None:
                seen = {}
                self._dedup_t_us = seen
            prev_t = seen.get(key)
            if prev_t is not None and t_us <= prev_t:
                return None
            seen[key] = t_us
        return _orig_slim(self, slim, series)

    def _sparse_gamepad_v2(self, g, base):
        ev = dict(base)
        st = self.gamepads.setdefault(g.id, _ip.GamepadTracker())
        buttons = g.buttons if g.HasField("buttons") else st.buttons
        axes = {
            "lx": g.axis_left_x if g.HasField("axis_left_x") else st.lx,
            "ly": g.axis_left_y if g.HasField("axis_left_y") else st.ly,
            "rx": g.axis_right_x if g.HasField("axis_right_x") else st.rx,
            "ry": g.axis_right_y if g.HasField("axis_right_y") else st.ry,
            "lt": g.trigger_left if g.HasField("trigger_left") else st.lt,
            "rt": g.trigger_right if g.HasField("trigger_right") else st.rt,
        }
        ev.update(type="gamepad", version=2, id=g.id, buttons=f"0x{buttons:08x}")
        if g.HasField("device_presence"):
            ev["device_presence"] = g.device_presence
        if g.HasField("device_type"):
            ev["device_type"] = self.protos.enum_name(
                f"{_ip.PKG_STREAMING}.GamepadMessage_V2.Type", g.device_type
            )
        if g.HasField("registration_info"):
            ev["registration_info"] = self.protos.to_dict(g.registration_info)
        self._diff(st, buttons, axes, ev)
        return ev

    _ip.InputDecoder._slim = _dedup_slim
    _ip.InputDecoder._gamepad_v2 = _sparse_gamepad_v2

    # 4. Prevent rpc_input from clobbering active 125 Hz game session input on ViGEm,
    #    apply Assistant >= 1.0s Fn combos on game-channel frames, and support Xbox/PS4 mode.
    _orig_vg_on_event = _vg.VirtualGamepads.on_event
    _orig_vg_release = _vg.VirtualGamepads.release
    _orig_vg_close = _vg.VirtualGamepads.close
    stadia_mask = int(_gp.Button.STADIA)
    _ast_states = {}  # label -> {"held": bool, "down_at": float, "fn_used": bool, "prev_btns": int}
    _ds4_pads = {}    # label -> vgamepad.VDS4Gamepad
    _last_modes = {}  # label -> "xbox" | "ps4"

    def _pulse_wifi_mode(vg_self, label, mode):
        try:
            loop = asyncio.get_running_loop()
        except RuntimeError:
            return

        def _worker():
            pulses = 2 if mode == "ps4" else 1
            for idx in range(pulses):
                with contextlib.suppress(Exception):
                    loop.call_soon_threadsafe(vg_self._rumble, label, 150, 110)
                time.sleep(0.11)
                with contextlib.suppress(Exception):
                    loop.call_soon_threadsafe(vg_self._rumble, label, 0, 0)
                if idx + 1 < pulses:
                    time.sleep(0.09)

        threading.Thread(target=_worker, daemon=True).start()

    def _read_gamepad_mode():
        try:
            with open(r"D:\google stadia\gamepad_mode.txt", "r", encoding="utf-8") as f:
                m = f.read().strip().lower()
                if m in ("ps4", "ds4"):
                    return "ps4"
        except OSError:
            pass
        return "xbox"

    def _apply_ds4_event(pad, btns_int, axes, triggers):
        up = bool(btns_int & int(_gp.Button.DPAD_UP))
        dn = bool(btns_int & int(_gp.Button.DPAD_DOWN))
        lf = bool(btns_int & int(_gp.Button.DPAD_LEFT))
        rt = bool(btns_int & int(_gp.Button.DPAD_RIGHT))
        if up and rt: d_nib = 1
        elif dn and rt: d_nib = 3
        elif dn and lf: d_nib = 5
        elif up and lf: d_nib = 7
        elif up: d_nib = 0
        elif rt: d_nib = 2
        elif dn: d_nib = 4
        elif lf: d_nib = 6
        else: d_nib = 8

        l2 = max(0, min(255, int(triggers.get("l", axes.get("lt", 0)))))
        r2 = max(0, min(255, int(triggers.get("r", axes.get("rt", 0)))))

        wb = d_nib
        if btns_int & int(_gp.Button.X): wb |= 1 << 4
        if btns_int & int(_gp.Button.A): wb |= 1 << 5
        if btns_int & int(_gp.Button.B): wb |= 1 << 6
        if btns_int & int(_gp.Button.Y): wb |= 1 << 7
        if btns_int & int(_gp.Button.L1): wb |= 1 << 8
        if btns_int & int(_gp.Button.R1): wb |= 1 << 9
        if l2 > 15: wb |= 1 << 10
        if r2 > 15: wb |= 1 << 11
        if btns_int & int(_gp.Button.OPTIONS): wb |= 1 << 12
        if btns_int & int(_gp.Button.MENU): wb |= 1 << 13
        if btns_int & int(_gp.Button.L3): wb |= 1 << 14
        if btns_int & int(_gp.Button.R3): wb |= 1 << 15

        lx = int(axes.get("lx", 0))
        ly = int(axes.get("ly", 0))
        rx = int(axes.get("rx", 0))
        ry = int(axes.get("ry", 0))
        pad.report.bThumbLX = max(0, min(255, (lx + 32768) >> 8))
        pad.report.bThumbLY = max(0, min(255, (32767 - ly) >> 8))
        pad.report.bThumbRX = max(0, min(255, (rx + 32768) >> 8))
        pad.report.bThumbRY = max(0, min(255, (32767 - ry) >> 8))
        pad.report.wButtons = wb
        pad.report.bSpecial = 1 if (btns_int & stadia_mask) else 0
        pad.report.bTriggerL = l2
        pad.report.bTriggerR = r2
        pad.update()

    def _process_game_fn(label, btns_int):
        st = _ast_states.get(label)
        if not st:
            return btns_int
        now = time.monotonic()
        fn_ready = st["held"] and (now - st["down_at"]) >= 1.0
        prev_b = st.get("prev_btns", 0)
        st["prev_btns"] = btns_int
        if not fn_ready:
            return btns_int
        rising = btns_int & ~prev_b
        fn_map = (
            (int(_gp.Button.DPAD_UP), _VK_VOLUME_UP),
            (int(_gp.Button.DPAD_DOWN), _VK_VOLUME_DOWN),
            (int(_gp.Button.DPAD_LEFT), _VK_MEDIA_PREV),
            (int(_gp.Button.DPAD_RIGHT), _VK_MEDIA_NEXT),
            (int(_gp.Button.A), _VK_MEDIA_PLAY_PAUSE),
            (int(_gp.Button.B), _VK_VOLUME_MUTE),
        )
        for mask, vk in fn_map:
            if rising & mask:
                st["fn_used"] = True
                _send_win_hotkey(vk)
        suppress = (
            int(_gp.Button.DPAD_UP) | int(_gp.Button.DPAD_DOWN)
            | int(_gp.Button.DPAD_LEFT) | int(_gp.Button.DPAD_RIGHT)
            | int(_gp.Button.A) | int(_gp.Button.B)
        )
        return btns_int & ~suppress

    def _merged_vg_on_event(self, ev):
        label = str(ev.get("controller") or "")
        if self.kind == "vigem" and not self._closed and label and label not in self._failed and "axes" in ev:
            game_states = getattr(self, "_last_game_states", None)
            if game_states is None:
                game_states = {}
                self._last_game_states = game_states
            stadia_map = getattr(self, "_stadia_held", None)
            if stadia_map is None:
                stadia_map = {}
                self._stadia_held = stadia_map
            if ev.get("via") == "game":
                gs = _gp.GamepadState.from_event(ev)
                game_states[label] = gs
                if stadia_map.get(label, False) and not (gs.buttons & stadia_mask):
                    ev = dict(ev)
                    ev["buttons"] = f"0x{(gs.buttons | stadia_mask):08x}"
            elif label in game_states:
                rpc_state = _gp.GamepadState.from_event(ev)
                stadia_held = bool(rpc_state.buttons & stadia_mask)
                stadia_map[label] = stadia_held
                gs = game_states[label]
                merged_btn = (gs.buttons & ~stadia_mask) | (stadia_mask if stadia_held else 0)
                merged = dataclasses.replace(gs, buttons=merged_btn)
                ev = {
                    "controller": label,
                    "buttons": merged.buttons,
                    "axes": {"lx": merged.lx, "ly": merged.ly, "rx": merged.rx, "ry": merged.ry},
                    "triggers": {"l": merged.l2, "r": merged.r2},
                }

            raw_b = ev.get("buttons", 0)
            btns_int = int(raw_b, 16) if isinstance(raw_b, str) else int(raw_b)
            filtered = _process_game_fn(label, btns_int)
            if filtered != btns_int:
                ev = dict(ev)
                ev["buttons"] = f"0x{filtered:08x}" if isinstance(raw_b, str) else filtered
                btns_int = filtered

            cur_mode = _read_gamepad_mode()
            prev_mode = _last_modes.get(label)
            if prev_mode is None:
                _last_modes[label] = cur_mode
            elif cur_mode != prev_mode:
                _last_modes[label] = cur_mode
                _pulse_wifi_mode(self, label, cur_mode)

            if cur_mode == "ps4":
                if label in getattr(self, "_pads", {}):
                    _orig_vg_release(self, label)
                try:
                    import vgamepad as _vgp
                    pad = _ds4_pads.get(label)
                    if pad is None:
                        pad = _vgp.VDS4Gamepad()
                        _ds4_pads[label] = pad
                    _apply_ds4_event(pad, btns_int, ev.get("axes") or {}, ev.get("triggers") or {})
                    return
                except Exception:
                    pass
            elif label in _ds4_pads:
                old_pad = _ds4_pads.pop(label, None)
                if old_pad is not None:
                    with contextlib.suppress(Exception):
                        old_pad.reset()
                        old_pad.update()
                    del old_pad
        return _orig_vg_on_event(self, ev)

    def _merged_vg_release(self, label):
        getattr(self, "_last_game_states", {}).pop(label, None)
        getattr(self, "_stadia_held", {}).pop(label, None)
        _ast_states.pop(str(label), None)
        pad = _ds4_pads.pop(str(label), None)
        if pad is not None:
            with contextlib.suppress(Exception):
                pad.reset()
                pad.update()
        return _orig_vg_release(self, label)

    def _merged_vg_close(self):
        getattr(self, "_last_game_states", {}).clear()
        getattr(self, "_stadia_held", {}).clear()
        _ast_states.clear()
        for pad in _ds4_pads.values():
            with contextlib.suppress(Exception):
                pad.reset()
                pad.update()
        _ds4_pads.clear()
        return _orig_vg_close(self)

    _vg.VirtualGamepads.on_event = _merged_vg_on_event
    _vg.VirtualGamepads.release = _merged_vg_release
    _vg.VirtualGamepads.close = _merged_vg_close

    # 5. Restore Capture & Assistant buttons on Windows via ControllerToDisplay #3
    if sys.platform == "win32":
        _orig_on_input_rpc = _cs.ControllerSession._on_input_rpc
        _orig_cs_stop = _cs.ControllerSession.stop
        _orig_cs_reset_boot = _cs.ControllerSession.reset_boot_state
        cap_mask = int(_gp.Button.CAPTURE)
        ast_mask = int(_gp.Button.ASSISTANT)
        up_mask = int(_gp.Button.DPAD_UP)
        down_mask = int(_gp.Button.DPAD_DOWN)
        left_mask = int(_gp.Button.DPAD_LEFT)
        right_mask = int(_gp.Button.DPAD_RIGHT)
        a_mask = int(_gp.Button.A)
        b_mask = int(_gp.Button.B)
        x_mask = int(_gp.Button.X)

        def _cancel_capture_timer(self):
            timer = getattr(self, "_capture_timer", None)
            if timer is not None:
                timer.cancel()
                self._capture_timer = None

        def _on_capture_long_press(self):
            self._capture_timer = None
            self._capture_long_fired = True
            ok = _send_win_hotkey(_VK_LWIN, _VK_MENU, _VK_R)
            self.log("capture_button", action="record_toggle", hotkey="Win+Alt+R", ok=ok)

        def _toggle_assistant_mic(self):
            has_mic_sink = bool(
                getattr(self, "mic_record", False)
                or (getattr(self, "rx", None) is not None and self.rx.mic_device is not None)
            )
            if has_mic_sink and hasattr(self, "mic_start") and hasattr(self, "mic_stop"):
                if getattr(self, "mic_on", False):
                    self.mic_stop(reason="assistant")
                else:
                    self.mic_start(reason="assistant")
                is_on = bool(self.mic_on)
                freq = 880 if is_on else 440
                threading.Thread(
                    target=ctypes.windll.kernel32.Beep, args=(freq, 90), daemon=True
                ).start()
                self.log("assistant_button", action="mic_toggle", trigger="press", on=is_on)
            else:
                ok = _send_win_hotkey(_VK_LWIN, _VK_H)
                self.log("assistant_button", action="voice_typing", hotkey="Win+H", ok=ok)

        def _handle_extra_buttons(self, state):
            btns = state.buttons
            cap_now = bool(btns & cap_mask)
            cap_prev = getattr(self, "_capture_held", False)
            if cap_now and not cap_prev:
                self._capture_held = True
                self._capture_long_fired = False
                _cancel_capture_timer(self)
                with contextlib.suppress(RuntimeError):
                    self._capture_timer = asyncio.get_running_loop().call_later(
                        0.35, _on_capture_long_press, self
                    )
            elif not cap_now and cap_prev:
                self._capture_held = False
                _cancel_capture_timer(self)
                if not getattr(self, "_capture_long_fired", False):
                    ok = _send_win_hotkey(_VK_LWIN, _VK_SNAPSHOT)
                    self.log("capture_button", action="screenshot", hotkey="Win+PrtScn", ok=ok)

            label = str(getattr(self, "name", None) or (self.state.get("key") if isinstance(getattr(self, "state", None), dict) else "") or "c0")
            ast_st = _ast_states.setdefault(label, {"held": False, "down_at": 0.0, "fn_used": False, "prev_btns": 0})
            ast_now = bool(btns & ast_mask)
            ast_prev = ast_st["held"]
            now = time.monotonic()
            if not getattr(self, "mic_ptt", False):
                if ast_now and not ast_prev:
                    ast_st["held"] = True
                    ast_st["down_at"] = now
                    ast_st["fn_used"] = False
                elif not ast_now and ast_prev:
                    ast_st["held"] = False
                    if not ast_st["fn_used"] and (now - ast_st["down_at"]) < 1.0:
                        _toggle_assistant_mic(self)

            # Fn media combos in menu mode (when game channel isn't active)
            prev_btns = getattr(self, "_fn_prev_buttons", 0)
            self._fn_prev_buttons = btns
            if ast_now and (now - ast_st["down_at"]) >= 1.0:
                rising = btns & ~prev_btns
                fn_map = (
                    (up_mask, _VK_VOLUME_UP, "volume_up"),
                    (down_mask, _VK_VOLUME_DOWN, "volume_down"),
                    (left_mask, _VK_MEDIA_PREV, "media_prev"),
                    (right_mask, _VK_MEDIA_NEXT, "media_next"),
                    (a_mask, _VK_MEDIA_PLAY_PAUSE, "media_play_pause"),
                    (b_mask, _VK_VOLUME_MUTE, "volume_mute"),
                )
                for mask, vk, act in fn_map:
                    if rising & mask:
                        ast_st["fn_used"] = True
                        ok = _send_win_hotkey(vk)
                        self.log("fn_combo", action=act, ok=ok)

        def _patched_on_input_rpc(self, m):
            _orig_on_input_rpc(self, m)
            state = _gp.GamepadState.from_message3(m)
            _handle_extra_buttons(self, state)

        def _patched_cs_stop(self):
            _cancel_capture_timer(self)
            self._capture_held = False
            self._assistant_held = False
            self._assistant_fn_used = False
            return _orig_cs_stop(self)

        def _patched_cs_reset_boot(self, reason="new offer"):
            _cancel_capture_timer(self)
            self._capture_held = False
            self._assistant_held = False
            self._assistant_fn_used = False
            return _orig_cs_reset_boot(self, reason)

        _cs.ControllerSession._on_input_rpc = _patched_on_input_rpc
        _cs.ControllerSession.stop = _patched_cs_stop
        _cs.ControllerSession.reset_boot_state = _patched_cs_reset_boot


if __name__ == "__main__":
    if len(sys.argv) <= 1 or sys.argv[1] != "--stadiacast-helper":
        _install_125hz_patch()
    from stadiacast.cli import main

    sys.exit(main())
