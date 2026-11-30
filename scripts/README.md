# scripts/

StadiaRemote v1.5.0 Windows management scripts.

| Script | Purpose |
|---|---|
| `install-stadiaremote-安装配置.vbs` | Install/configure VB-CABLE and HidHide, register logon autostart, create desktop shortcut |
| `start-stadiaremote-启动.vbs` | Start the receiver in the background |
| `restart-stadiaremote-重启.vbs` | Restart the receiver and wired bridge |
| `stop-stadiaremote-停止.vbs` | Stop receiver/bridge processes |
| `status-stadiaremote-状态查询.vbs` | Show receiver, battery, and microphone status |
| `switch-gamepad-切换手柄模式.vbs` | Launch the Xbox 360 / PS4 mode switcher |
| `wifi-setup-配置手柄WiFi.vbs` | Launch the BLE Wi-Fi provisioning GUI |
| `download-firmware-下载固件.ps1` | Download the official Google OTA images, verify SHA-256, and populate the local flasher/tool directories |

The `*.example` files are optional hand-editable templates for backup, provisioning, router DNS, and the local WebHID flasher.

## v1.5.0 path limitation

The ready-to-use v1.5.0 scripts currently expect the kit at `D:\google stadia` and use the author's WorkBuddy Python path. Edit those paths before running on another machine. Script-relative path cleanup is planned for v1.5.1.
