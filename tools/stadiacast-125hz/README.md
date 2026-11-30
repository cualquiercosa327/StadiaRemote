# tools/stadiacast-125hz/

StadiaRemote v1.5.0 PC-side input patches and bridges for `stadiacast 1.4.0` on Windows x86_64.

## Components

- `launcher_125hz.py` — runtime patch for `stadiacast.exe`; sends `focus_game`, deduplicates replayed `GamepadMessage_V2` history, preserves sparse fields, merges display/game input, and restores Capture/Assistant/Fn controls.
- `patch-stadiacast.ps1` — PowerShell patcher containing the compiled Python 3.13 launcher payload, verified by SHA-256.
- `patch-stadiacast.bat` — one-click wrapper for the patcher.
- `wired_bridge.py` — wired USB HID to ViGEm bridge with Xbox 360 / DS4 modes.
- `status_helper.py` — receiver status and battery-log helper.
- `wifi_provision.py` — BLE Wi-Fi provisioning helper.
- `ViGEmClient.dll` — bundled ViGEm client library.

## Patch usage

1. Stop `stadiacast.exe`.
2. Place the receiver under `stadiacast\stadiacast-1.4.0-windows-x86_64\` or pass its path explicitly.
3. Run `patch-stadiacast.bat`, or:

   ```powershell
   powershell.exe -NoProfile -ExecutionPolicy Bypass -File patch-stadiacast.ps1
   ```

The first patch run saves `stadiacast.exe.orig`. Restore with:

```powershell
powershell.exe -NoProfile -ExecutionPolicy Bypass -File patch-stadiacast.ps1 -Restore
```

## v1.5.0 notes

- Custom firmware in `firmware_lab/out/` provides 1000 Hz wired USB and 250 Hz Wi-Fi polling.
- The PC scripts in this release still use the author's `D:\google stadia` layout and WorkBuddy Python path; portability cleanup is planned for v1.5.1.
- See the root `README.md` and `StadiaRemote1.5.0使用说明-UserGuide.md` for the full workflow.
