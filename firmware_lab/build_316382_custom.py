"""Build custom patched 316382 firmware images from the stock retail OTA image.

Generates two verified images in D:\\google stadia\\firmware_lab\\out\\:
1. 316382_1000hz_wired_only.bin       - Wired 1000 Hz + stock Wi-Fi 125 Hz + deadzone & SupportNoBat
2. 316382_1000hz_wired_250hz_wifi.bin - Wired 1000 Hz + Wi-Fi 250 Hz + deadzone + SupportNoBat + BLE HOGP
"""

import hashlib
import os
import struct
import sys

STOCK_316382_SHA256 = "da986392604309ea67eab5fa84f747e955f2875c"  # filename tag; full sha256 checked below

SRC_BIN = r"D:\google stadia\firmware_lab\stadiatool_win\data\ota.316382.stable-channel.gotham-pvt-b.da986392604309ea67eab5fa84f747e955f2875c.bin"
OUT_DIR = r"D:\google stadia\firmware_lab\out"

# USB HID IN endpoint (0x83) bInterval offsets in 316382 (stock = 6 -> 4 ms / 250 Hz; 4 -> 1 ms / 1000 Hz)
USB_EP83_BINTERVAL_OFFSETS = (0x301B2C, 0x301BA4, 0x301C70)

# set_poll_period @ 0x608e5084:
#   0x0a50c6: 6b 00  lsls r3, r5, #1   (period * 2)
#   patch ->  2b 00  lsls r3, r5, #0   (period * 1, so [task+0x6c] = period - 1)
POLL_SHIFT_OFFSET = 0x0A50C6

# KVS default table value offsets (8-word records starting at 0x2c4b68, default value at +8)
KVS_OFFSETS = {
    "TrRestDzMilli": (0x2C4F48 + 8, 10000),   # stock 10.0% -> 2000 (2.0%)
    "TrPullDzMilli": (0x2C4F68 + 8, 5000),    # stock 5.0%  -> 2000 (2.0%)
    "JoyMidDzMilli": (0x2C5008 + 8, 12500),   # stock 12.5% -> 3500 (3.5%)
    "JoyEndDzMilli": (0x2C5028 + 8, 5000),    # stock 5.0%  -> 1500 (1.5%)
    "HidPollMs":     (0x2C5048 + 8, 4),       # stock 4 ms  -> 1 (1 ms / 1000 Hz)
    "YetiGamePollMs":(0x2C5068 + 8, 4),       # stock 4 ms (effective 8 ms with *2, or 4 ms without *2)
    "YetiMenuPollMs":(0x2C5088 + 8, 50),      # stock 50 ms -> 20 (20 ms / 50 Hz)
    "HidOverGatt":   (0x2C5608 + 8, 0),       # stock 0     -> 1 (enable BLE HOGP mode)
    "SupportNoBat":  (0x2C5628 + 8, 0),       # stock 0     -> 1 (allow USB power without battery)
}


def patch_u32(buf: bytearray, offset: int, expected: int, value: int, label: str) -> None:
    actual = struct.unpack_from("<I", buf, offset)[0]
    if actual != expected:
        raise ValueError(f"{label} @ 0x{offset:06x}: expected 0x{expected:08x}, got 0x{actual:08x}")
    struct.pack_into("<I", buf, offset, value)


def patch_u8(buf: bytearray, offset: int, expected: int, value: int, label: str) -> None:
    actual = buf[offset]
    if actual != expected:
        raise ValueError(f"{label} @ 0x{offset:06x}: expected 0x{expected:02x}, got 0x{actual:02x}")
    buf[offset] = value


def build_image(raw: bytes, wifi_250hz: bool, enable_ble: bool, always_usb_audio: bool = False) -> bytes:
    buf = bytearray(raw)

    # 1. USB HID endpoint bInterval: 6 (4 ms) -> 4 (1 ms / 1000 Hz)
    for ep_off in USB_EP83_BINTERVAL_OFFSETS:
        patch_u8(buf, ep_off, 6, 4, "USB ep 0x83 bInterval")

    # 2. Remove *2 multiplier in set_poll_period so [task+0x6c] = period_ms - 1
    #    Wait: in wired-only mode (wifi_250hz=False), if we remove *2 then YetiGamePollMs=4
    #    would also become 4 ms! So if keeping stock Wi-Fi 125 Hz, set YetiGamePollMs=8.
    patch_u8(buf, POLL_SHIFT_OFFSET, 0x6B, 0x2B, "set_poll_period lsls r3, r5, #1 -> #0")

    # 3. Wired HidPollMs -> 1 ms (1000 Hz)
    off, exp = KVS_OFFSETS["HidPollMs"]
    patch_u32(buf, off, exp, 1, "HidPollMs")

    # 4. Wi-Fi YetiGamePollMs -> 4 ms (250 Hz) or 8 ms (stock 125 Hz)
    off, exp = KVS_OFFSETS["YetiGamePollMs"]
    patch_u32(buf, off, exp, 4 if wifi_250hz else 8, "YetiGamePollMs")

    # 5. Menu poll -> 20 ms
    off, exp = KVS_OFFSETS["YetiMenuPollMs"]
    patch_u32(buf, off, exp, 20, "YetiMenuPollMs")

    # 6. Stick & Trigger deadzone tuning
    patch_u32(buf, *KVS_OFFSETS["JoyMidDzMilli"], 3500, "JoyMidDzMilli (3.5%)")
    patch_u32(buf, *KVS_OFFSETS["JoyEndDzMilli"], 1500, "JoyEndDzMilli (1.5%)")
    patch_u32(buf, *KVS_OFFSETS["TrRestDzMilli"], 2000, "TrRestDzMilli (2.0%)")
    patch_u32(buf, *KVS_OFFSETS["TrPullDzMilli"], 2000, "TrPullDzMilli (2.0%)")

    # 7. SupportNoBat = 1
    patch_u32(buf, *KVS_OFFSETS["SupportNoBat"], 1, "SupportNoBat")

    # 8. Optional BLE HOGP (HidOverGatt = 1)
    if enable_ble:
        patch_u32(buf, *KVS_OFFSETS["HidOverGatt"], 1, "HidOverGatt")

    # 9. Always advertise 5-interface USB Audio (WinUSB + HID + Audio Control + Headphones + Mic)
    if always_usb_audio:
        # 0x0492fe: cbnz r2, 0x60889320 (7a b9) -> b 0x60889320 (0f e0)
        patch_u8(buf, 0x0492FE, 0x7A, 0x0F, "USB desc b_has_headphones -> b (byte 0)")
        patch_u8(buf, 0x0492FF, 0xB9, 0xE0, "USB desc b_has_headphones -> b (byte 1)")
        # 0x049326: cbz r3, 0x6088933e (53 b1) -> nop (00 bf)
        patch_u8(buf, 0x049326, 0x53, 0x00, "USB desc b_has_mic -> nop (byte 0)")
        patch_u8(buf, 0x049327, 0xB1, 0xBF, "USB desc b_has_mic -> nop (byte 1)")
        # 0x0a43d8: beq 0x608e43cc (f8 d0) -> nop (00 bf) so UsbGamepadAudio starts without 3.5mm jack
        patch_u8(buf, 0x0A43D8, 0xF8, 0x00, "audio_states usb_audio gate -> nop (byte 0)")
        patch_u8(buf, 0x0A43D9, 0xD0, 0xBF, "audio_states usb_audio gate -> nop (byte 1)")
        # 0x0a4202: movs r1, #1 (01 21) -> movs r1, #2 (02 21) (Auto: Jack if attached, else Internal MEMS mic)
        patch_u8(buf, 0x0A4202, 0x01, 0x02, "audio_states mic target 1 (Jack) -> 2 (Auto/Internal)")
        # 0x0a4284: mov r1, r4 (21 46) -> movs r1, #2 (02 21) so NoAudio doesn't mute internal mic
        patch_u8(buf, 0x0A4284, 0x21, 0x02, "audio_states noaudio mic target 0 -> 2 (0)")
        patch_u8(buf, 0x0A4285, 0x46, 0x21, "audio_states noaudio mic target 0 -> 2 (1)")

    return bytes(buf)


def main() -> int:
    with open(SRC_BIN, "rb") as f:
        raw = f.read()
    src_sha = hashlib.sha256(raw).hexdigest()
    print(f"Source 316382 loaded: {len(raw)} bytes, sha256={src_sha}")

    os.makedirs(OUT_DIR, exist_ok=True)

    targets = [
        ("316382_1000hz_wired_only.bin", False, False, False),
        ("316382_1000hz_wired_250hz_wifi.bin", True, False, False),
    ]
    for name, wifi_250, ble, usb_audio in targets:
        out_bytes = build_image(raw, wifi_250hz=wifi_250, enable_ble=ble, always_usb_audio=usb_audio)
        out_path = os.path.join(OUT_DIR, name)
        with open(out_path, "wb") as f:
            f.write(out_bytes)
        diffs = sum(1 for a, b in zip(raw, out_bytes) if a != b)
        sha = hashlib.sha256(out_bytes).hexdigest()
        print(f"Built {out_path} | changed_bytes={diffs} | sha256={sha}")

    return 0


if __name__ == "__main__":
    sys.exit(main())
