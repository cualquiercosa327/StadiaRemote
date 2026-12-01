# StadiaRemote v1.5.0

> **Security repack (2026-11-30):** Google OTA and generated firmware binaries are no
> longer included. Run the verified download script described below before flashing.

Windows dual-mode (1000 Hz Wired USB + 250 Hz 5 GHz Wi-Fi) suite and custom `316382` firmware toolkit for the **Google Stadia Controller**.

> **End-User Guide (Bilingual English / 中文):** See [StadiaRemote1.5.0使用说明-UserGuide.md](StadiaRemote1.5.0使用说明-UserGuide.md).

> **Third-party credits and licenses:** See [NOTICE.md](NOTICE.md).

> **Reuse / upstream:** Everything written for this kit is MIT licensed (see
> [LICENSE](LICENSE)). Upstream authors are welcome to copy, modify and merge any
> of it into their own projects — including stadiacast — without asking. Just keep
> the MIT copyright and permission notice with the copied code. Third-party
> components keep their own licenses (see [NOTICE.md](NOTICE.md)).

---

## What's New in v1.5.0

### 1. Custom Dual-Mode High-Rate `316382` Firmware (`firmware_lab/out/316382_1000hz_wired_250hz_wifi.bin`)
15-byte surgical patch on stock retail `316382` (`build_316382_custom.py`):
- **Wired USB 1000 Hz (1.0 ms)**: Patched USB ep `0x83` `bInterval` (`6 -> 4` at `0x301B2C`, `0x301BA4`, `0x301C70`) and KVS `HidPollMs` (`4 -> 1`).
- **Wi-Fi 250 Hz (4.0 ms)**: Removed the `*2` multiplier in `set_poll_period` (`0x0A50C6`: `lsls r3, r5, #1 -> #0`) so `YetiGamePollMs = 4` runs at true 250 Hz.
- **Menu Poll Boost**: `YetiMenuPollMs` (`50 ms -> 20 ms`, 50 Hz).
- **Hardware Deadzone Optimization**:
  - `JoyMidDzMilli`: `12500 -> 3500` (12.5% → 3.5% center deadzone)
  - `JoyEndDzMilli`: `5000 -> 1500` (5.0% → 1.5% outer deadzone)
  - `TrRestDzMilli`: `10000 -> 2000` (10.0% → 2.0% trigger rest deadzone)
  - `TrPullDzMilli`: `5000 -> 2000` (5.0% → 2.0% trigger pull deadzone)
- **Battery-Free USB Support**: `SupportNoBat = 1` (allows USB wired operation without a battery).
- **Fast Wi-Fi Boot**: Pure dual-mode (`HidOverGatt = 0`) for fast Wi-Fi startup.

### 2. Windows One-Click Firmware Flasher (`firmware_lab/`)
- `一键刷机-FlashFirmware.bat` / `flash_oneclick.ps1`:
  - Retail-only warning for DVT serials `91`–`94`. The current v1.5.0 one-click flow prints this warning but does **not** enforce a serial-number gate; verify the serial manually before flashing. Firmware selector: Dual-Mode 1000/250 Hz, Wired-Only 1000 Hz, or Stock `316382` restore.
  - Auto-detects `1FC9:0135` SDP mode and launches `firmware_lab/tools/zadig-2.9.exe` if `WinUSB` is not yet bound.
  - Runs `sdp_win/win_sdp_overrun.py` (supports `--permanent` `FIELD_RETURN` eFuse unlock with case-insensitive `REOPEN` confirmation), waits for re-enumeration, loads `flashloader`, and flashes Application B (`0x60840000`) via `stadiatool_win/stadiatool.py`.

### 3. One-Click BLE Wi-Fi Provisioner (`scripts/` & `tools/stadiacast-125hz/`)
- `scripts/wifi-setup-配置手柄WiFi.vbs` + `wifi-setup-配置手柄WiFi.ps1` + `tools/stadiacast-125hz/wifi_provision.py`:
  - Reuses `stadiacast.ble_provisioner` (`bleak` + `cryptography`) to send 2.4 GHz / 5 GHz Wi-Fi credentials over BLE when the controller is in blinking-orange setup mode (`Assistant + Capture` for ~6s).

### 4. Unified Wired & Wi-Fi Experience
- **Xbox 360 / PS4 Mode Switcher**: Two-button WinForms GUI (`scripts/switch-gamepad-gui.ps1`), hot-swaps both Wired (`wired_bridge.py`) and Wi-Fi (`launcher_125hz.py`) with zero duplicate virtual pads, fixed Wi-Fi PS4 L2/R2 triggers, and tactile rumble feedback (1× Xbox / 2× PS4).
- **Capture & Assistant + Fn Combos**:
  - Capture short press → `Win + PrtScn`; long press → `Win + Alt + R`.
  - Assistant single press (`< 1.0s`) → mic mute toggle with 880 / 440 Hz beep.
  - Hold Assistant (`>= 1.0s`) + D-Pad / `A` / `B` → Volume Up/Down, Prev/Next Track, Play/Pause, Mute (suppressed from game).
- **Auto Microphone Switching**: CoreAudio `IPolicyConfig` switches default mic to `Stadia Controller rev. A` when a 3.5mm headset is attached in wired mode, and `CABLE Output (VB-Audio Virtual Cable)` otherwise.
- **Status Query, Low-Battery Alert & Log Rotation**: `status-stadiaremote-状态查询.vbs` + `status_helper.py` stream-scans `server.jsonl` for accurate battery, mic, and receiver status; `wired_bridge.py` shows a bilingual popup if a Wi-Fi controller connects with `<= 15%` battery; `start`/`restart` VBS scripts auto-rotate `server.jsonl` above 30 MB.

---

## Directory Layout

- `firmware_lab/` — Custom firmware builder, `sdp_win`, `stadiatool_win`, Zadig, `out/`, and `一键刷机-FlashFirmware.bat`
- `tools/stadiacast-125hz/` — `launcher_125hz.py`, `patch-stadiacast.ps1`, `wired_bridge.py`, `status_helper.py`, `wifi_provision.py`, `ViGEmClient.dll`
- `scripts/` — Bilingual silent VBS/PS1 management scripts (start, stop, restart, status, mode switch, Wi-Fi setup, verified firmware download)
- `drivers/` — VB-CABLE and HidHide installers (auto-configured by `scripts/install-stadiaremote-安装配置.vbs`)
- `firmware/SHA256SUMS.md` — Stock/custom firmware and bundled tool checksums
- `tools/flasher/`, `docs/`, `configurator.html` — Legacy WebHID flasher and 169429 upgrade documentation/tools
- `StadiaRemote1.5.0使用说明-UserGuide.md` — Bilingual (English / 中文) end-user manual

The `stadiacast 1.4.0` receiver and ViGEmBus driver are not bundled in this source tree. Obtain them separately and place the receiver under `stadiacast\stadiacast-1.4.0-windows-x86_64\` before running the management scripts.

Google OTA binaries and generated custom firmware are also excluded from Git and release
archives. Run `scripts/download-firmware-下载固件.ps1` once to download the official OTA
images and verify their fixed SHA-256 values before using the flasher or builder.
