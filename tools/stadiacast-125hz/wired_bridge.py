"""Wired 1000 Hz Stadia Controller -> ViGEm (Xbox 360 / PS4 DualShock 4) bridge.

Uses bundled ViGEmClient.dll directly via ctypes (no vgamepad pip package needed).
Reads raw 11-byte HID reports from any plugged-in Stadia Controller (18D1:9400),
forwards rumble back to Report ID 5, and restores Capture, Assistant, and Fn
media combo keys identically to the wireless stadiacast patch:
  - Capture short press (< 0.35 s): Win + PrtScn (screenshot)
  - Capture long press (>= 0.35 s): Win + Alt + R (screen record toggle)
  - Assistant single press (< 1.0 s, no Fn chord): toggle Windows Microphone Mute (On / Off)
  - Hold Assistant >= 1.0 s + D-Pad Up / Down: Volume Up / Down
  - Hold Assistant >= 1.0 s + D-Pad Left / Right: Previous / Next Track
  - Hold Assistant >= 1.0 s + A: Play / Pause
  - Hold Assistant >= 1.0 s + B: System Mute / Unmute

Reads D:\\google stadia\\gamepad_mode.txt ("xbox" or "ps4", default "xbox").
"""

import ctypes
from ctypes import wintypes
import json
import os
import sys
import threading
import time

import hid

VID = 0x18D1
PID = 0x9400
MODE_FILE = r"D:\google stadia\gamepad_mode.txt"
LOG_FILE = r"D:\google stadia\logs\wired_bridge.log"
VIGEM_DLL = os.path.join(os.path.dirname(os.path.abspath(__file__)), "ViGEmClient.dll")


def _log(msg: str):
    line = f"[{time.strftime('%Y-%m-%d %H:%M:%S')}] {msg}"
    try:
        os.makedirs(os.path.dirname(LOG_FILE), exist_ok=True)
        with open(LOG_FILE, "a", encoding="utf-8") as f:
            f.write(line + "\n")
    except Exception:
        pass
    try:
        if sys.stdout is not None:
            print(line, flush=True)
    except Exception:
        pass

# ---- ViGEmClient ctypes structures & API -----------------------------------------
VIGEM_ERROR_NONE = 0x20000000


class XUSB_REPORT(ctypes.Structure):
    _fields_ = [
        ("wButtons", ctypes.c_ushort),
        ("bLeftTrigger", ctypes.c_ubyte),
        ("bRightTrigger", ctypes.c_ubyte),
        ("sThumbLX", ctypes.c_short),
        ("sThumbLY", ctypes.c_short),
        ("sThumbRX", ctypes.c_short),
        ("sThumbRY", ctypes.c_short),
    ]


class DS4_LIGHTBAR_COLOR(ctypes.Structure):
    _fields_ = [
        ("Red", ctypes.c_ubyte),
        ("Green", ctypes.c_ubyte),
        ("Blue", ctypes.c_ubyte),
    ]


class DS4_REPORT(ctypes.Structure):
    _pack_ = 1
    _fields_ = [
        ("bThumbLX", ctypes.c_ubyte),
        ("bThumbLY", ctypes.c_ubyte),
        ("bThumbRX", ctypes.c_ubyte),
        ("bThumbRY", ctypes.c_ubyte),
        ("wButtons", ctypes.c_ushort),
        ("bSpecial", ctypes.c_ubyte),
        ("bTriggerL", ctypes.c_ubyte),
        ("bTriggerR", ctypes.c_ubyte),
    ]


X360_CB = ctypes.CFUNCTYPE(
    None, ctypes.c_void_p, ctypes.c_void_p,
    ctypes.c_ubyte, ctypes.c_ubyte, ctypes.c_ubyte, ctypes.c_void_p,
)
DS4_CB = ctypes.CFUNCTYPE(
    None, ctypes.c_void_p, ctypes.c_void_p,
    ctypes.c_ubyte, ctypes.c_ubyte, DS4_LIGHTBAR_COLOR, ctypes.c_void_p,
)


def _load_vigem():
    dll = ctypes.CDLL(VIGEM_DLL)
    dll.vigem_alloc.restype = ctypes.c_void_p
    dll.vigem_free.argtypes = [ctypes.c_void_p]
    dll.vigem_connect.argtypes = [ctypes.c_void_p]
    dll.vigem_connect.restype = ctypes.c_uint32
    dll.vigem_disconnect.argtypes = [ctypes.c_void_p]

    dll.vigem_target_x360_alloc.restype = ctypes.c_void_p
    dll.vigem_target_ds4_alloc.restype = ctypes.c_void_p
    dll.vigem_target_free.argtypes = [ctypes.c_void_p]

    dll.vigem_target_add.argtypes = [ctypes.c_void_p, ctypes.c_void_p]
    dll.vigem_target_add.restype = ctypes.c_uint32
    dll.vigem_target_remove.argtypes = [ctypes.c_void_p, ctypes.c_void_p]
    dll.vigem_target_remove.restype = ctypes.c_uint32

    dll.vigem_target_x360_update.argtypes = [ctypes.c_void_p, ctypes.c_void_p, XUSB_REPORT]
    dll.vigem_target_x360_update.restype = ctypes.c_uint32
    dll.vigem_target_ds4_update.argtypes = [ctypes.c_void_p, ctypes.c_void_p, DS4_REPORT]
    dll.vigem_target_ds4_update.restype = ctypes.c_uint32

    dll.vigem_target_x360_register_notification.argtypes = [ctypes.c_void_p, ctypes.c_void_p, X360_CB, ctypes.c_void_p]
    dll.vigem_target_x360_register_notification.restype = ctypes.c_uint32
    dll.vigem_target_ds4_register_notification.argtypes = [ctypes.c_void_p, ctypes.c_void_p, DS4_CB, ctypes.c_void_p]
    dll.vigem_target_ds4_register_notification.restype = ctypes.c_uint32
    return dll


# ---- Windows SendInput helper ---------------------------------------------------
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

_HAT_MAP = (
    (1, 0, 0, 0),  # 0: N
    (1, 0, 0, 1),  # 1: NE
    (0, 0, 0, 1),  # 2: E
    (0, 1, 0, 1),  # 3: SE
    (0, 1, 0, 0),  # 4: S
    (0, 1, 1, 0),  # 5: SW
    (0, 0, 1, 0),  # 6: W
    (1, 0, 1, 0),  # 7: NW
)


def _send_win_hotkey(*vks):
    if sys.platform != "win32" or not vks:
        return False

    class _MOUSEINPUT(ctypes.Structure):
        _fields_ = [
            ("dx", wintypes.LONG), ("dy", wintypes.LONG),
            ("mouseData", wintypes.DWORD), ("dwFlags", wintypes.DWORD),
            ("time", wintypes.DWORD), ("dwExtraInfo", ctypes.c_size_t),
        ]

    class _KEYBDINPUT(ctypes.Structure):
        _fields_ = [
            ("wVk", wintypes.WORD), ("wScan", wintypes.WORD),
            ("dwFlags", wintypes.DWORD), ("time", wintypes.DWORD),
            ("dwExtraInfo", ctypes.c_size_t),
        ]

    class _HARDWAREINPUT(ctypes.Structure):
        _fields_ = [
            ("uMsg", wintypes.DWORD), ("wParamL", wintypes.WORD),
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
        down_arr[i].type = 1
        down_arr[i].union.ki = _KEYBDINPUT(wVk=vk, wScan=scan, dwFlags=ext, time=0, dwExtraInfo=0)
    for i, vk in enumerate(reversed(vks)):
        ext = 0x0001 if vk in _EXTENDED_VKS else 0
        scan = user32.MapVirtualKeyW(vk, 0) & 0xFF
        up_arr[i].type = 1
        up_arr[i].union.ki = _KEYBDINPUT(wVk=vk, wScan=scan, dwFlags=ext | 0x0002, time=0, dwExtraInfo=0)

    def _fire():
        user32.SendInput(len(down_arr), down_arr, ctypes.sizeof(_INPUT))
        time.sleep(0.035)
        user32.SendInput(len(up_arr), up_arr, ctypes.sizeof(_INPUT))

    threading.Thread(target=_fire, daemon=True).start()
    return True


def _toggle_windows_mic_mute():
    """Toggle mute state of the default Windows capture (microphone) endpoint via CoreAudio."""
    try:
        import uuid

        class _GUID(ctypes.Structure):
            _fields_ = [
                ("Data1", wintypes.DWORD),
                ("Data2", wintypes.WORD),
                ("Data3", wintypes.WORD),
                ("Data4", ctypes.c_ubyte * 8),
            ]

        def _guid(s: str) -> _GUID:
            u = uuid.UUID(s)
            return _GUID(u.time_low, u.time_mid, u.time_hi_version, (ctypes.c_ubyte * 8)(*u.bytes[8:]))

        ole32 = ctypes.windll.ole32
        ole32.CoInitialize(None)
        clsid_enum = _guid("{BCDE0395-E52F-467C-8E3D-C4579291692E}")
        iid_enum = _guid("{A95664D2-9614-4F35-A746-DE8DB63617E6}")
        iid_vol = _guid("{5CDF2C82-841E-4546-9722-0CF74078229A}")

        enum_ptr = ctypes.c_void_p()
        hr = ole32.CoCreateInstance(
            ctypes.byref(clsid_enum), None, 23, ctypes.byref(iid_enum), ctypes.byref(enum_ptr)
        )
        if hr != 0 or not enum_ptr:
            _log(f"Mic mute CoCreateInstance failed: 0x{hr & 0xFFFFFFFF:08x}")
            return None

        dev_ptr = ctypes.c_void_p()
        vol_ptr = ctypes.c_void_p()
        try:
            evt = ctypes.cast(enum_ptr, ctypes.POINTER(ctypes.POINTER(ctypes.c_void_p))).contents
            fn_get_def = ctypes.WINFUNCTYPE(
                ctypes.c_long, ctypes.c_void_p, ctypes.c_int, ctypes.c_int, ctypes.POINTER(ctypes.c_void_p)
            )(evt[4])
            hr = fn_get_def(enum_ptr, 1, 0, ctypes.byref(dev_ptr))
            if hr != 0 or not dev_ptr:
                _log(f"Mic mute GetDefaultAudioEndpoint failed: 0x{hr & 0xFFFFFFFF:08x}")
                return None

            dvt = ctypes.cast(dev_ptr, ctypes.POINTER(ctypes.POINTER(ctypes.c_void_p))).contents
            fn_act = ctypes.WINFUNCTYPE(
                ctypes.c_long, ctypes.c_void_p, ctypes.POINTER(_GUID), wintypes.DWORD, ctypes.c_void_p, ctypes.POINTER(ctypes.c_void_p)
            )(dvt[3])
            hr = fn_act(dev_ptr, ctypes.byref(iid_vol), 23, None, ctypes.byref(vol_ptr))
            if hr != 0 or not vol_ptr:
                _log(f"Mic mute Activate failed: 0x{hr & 0xFFFFFFFF:08x}")
                return None

            vvt = ctypes.cast(vol_ptr, ctypes.POINTER(ctypes.POINTER(ctypes.c_void_p))).contents
            fn_get_mute = ctypes.WINFUNCTYPE(ctypes.c_long, ctypes.c_void_p, ctypes.POINTER(wintypes.BOOL))(vvt[15])
            fn_set_mute = ctypes.WINFUNCTYPE(ctypes.c_long, ctypes.c_void_p, wintypes.BOOL, ctypes.c_void_p)(vvt[14])

            muted = wintypes.BOOL()
            if fn_get_mute(vol_ptr, ctypes.byref(muted)) == 0:
                new_muted = not bool(muted.value)
                fn_set_mute(vol_ptr, wintypes.BOOL(new_muted), None)
                _log(f"Mic mute toggled -> {new_muted}")
                freq = 440 if new_muted else 880
                threading.Thread(
                    target=ctypes.windll.kernel32.Beep, args=(freq, 90), daemon=True
                ).start()
                return new_muted
        finally:
            for ptr in (vol_ptr, dev_ptr, enum_ptr):
                if ptr and ptr.value:
                    vt = ctypes.cast(ptr, ctypes.POINTER(ctypes.POINTER(ctypes.c_void_p))).contents
                    ctypes.WINFUNCTYPE(ctypes.c_ulong, ctypes.c_void_p)(vt[2])(ptr)
    except Exception as e:
        _log(f"Mic mute error: {e}")
    return None


def _has_capture_device(substr: str) -> bool:
    """Return True if an active Windows capture endpoint contains substr."""
    try:
        winmm = ctypes.windll.winmm
        class _WAVECAPS(ctypes.Structure):
            _fields_ = [
                ("wMid", wintypes.WORD), ("wPid", wintypes.WORD),
                ("vDriverVersion", wintypes.UINT), ("szPname", wintypes.WCHAR * 32),
                ("dwFormats", wintypes.DWORD), ("wChannels", wintypes.WORD), ("wReserved1", wintypes.WORD),
                ("ManufacturerGuid", ctypes.c_byte * 16), ("ProductGuid", ctypes.c_byte * 16), ("NameGuid", ctypes.c_byte * 16),
            ]
        for i in range(winmm.waveInGetNumDevs()):
            caps = _WAVECAPS()
            if winmm.waveInGetDevCapsW(i, ctypes.byref(caps), ctypes.sizeof(caps)) == 0:
                if substr.lower() in caps.szPname.lower():
                    return True
    except Exception:
        pass
    return False


def _set_default_mic_by_substr(substr: str) -> bool:
    """Set default Windows capture endpoint (Console + Communications) matching substr."""
    try:
        import uuid

        class _GUID(ctypes.Structure):
            _fields_ = [
                ("Data1", wintypes.DWORD), ("Data2", wintypes.WORD),
                ("Data3", wintypes.WORD), ("Data4", ctypes.c_ubyte * 8),
            ]

        class _PKEY(ctypes.Structure):
            _fields_ = [("fmtid", _GUID), ("pid", wintypes.DWORD)]

        class _PROPVAR(ctypes.Structure):
            _fields_ = [
                ("vt", wintypes.WORD), ("r1", wintypes.WORD),
                ("r2", wintypes.WORD), ("r3", wintypes.WORD),
                ("pwszVal", wintypes.LPWSTR), ("pad", ctypes.c_void_p),
            ]

        def _guid(s: str) -> _GUID:
            u = uuid.UUID(s)
            return _GUID(u.time_low, u.time_mid, u.time_hi_version, (ctypes.c_ubyte * 8)(*u.bytes[8:]))

        ole32 = ctypes.windll.ole32
        ole32.CoInitialize(None)
        pkey_name = _PKEY(_guid("{a45c254e-df1c-4efd-8020-67d146a850e0}"), 14)

        enum_ptr = ctypes.c_void_p()
        if ole32.CoCreateInstance(
            ctypes.byref(_guid("{BCDE0395-E52F-467C-8E3D-C4579291692E}")), None, 23,
            ctypes.byref(_guid("{A95664D2-9614-4F35-A746-DE8DB63617E6}")), ctypes.byref(enum_ptr)
        ) != 0 or not enum_ptr:
            return False

        col_ptr = ctypes.c_void_p()
        evt = ctypes.cast(enum_ptr, ctypes.POINTER(ctypes.POINTER(ctypes.c_void_p))).contents
        fn_enum = ctypes.WINFUNCTYPE(ctypes.c_long, ctypes.c_void_p, ctypes.c_int, wintypes.DWORD, ctypes.POINTER(ctypes.c_void_p))(evt[3])
        if fn_enum(enum_ptr, 1, 1, ctypes.byref(col_ptr)) != 0 or not col_ptr:
            return False

        cvt = ctypes.cast(col_ptr, ctypes.POINTER(ctypes.POINTER(ctypes.c_void_p))).contents
        fn_cnt = ctypes.WINFUNCTYPE(ctypes.c_long, ctypes.c_void_p, ctypes.POINTER(wintypes.UINT))(cvt[3])
        fn_item = ctypes.WINFUNCTYPE(ctypes.c_long, ctypes.c_void_p, wintypes.UINT, ctypes.POINTER(ctypes.c_void_p))(cvt[4])
        cnt = wintypes.UINT()
        fn_cnt(col_ptr, ctypes.byref(cnt))

        target_id = None
        target_name = None
        for i in range(cnt.value):
            dev_ptr = ctypes.c_void_p()
            if fn_item(col_ptr, i, ctypes.byref(dev_ptr)) != 0 or not dev_ptr:
                continue
            dvt = ctypes.cast(dev_ptr, ctypes.POINTER(ctypes.POINTER(ctypes.c_void_p))).contents
            fn_id = ctypes.WINFUNCTYPE(ctypes.c_long, ctypes.c_void_p, ctypes.POINTER(wintypes.LPWSTR))(dvt[5])
            fn_props = ctypes.WINFUNCTYPE(ctypes.c_long, ctypes.c_void_p, wintypes.DWORD, ctypes.POINTER(ctypes.c_void_p))(dvt[4])
            did = wintypes.LPWSTR()
            st_ptr = ctypes.c_void_p()
            if fn_id(dev_ptr, ctypes.byref(did)) == 0 and fn_props(dev_ptr, 0, ctypes.byref(st_ptr)) == 0 and st_ptr:
                svt = ctypes.cast(st_ptr, ctypes.POINTER(ctypes.POINTER(ctypes.c_void_p))).contents
                fn_getval = ctypes.WINFUNCTYPE(ctypes.c_long, ctypes.c_void_p, ctypes.POINTER(_PKEY), ctypes.POINTER(_PROPVAR))(svt[5])
                pv = _PROPVAR()
                if fn_getval(st_ptr, ctypes.byref(pkey_name), ctypes.byref(pv)) == 0 and pv.pwszVal:
                    if substr.lower() in pv.pwszVal.lower():
                        target_id = did.value
                        target_name = pv.pwszVal
                        break

        if not target_id:
            return False

        pc_ptr = ctypes.c_void_p()
        if ole32.CoCreateInstance(
            ctypes.byref(_guid("{870af99c-171d-4f9e-af0d-e63df40c2bc9}")), None, 23,
            ctypes.byref(_guid("{f8679f50-850a-41cf-9c72-430f290290c8}")), ctypes.byref(pc_ptr)
        ) != 0 or not pc_ptr:
            return False
        pvt = ctypes.cast(pc_ptr, ctypes.POINTER(ctypes.POINTER(ctypes.c_void_p))).contents
        fn_setdef = ctypes.WINFUNCTYPE(ctypes.c_long, ctypes.c_void_p, wintypes.LPCWSTR, ctypes.c_int)(pvt[13])
        hr0 = fn_setdef(pc_ptr, target_id, 0)
        hr2 = fn_setdef(pc_ptr, target_id, 2)
        if hr0 == 0:
            _log(f"Auto-switched default mic -> {target_name}")
            return True
    except Exception as e:
        _log(f"Set default mic error: {e}")
    return False


def read_gamepad_mode() -> str:
    try:
        with open(MODE_FILE, "r", encoding="utf-8") as f:
            m = f.read().strip().lower()
            if m in ("ps4", "ds4"):
                return "ps4"
    except OSError:
        pass
    return "xbox"


def _axis_i16(raw: int, invert: bool = False) -> int:
    offset = (raw if raw else 1) - 128
    if invert:
        offset = -offset
    scale = 32768 if offset < 0 else 32767
    val = int(offset * scale / 127)
    return max(-32768, min(32767, val))


class StadiaWiredController(threading.Thread):
    def __init__(self, dll, client, path: bytes, mode: str, transport: str = "wired"):
        super().__init__(daemon=True)
        self.dll = dll
        self.client = client
        self.path = path
        self.mode = mode
        self.transport = transport
        self.stop_event = threading.Event()
        self._dev = None
        self._target = None
        self._cb_ref = None

    def _send_rumble(self, large_motor: int, small_motor: int):
        if self._dev is None:
            return
        try:
            pkt = bytes([0x05, large_motor & 0xFF, large_motor & 0xFF, small_motor & 0xFF, small_motor & 0xFF])
            self._dev.write(pkt)
        except Exception:
            pass

    def run(self):
        dev = hid.device()
        try:
            dev.open_path(self.path)
            dev.set_nonblocking(False)
            self._dev = dev
        except Exception as e:
            _log(f"Failed to open {self.path}: {e}")
            return

        if self.mode == "ps4":
            target = self.dll.vigem_target_ds4_alloc()
        else:
            target = self.dll.vigem_target_x360_alloc()

        err = self.dll.vigem_target_add(self.client, target)
        if err != VIGEM_ERROR_NONE:
            _log(f"vigem_target_add failed: 0x{err:08x}")
            self.dll.vigem_target_free(target)
            dev.close()
            return
        self._target = target

        if self.mode == "ps4":
            def _on_ds4(c, t, large, small, color, ud):
                self._send_rumble(large, small)
            self._cb_ref = DS4_CB(_on_ds4)
            self.dll.vigem_target_ds4_register_notification(self.client, target, self._cb_ref, None)
        else:
            def _on_x360(c, t, large, small, led, ud):
                self._send_rumble(large, small)
            self._cb_ref = X360_CB(_on_x360)
            self.dll.vigem_target_x360_register_notification(self.client, target, self._cb_ref, None)

        _log(f"Connected {self.transport} Stadia -> ViGEm ({self.mode.upper()})")

        if self.transport == "wired":
            def _pulse_connect(m=self.mode):
                # Wait for ViGEm's initial (0, 0) notification callback to settle before pulsing
                time.sleep(0.25)
                pulses = 2 if m == "ps4" else 1
                for idx in range(pulses):
                    self._send_rumble(150, 110)
                    time.sleep(0.11)
                    self._send_rumble(0, 0)
                    if idx + 1 < pulses:
                        time.sleep(0.09)

            threading.Thread(target=_pulse_connect, daemon=True).start()

        cap_held = False
        cap_down_at = 0.0
        cap_long_fired = False
        ast_held = False
        ast_down_at = 0.0
        ast_fn_used = False
        prev_dpad = (0, 0, 0, 0)
        prev_a = False
        prev_b = False

        try:
            logged_unknown_fmt = False
            while not self.stop_event.is_set():
                data = dev.read(64, 50)
                now = time.monotonic()

                if cap_held and not cap_long_fired and (now - cap_down_at) >= 0.35:
                    cap_long_fired = True
                    ok = _send_win_hotkey(_VK_LWIN, _VK_MENU, _VK_R)
                    _log(f"Capture long -> Win+Alt+R (ok={ok})")

                if not data:
                    continue
                if len(data) < 10 or data[0] != 0x03:
                    if not logged_unknown_fmt:
                        logged_unknown_fmt = True
                        _log(f"Non-USB HID report format len={len(data)} data={bytes(data[:16]).hex()}")
                    continue

                hat = data[1] & 0x0F
                sys_b = data[2]
                btn_b = data[3]

                cap_now = bool(sys_b & 0x01)
                ast_now = bool(sys_b & 0x02)
                stadia_now = bool(sys_b & 0x10)
                menu_now = bool(sys_b & 0x20)
                opt_now = bool(sys_b & 0x40)
                r3_now = bool(sys_b & 0x80)

                l3_now = bool(btn_b & 0x01)
                r1_now = bool(btn_b & 0x02)
                l1_now = bool(btn_b & 0x04)
                y_now = bool(btn_b & 0x08)
                x_now = bool(btn_b & 0x10)
                b_now = bool(btn_b & 0x20)
                a_now = bool(btn_b & 0x40)

                du, dd, dl, dr = _HAT_MAP[hat] if hat < 8 else (0, 0, 0, 0)

                if cap_now and not cap_held:
                    cap_held = True
                    cap_down_at = now
                    cap_long_fired = False
                elif not cap_now and cap_held:
                    cap_held = False
                    if not cap_long_fired:
                        ok = _send_win_hotkey(_VK_LWIN, _VK_SNAPSHOT)
                        _log(f"Capture -> Win+PrtScn (ok={ok})")

                if ast_now and not ast_held:
                    ast_held = True
                    ast_down_at = now
                    ast_fn_used = False
                elif not ast_now and ast_held:
                    ast_held = False
                    if not ast_fn_used and (now - ast_down_at) < 1.0:
                        _toggle_windows_mic_mute()

                ast_fn_ready = ast_held and (now - ast_down_at) >= 1.0
                if ast_fn_ready:
                    if du and not prev_dpad[0]:
                        ast_fn_used = True; _send_win_hotkey(_VK_VOLUME_UP)
                    if dd and not prev_dpad[1]:
                        ast_fn_used = True; _send_win_hotkey(_VK_VOLUME_DOWN)
                    if dl and not prev_dpad[2]:
                        ast_fn_used = True; _send_win_hotkey(_VK_MEDIA_PREV)
                    if dr and not prev_dpad[3]:
                        ast_fn_used = True; _send_win_hotkey(_VK_MEDIA_NEXT)
                    if a_now and not prev_a:
                        ast_fn_used = True; _send_win_hotkey(_VK_MEDIA_PLAY_PAUSE)
                    if b_now and not prev_b:
                        ast_fn_used = True; _send_win_hotkey(_VK_VOLUME_MUTE)

                prev_dpad = (du, dd, dl, dr)
                prev_a = a_now
                prev_b = b_now

                if ast_fn_ready:
                    du = dd = dl = dr = 0
                    a_now = b_now = False

                if self.mode == "ps4":
                    # DS4 dpad nibble: 0..7, 8=none
                    if du and dr: d_nibble = 1
                    elif dd and dr: d_nibble = 3
                    elif dd and dl: d_nibble = 5
                    elif du and dl: d_nibble = 7
                    elif du: d_nibble = 0
                    elif dr: d_nibble = 2
                    elif dd: d_nibble = 4
                    elif dl: d_nibble = 6
                    else: d_nibble = 8

                    wb = d_nibble
                    if x_now: wb |= 1 << 4   # Square
                    if a_now: wb |= 1 << 5   # Cross
                    if b_now: wb |= 1 << 6   # Circle
                    if y_now: wb |= 1 << 7   # Triangle
                    if l1_now: wb |= 1 << 8
                    if r1_now: wb |= 1 << 9
                    if data[8] > 15: wb |= 1 << 10
                    if data[9] > 15: wb |= 1 << 11
                    if opt_now: wb |= 1 << 12  # Share
                    if menu_now: wb |= 1 << 13 # Options
                    if l3_now: wb |= 1 << 14
                    if r3_now: wb |= 1 << 15

                    rep = DS4_REPORT(
                        bThumbLX=data[4],
                        bThumbLY=data[5],
                        bThumbRX=data[6],
                        bThumbRY=data[7],
                        wButtons=wb,
                        bSpecial=1 if stadia_now else 0,
                        bTriggerL=data[8],
                        bTriggerR=data[9],
                    )
                    self.dll.vigem_target_ds4_update(self.client, target, rep)
                else:
                    wb = 0
                    if du: wb |= 0x0001
                    if dd: wb |= 0x0002
                    if dl: wb |= 0x0004
                    if dr: wb |= 0x0008
                    if menu_now: wb |= 0x0010
                    if opt_now: wb |= 0x0020
                    if l3_now: wb |= 0x0040
                    if r3_now: wb |= 0x0080
                    if l1_now: wb |= 0x0100
                    if r1_now: wb |= 0x0200
                    if stadia_now: wb |= 0x0400
                    if a_now: wb |= 0x1000
                    if b_now: wb |= 0x2000
                    if x_now: wb |= 0x4000
                    if y_now: wb |= 0x8000

                    rep = XUSB_REPORT(
                        wButtons=wb,
                        bLeftTrigger=data[8],
                        bRightTrigger=data[9],
                        sThumbLX=_axis_i16(data[4], invert=False),
                        sThumbLY=_axis_i16(data[5], invert=True),
                        sThumbRX=_axis_i16(data[6], invert=False),
                        sThumbRY=_axis_i16(data[7], invert=True),
                    )
                    self.dll.vigem_target_x360_update(self.client, target, rep)
        except Exception as e:
            _log(f"Disconnected: {e}")
        finally:
            self._dev = None
            try:
                dev.close()
            except Exception:
                pass
            if self._target:
                try:
                    self.dll.vigem_target_remove(self.client, self._target)
                    self.dll.vigem_target_free(self._target)
                except Exception:
                    pass
                self._target = None


def main():
    dll = _load_vigem()
    client = dll.vigem_alloc()
    if not client:
        _log("vigem_alloc failed")
        return 1
    res = dll.vigem_connect(client)
    if res != VIGEM_ERROR_NONE:
        _log(f"vigem_connect failed: 0x{res:08x}")
        dll.vigem_free(client)
        return 1

    active = {}
    current_mode = read_gamepad_mode()
    last_mic_target = None
    _log(f"Watching USB Stadia Controllers (mode={current_mode})...")

    server_log = r"D:\google stadia\logs\server.jsonl"
    log_pos = os.path.getsize(server_log) if os.path.exists(server_log) else 0
    low_bat_alerted = {}  # ctrl -> bool

    def _check_wifi_low_battery():
        nonlocal log_pos
        if not os.path.exists(server_log):
            log_pos = 0
            return
        try:
            sz = os.path.getsize(server_log)
            if sz < log_pos:
                log_pos = 0
                low_bat_alerted.clear()
            if sz == log_pos:
                return
            with open(server_log, "r", encoding="utf-8", errors="ignore") as f:
                f.seek(log_pos)
                chunk = f.read()
                log_pos = f.tell()
        except Exception:
            return
        for line in chunk.splitlines():
            if '"ready"' in line:
                low_bat_alerted.clear()
            elif '"boot_state_reset"' in line or '"dtls_closed_by_peer"' in line:
                if '"c0"' in line:
                    low_bat_alerted.pop("c0", None)
                if '"c1"' in line:
                    low_bat_alerted.pop("c1", None)
            elif '"controller_hardware"' in line:
                try:
                    ev = json.loads(line)
                    ctrl = str(ev.get("controller") or "c0")
                    pct = ev.get("percent", ev.get("battery_percent"))
                    if pct is not None:
                        pct_i = int(pct)
                        if pct_i <= 15 and not low_bat_alerted.get(ctrl):
                            low_bat_alerted[ctrl] = True
                            _log(f"Low Wi-Fi battery alert: {ctrl}={pct_i}%")
                            msg = (
                                f"无线手柄 ({ctrl}) 电量仅剩 {pct_i}%（低于 15%），请及时充电！\n"
                                f"Wi-Fi controller ({ctrl}) battery is low ({pct_i}%), please charge soon!"
                            )
                            threading.Thread(
                                target=ctypes.windll.user32.MessageBoxW,
                                args=(0, msg, "StadiaRemote 低电量提醒 / Low Battery", 0x00040030),
                                daemon=True,
                            ).start()
                except Exception:
                    pass

    loop_idx = 0
    try:
        while True:
            mode = read_gamepad_mode()
            if mode != current_mode:
                _log(f"Mode changed {current_mode} -> {mode}; recycling controllers")
                for t in active.values():
                    t.stop_event.set()
                for t in active.values():
                    t.join(timeout=1.0)
                active.clear()
                current_mode = mode

            try:
                path_transports = {}
                for i in hid.enumerate(VID, PID):
                    if i.get("usage_page") == 1 and i.get("usage") in (4, 5):
                        path_transports[i["path"]] = "wired"
                for i in hid.enumerate():
                    if (
                        i.get("usage_page") == 1
                        and i.get("usage") in (4, 5)
                        and i.get("product_string") == "GA00303-US"
                        and "00001812" in str(i.get("path", "")).lower()
                    ):
                        path_transports[i["path"]] = "bluetooth"
                paths = set(path_transports.keys())
            except Exception:
                path_transports = {}
                paths = set()

            for p in list(active.keys()):
                if p not in paths or not active[p].is_alive():
                    active[p].stop_event.set()
                    del active[p]

            for p in paths:
                if p not in active:
                    t = StadiaWiredController(dll, client, p, current_mode, transport=path_transports.get(p, "wired"))
                    t.start()
                    active[p] = t

            desired_mic = "Stadia Controller" if (active and _has_capture_device("Stadia Controller")) else "CABLE Output"
            if desired_mic != last_mic_target:
                if _set_default_mic_by_substr(desired_mic):
                    last_mic_target = desired_mic

            loop_idx += 1
            if loop_idx % 4 == 0:
                _check_wifi_low_battery()

            time.sleep(0.5)
    finally:
        for t in active.values():
            t.stop_event.set()
        dll.vigem_disconnect(client)
        dll.vigem_free(client)


if __name__ == "__main__":
    sys.exit(main())
