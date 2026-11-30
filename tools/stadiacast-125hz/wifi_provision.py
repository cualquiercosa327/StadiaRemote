"""One-click Stadia Controller Wi-Fi provisioner wrapper.

Reuses stadiacast.ble_provisioner directly from stadiacast.exe so no BLE
cryptography/GATT protocol code is duplicated.
"""

import argparse
import asyncio
import marshal
import os
import struct
import sys
import types
import zlib

STADIACAST_EXE = r"D:\google stadia\stadiacast\stadiacast-1.4.0-windows-x86_64\stadiacast.exe"


def _load_ble_provisioner():
    with open(STADIACAST_EXE, "rb") as f:
        data = f.read()
    idx = data.rfind(b"MEI\x0c\x0b\x0a\x0b\x0e")
    if idx < 0:
        raise RuntimeError("stadiacast.exe PyInstaller archive not found")
    _, length_of_pkg, toc_off, toc_len, _, _ = struct.unpack("!8siiii64s", data[idx:idx + 88])
    pkg_start = idx + 88 - length_of_pkg
    pos = pkg_start + toc_off
    end = pos + toc_len
    while pos < end:
        entrylen, dpos, dlen, _, _, _ = struct.unpack("!iiiiBB", data[pos:pos + 18])
        name = data[pos + 18:pos + entrylen].rstrip(b"\x00").decode("utf-8", "ignore")
        if "PYZ" in name:
            pyz = data[pkg_start + dpos:pkg_start + dpos + dlen]
            _, _, pyz_toc_off = struct.unpack("!4s4si", pyz[:12])
            for k, (_, p, l) in marshal.loads(pyz[pyz_toc_off:]):
                ks = k.decode() if isinstance(k, bytes) else k
                if ks == "stadiacast.ble_provisioner":
                    co = marshal.loads(zlib.decompress(pyz[p:p + l]))
                    mod = types.ModuleType("stadiacast.ble_provisioner")
                    exec(co, mod.__dict__)
                    return mod
        pos += entrylen
    raise RuntimeError("stadiacast.ble_provisioner not found in stadiacast.exe")


async def _run_provision(ssid: str, password: str) -> int:
    bp = _load_ble_provisioner()
    if not getattr(bp, "BLEAK_AVAILABLE", False):
        print("ERROR: bleak is not available.", file=sys.stderr)
        return 2

    print("Scanning for Stadia Controller in BLE setup mode (orange blinking)...", flush=True)
    devices = await bp.BleakScanner.discover(timeout=8.0, return_adv=True)
    matches = [(d, adv) for d, adv in devices.values() if bp.is_stadia_advertiser(d, adv)]
    if not matches:
        print("ERROR: No Stadia Controller found in blinking-orange setup mode. Ensure PC Bluetooth is ON. / 未扫描到处于橙灯配网模式的 Stadia 手柄，请确认电脑蓝牙已开且手柄橙灯闪烁。", file=sys.stderr)
        return 1

    dev, adv = matches[0]
    addr = dev.address
    name = getattr(adv, "local_name", None) or getattr(dev, "name", None) or "Stadia Controller"
    print(f"Found: {name} ({addr})", flush=True)
    print(f"Provisioning Wi-Fi SSID: {ssid} ...", flush=True)
    if password:
        wpa_auth, wpa_cipher = bp.WPA2_PERSONAL
    else:
        wpa_auth, wpa_cipher = bp.OPEN_NETWORK
    await bp.provision(
        address=addr,
        ssid=ssid,
        password=password or None,
        wpa_auth=wpa_auth,
        wpa_cipher=wpa_cipher,
        wifi_scan=False,
    )
    print("SUCCESS: Wi-Fi 配网成功！手柄已保存新 Wi-Fi 并开始连接。", flush=True)
    return 0


def main():
    parser = argparse.ArgumentParser(description="Provision Wi-Fi credentials to a Stadia Controller over BLE.")
    parser.add_argument("--ssid", required=True, help="Target Wi-Fi SSID")
    parser.add_argument("--password", default="", help="Wi-Fi password (empty for open network)")
    args = parser.parse_args()
    try:
        return asyncio.run(_run_provision(args.ssid, args.password))
    except Exception as e:
        print(f"ERROR: {e}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
