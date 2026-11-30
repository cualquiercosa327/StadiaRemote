r"""Fast status helper for status-stadiaremote-状态查询.vbs.

Scans server.jsonl streamingly (never missing early ready/battery events even at 250 Hz),
reads wired_bridge.log for active default mic, and queries wired USB battery via pyusb.
Writes UTF-16 LE key=value pairs to %TEMP%\stadia_status.txt for VBScript.
"""

import json
import os
import struct
import sys
import tempfile
import time

SERVER_LOG = r"D:\google stadia\logs\server.jsonl"
WIRED_LOG = r"D:\google stadia\logs\wired_bridge.log"
OUT_FILE = os.path.join(tempfile.gettempdir(), "stadia_status.txt")


def query_wired_battery():
    try:
        import libusb_package
        import usb.core
        import usb.util

        backend = libusb_package.get_libusb1_backend()
        dev = usb.core.find(idVendor=0x18D1, idProduct=0x9400, backend=backend)
        if dev is None:
            return ""
        dev.ctrl_transfer(
            usb.util.CTRL_TYPE_CLASS | usb.util.CTRL_RECIPIENT_INTERFACE | usb.util.CTRL_OUT,
            0x83,
            timeout=300,
        )
        time.sleep(0.08)
        buf = dev.ctrl_transfer(
            usb.util.CTRL_TYPE_CLASS | usb.util.CTRL_RECIPIENT_INTERFACE | usb.util.CTRL_IN,
            0x84,
            0,
            0,
            64,
            timeout=300,
        )
        if buf and len(buf) >= 2:
            pct = struct.unpack("<H", bytes(buf[:2]))[0]
            if 0 <= pct <= 100:
                return f"{pct}%"
    except Exception:
        pass
    return ""


def parse_server_log():
    info = {
        "mic_mode": "未知 / Unknown",
        "mic_device": "未知 / Unknown",
        "bat_c0": "",
        "bat_c1": "",
        "c0_active": "0",
        "c1_active": "0",
        "focus": "0",
    }
    if not os.path.exists(SERVER_LOG):
        return info

    # Determine file size to mark recent tail (~2 MB) for active controller detection
    fsize = os.path.getsize(SERVER_LOG)
    recent_threshold = max(0, fsize - 2 * 1024 * 1024)
    mic_default = ""
    mic_live = None

    c0_online = False
    c1_online = False

    with open(SERVER_LOG, "r", encoding="utf-8", errors="ignore") as f:
        while True:
            pos = f.tell()
            line = f.readline()
            if not line:
                break
            is_recent = pos >= recent_threshold

            if '"event": "ready"' in line or '"event":"ready"' in line:
                try:
                    ev = json.loads(line)
                    mic_default = str(ev.get("mic", ""))
                    mic_live = None
                    c0_online = False
                    c1_online = False
                    info["bat_c0"] = ""
                    info["bat_c1"] = ""
                    info["focus"] = "0"
                    dev = ev.get("mic_device") or ""
                    if "VB-Audio Virtual Cable" in dev:
                        info["mic_device"] = "VB-Audio Virtual Cable (CABLE Output)"
                    elif dev:
                        info["mic_device"] = dev
                except Exception:
                    pass
            elif '"controller_hardware"' in line or '"controller_battery"' in line:
                try:
                    ev = json.loads(line)
                    ctrl = ev.get("controller", "")
                    pct = ev.get("percent", ev.get("battery_percent"))
                    if ctrl == "c0":
                        c0_online = True
                        if pct is not None:
                            info["bat_c0"] = f"{pct}%"
                    elif ctrl == "c1":
                        c1_online = True
                        if pct is not None:
                            info["bat_c1"] = f"{pct}%"
                except Exception:
                    pass
            elif '"boot_state_reset"' in line or '"dtls_closed_by_peer"' in line:
                if '"c0"' in line:
                    c0_online = False
                if '"c1"' in line:
                    c1_online = False
            elif '"assistant_button"' in line and '"mic_toggle"' in line:
                try:
                    ev = json.loads(line)
                    if "on" in ev:
                        mic_live = bool(ev["on"])
                except Exception:
                    pass
            elif '"game_focus_requested"' in line or '"game_input"' in line:
                if '"c0"' in line:
                    c0_online = True
                if '"c1"' in line:
                    c1_online = True
                if is_recent:
                    info["focus"] = "1"

    info["c0_active"] = "1" if c0_online else "0"
    info["c1_active"] = "1" if c1_online else "0"
    if not c0_online:
        info["bat_c0"] = ""
    if not c1_online:
        info["bat_c1"] = ""

    if mic_default == "off":
        state_str = "当前开启 / On" if mic_live is True else "当前静音 / Muted"
        info["mic_mode"] = f"默认静音 (单击 Assistant 开关) [{state_str}]"
    elif mic_default == "on":
        state_str = "当前静音 / Muted" if mic_live is False else "当前开启 / On"
        info["mic_mode"] = f"默认开启 (单击 Assistant 开关) [{state_str}]"

    return info


def parse_wired_mic():
    if not os.path.exists(WIRED_LOG):
        return ""
    last = ""
    try:
        with open(WIRED_LOG, "r", encoding="utf-8", errors="ignore") as f:
            for line in f:
                if "Auto-switched default mic ->" in line:
                    last = line.split("Auto-switched default mic ->", 1)[1].strip()
    except Exception:
        pass
    return last


def query_bt_connected():
    try:
        import hid

        for d in hid.enumerate():
            if (
                d.get("usage_page") == 1
                and d.get("usage") in (4, 5)
                and d.get("product_string") == "GA00303-US"
                and "00001812" in str(d.get("path", "")).lower()
            ):
                return d.get("serial_number") or "GA00303-US"
    except Exception:
        pass
    return ""


def main():
    info = parse_server_log()
    wired_bat = query_wired_battery()
    bt_dev = query_bt_connected()
    wired_mic = parse_wired_mic()
    if wired_mic:
        info["active_mic"] = wired_mic
    else:
        info["active_mic"] = info["mic_device"]
    info["wired_bat"] = wired_bat
    info["bt_dev"] = bt_dev

    with open(OUT_FILE, "w", encoding="utf-16-le") as f:
        f.write("\ufeff")
        for k, v in info.items():
            clean_v = str(v).replace("\r", " ").replace("\n", " ")
            f.write(f"{k}={clean_v}\n")


if __name__ == "__main__":
    main()
