# StadiaRemote 1.5.0 User Guide / StadiaRemote 1.5.0 使用说明

For **Wired USB Mode (1000 Hz)** and **Wi-Fi Wireless Mode (250 Hz)** with custom dual-mode `316382` firmware. Both modes share the exact same button & hotkey behavior.
适用于 **有线 USB 模式（1000 Hz）** 与 **Wi-Fi 无线模式（250 Hz）**（定制双模固件 `316382`），两端按键逻辑已完全同步。

> **Antivirus Notice / 杀毒软件提示**：If you use Huorong (火绒), 360, or Windows Defender, please add **`D:\google stadia`** to your antivirus trust/exclusion list **before running any scripts** so the flashing and silent background scripts are not blocked or removed by mistake.
> 如电脑装有火绒、360、Windows Defender 等安全软件，请先将 **`D:\google stadia`** 整个文件夹加入信任区 / 白名单，以免刷机或后台静默启动脚本被误拦。

---

## What's New in v1.5.0 / 本次 v1.5.0 更新内容

- **Dual-Mode High-Rate Custom `316382` Firmware / 定制双模高刷固件**：
  - **Wired USB 1000 Hz (1.0 ms)** & **5 GHz Wi-Fi 250 Hz (4.0 ms)** (`YetiMenuPollMs` menu poll also boosted from 20 Hz to **50 Hz / 20 ms**).
  - **有线 USB 1000 Hz（1.0 ms）** + **无线 Wi-Fi 250 Hz（4.0 ms）**（菜单态轮询同步从 20 Hz 提速至 **50 Hz / 20 ms**）。
  - **Hardware Deadzone Tuning / 硬件死区优化**：Stick center `12.5% → 3.5%`, outer `5.0% → 1.5%`; L2/R2 trigger rest `10.0% → 2.0%`, pull `5.0% → 2.0%`.
  - **Battery-Free USB Support / 无电池直连支持**：`SupportNoBat = 1` (wired USB works even without a battery).
- **One-Click Windows Flasher / Windows 一键自动刷机**：`firmware_lab\一键刷机-FlashFirmware.bat` automates SDP detection (`1FC9:0135`), Zadig WinUSB driver prompt, `FIELD_RETURN` unlock, flashing, and stock `316382` restore.
- **One-Click PC Setup & HidHide Integration / 一键安装配置与 HidHide 防双柄冲突**：`scripts\install-stadiaremote-安装配置.vbs` bundles and configures `VB-CABLE` + `HidHide` automatically.
- **One-Click BLE Wi-Fi Setup / 一键无线 Wi-Fi 配网**：`scripts\wifi-setup-配置手柄WiFi.vbs` provisions 2.4G/5G Wi-Fi over BLE without a mobile app.
- **Xbox 360 / PS4 Hot-Swap & Rumble Feedback / 手柄模式热切换与震动反馈**：Two-button GUI (`switch-gamepad-切换手柄模式.vbs`), no duplicate virtual pads, fixed Wi-Fi PS4 L2/R2 triggers, tactile rumble on switch (1× Xbox / 2× PS4).
- **Unified Capture / Assistant / Fn Hotkeys & Auto Mic Switch / 统一快捷键与自动切麦**：Capture screenshot/record, Assistant single-click mic mute with audio beep, hold `>= 1.0s` Fn media combos, automatic CoreAudio mic switching, accurate battery/status query, **boot-time low-battery (<= 15%) popup alert**, and 30 MB log auto-rotation.

---

## 1. One-Click Firmware Flashing / 一键刷机教程

For **Google Stadia Controller (Retail units only)** on Windows 10 / 11.
适用于 Windows 10 / 11 下的 **Google Stadia 零售版手柄** 一键升级双模高刷固件（有线 1000 Hz + Wi-Fi 250 Hz）或恢复原厂 `316382` 固件。

### 1.1 Prerequisites & Safety / 准备工作与安全须知
1. **Check Serial Number / 核对序列号（非常重要）**：Retail units only (`9A...`, `9B...`, etc.). **DO NOT flash** DVT engineering units whose serial starts with **`91` / `92` / `93` / `94`**.
   请核对机身背面序列号：**严禁用于 `91` / `92` / `93` / `94` 开头的 DVT 工程机**，普通零售版（如 `9A`、`9B` 开头）均可安全刷写。
2. **Antivirus Exclusion / 杀毒软件白名单**：Ensure `D:\google stadia` is in your antivirus trust list.
   确保 `D:\google stadia` 已加入杀毒软件信任区。
3. **USB Cable / 数据线**：Use a data-capable USB-C cable plugged directly into a motherboard USB port.
   使用带数据传输功能的 USB-C 线直插电脑主板接口。

### 1.2 Flashing Steps / 一键刷机步骤
1. **Launch Script / 打开一键刷机工具**：Double-click `D:\google stadia\firmware_lab\一键刷机-FlashFirmware.bat`.
   - **Firmware / 选择固件**：Press `Enter` (default `1`) for Dual-Mode High-Rate (USB 1000 Hz + Wi-Fi 250 Hz); choose `3` to restore stock `316382`.
   - **Permanent Unlock / 是否首次永久解锁**：
     - First time flashing custom firmware on a retail unit / **首次刷定制固件的新手柄**：Type **`y`** → Enter → type **`yes`** → Enter.
     - Already unlocked before or restoring stock / **之前已解锁过或只刷原厂**：Press **`Enter`** (default `N`).
2. **Enter SDP Mode (`1FC9:0135`) / 进入刷机模式**：
   - Unplug USB and power off the controller / 拔掉 USB 线并关机；
   - **Hold `...` (Options)** and plug in the USB cable / **按住 `...`（三个点）键不放**插上 USB 线；
   - Release `...`, then **hold `... + Assistant + A + Y` together for ~1s** / 松开后**同时按住 `... + Assistant + A + Y` 约 1 秒**。
3. **WinUSB Driver via Zadig (First Time Only) / 首次绑定 WinUSB 驱动（如弹出 Zadig）**：
   - Click `Options` → `List All Devices` → select `SE Blank RT Family` (or `FR Blank RT Family`, `1FC9:0135`) → choose `WinUSB` → click `Replace Driver` / `Install Driver` → close Zadig and press `Enter` in the console. *(Skipped automatically if already installed. / 若驱动已就绪会自动跳过。)*
4. **Confirm `REOPEN` & Wait / 确认解锁并等待刷完**：
   - If you chose permanent unlock, type **`REOPEN`** (case-insensitive) when prompted and press `Enter`.
   - Wait ~40–70 seconds without unplugging until green **`Flash complete! / 刷机成功！`** appears and the controller reboots automatically.

### 1.3 Restoring Stock Firmware / 恢复原厂固件
Run `一键刷机-FlashFirmware.bat`, choose **`3` (Restore Stock 316382)** and **`N`** for `--permanent`, then enter SDP mode to restore stock `316382` at any time.
随时可重新运行 `一键刷机-FlashFirmware.bat`，选 **`3`（恢复原厂 316382 固件）** 与 **`N`**，进刷机模式即可无损刷回原厂。

---

## 2. PC Driver Setup & HidHide / 电脑端驱动安装与 HidHide 说明

1. **Run One-Click Setup / 运行一键安装配置**：Plug in your Stadia Controller via USB, then double-click `D:\google stadia\scripts\install-stadiaremote-安装配置.vbs`.
   先用 USB 线插上手柄，再双击运行 `scripts\install-stadiaremote-安装配置.vbs`。
2. **What it configures automatically / 自动完成的配置**：
   - **VB-CABLE**：Installs the virtual audio cable for Wi-Fi wireless microphone support (`CABLE Output`). / 安装无线麦克风所需的虚拟音频线。
   - **HidHide**：Installs and auto-configures `HidHide` to hide the raw wired Stadia HID device (`VID_18D1&PID_9400`) from games while whitelisting StadiaRemote (`pythonw.exe`). / 安装并自动配置 `HidHide`，对游戏隐藏原厂有线 HID 设备，只放行桥接程序。
   - **Autostart & Shortcut / 开机自启与快捷方式**：Registers silent logon autostart and creates the Desktop `Restart StadiaRemote` shortcut. / 配置开机静默自启动与桌面重启快捷方式。
3. **Why HidHide Matters / 启用 HidHide 后的作用**：
   - **Prevents Double Input / 防止双倍输入冲突**：Without HidHide, games in wired mode detect **both** the raw Stadia HID controller and the virtual Xbox 360 / PS4 controller (causing double button presses or 2P conflict). With HidHide active, games only see the clean virtual Xbox 360 / PS4 controller.
     如果不启用 HidHide，有线模式下游戏会同时看到“原厂 Stadia 手柄 + 虚拟 Xbox/PS4 手柄”，导致按一下变两下或错位；启用后游戏只识别转换后的标准 Xbox 360 / PS4 手柄。
   - **Desktop Icon / 桌面图标提示**：If `HidHide Configuration Client` appears on your Desktop after installation, you can safely delete that shortcut — HidHide continues running silently in the background.
     安装后桌面如果出现 `HidHide Configuration Client` 快捷方式，可直接删掉，不影响后台隐藏功能（需要修改规则时从开始菜单搜 `HidHide` 即可）。

---

## 3. Wi-Fi Setup & Re-Provisioning / 手柄 Wi-Fi 配网与换网说明

To set up Wi-Fi for the first time, switch to a new router, or change between 2.4 GHz and 5 GHz Wi-Fi (no phone app required):
首次配置 Wi-Fi、换了新路由器或需要切换 2.4G / 5G Wi-Fi 时，无需手机 App，可直接在电脑上无线配网：

1. Turn **ON Bluetooth** on your Windows PC (no need to pair in Windows Settings).
   打开电脑 **蓝牙开关**（无需在 Windows 蓝牙设置里提前配对）。
2. Unplug USB, then press **`Stadia` (~1–2s)** to power on the controller.
   拔掉 USB 线，短按 **`Stadia（西瓜）键` 1–2 秒** 先把手柄开机。
3. **Hold `Assistant + Capture` together for ~6s** until the controller vibrates and the light **blinks orange** (setup mode).
   **同时长按 `Assistant（语音键）+ Capture（截图键）` 约 6 秒**，直到手柄震动、状态灯变为**橙色闪烁**（进入配网模式）。
4. Double-click `D:\google stadia\scripts\wifi-setup-配置手柄WiFi.vbs`, enter the exact **Wi-Fi SSID** (case-sensitive, e.g. `5G` suffix) and **Password**, then click **Provision / 开始配网**.
   双击 `scripts\wifi-setup-配置手柄WiFi.vbs`，输入准确的 **Wi-Fi 名称（注意大小写与 `5G` 后缀）** 和 **密码**，点击「开始配网 / Provision」。
5. After seeing the success message, **hold `Stadia` (~4s) to power off**, then press `Stadia` (~1s) to power back on.
   提示配网成功后，**长按 `Stadia（西瓜）键` 约 4 秒** 关机，再短按开机即可。

> **Notes / 正常现象提示**：
> - The **first** connection after a reset blinks white longer while re-registering; subsequent boots reconnect normally (~9s).
>   重置后**首次**连接新 Wi-Fi 时白灯会闪烁较长时间（需重新注册），连上一次后即恢复正常速度。
> - If two virtual controllers appear after re-provisioning, double-click **Restart StadiaRemote** on the Desktop to clear the old slot.
>   若首次重新配网后看到两个虚拟手柄，双击桌面 **重启 StadiaRemote** 清理旧记录即可。

---

## 4. Switching Between Wired & Wi-Fi / 有线与无线切换规则（重要）

- **No Hot-Plug Switching / 不支持热插拔切换**：You cannot switch directly between Wi-Fi and Wired USB while the controller is powered on.
  有线模式与 Wi-Fi 模式不能在开机状态下直接插拔切换。
- **Wi-Fi → Wired / 无线切有线**：While in Wi-Fi mode, **press and hold the `Stadia` button (~4s) to power off** first, then plug in the USB cable.
  在 Wi-Fi 连接状态下，必须先 **长按 `Stadia（西瓜）键`（约 4 秒）关机**，然后再插上 USB 数据线进入有线模式。
- **Wired → Wi-Fi / 有线切无线**：Unplug the USB cable (ensure the controller is off), then press **`Stadia` (~1s)** to power on and connect to `StadiaRemote`.
  拔掉 USB 数据线（确保手柄已关机），再按 **`Stadia（西瓜）键`（约 1 秒）** 开机连接电脑端 `StadiaRemote`。

---

## 5. Capture & Assistant Buttons / 常用功能键

| Action / 按键操作 | Function / 功能说明 | Shortcut / Behavior / 对应动作 |
| :--- | :--- | :--- |
| **Short press `Capture` / 短按截图键** | Screenshot / 立即截屏 | `Win + PrtScn` |
| **Long press `Capture` (~5s) / 长按截图键（约 5 秒）** | Start / Stop Screen Recording / 开始或停止录屏 | `Win + Alt + R` |
| **Single press `Assistant` (`< 1.0s`) / 单击语音键** | **Mic Mute Toggle / 麦克风开关** | **Wi-Fi**: Uses the controller's built-in mic (`CABLE Output`); 3.5mm headphones are **not** supported in Wi-Fi mode.<br>**Wired USB**: Requires a 4-pole 3.5mm headset plugged into the controller (`Stadia Controller rev. A`).<br>*(Beep: `880 Hz` = Mic On / 开麦, `440 Hz` = Mic Off / 闭麦)* |

> **Anti-Mispress / 防误触设计**：Fn combos activate only after holding `Assistant` for `>= 1.0s`, keeping single-click mic toggle completely separate.
> Fn 组合键需 **按住 `Assistant` 满 1 秒以上** 才会激活；单独单击开关麦克风与长按组合键完全隔离，互不冲突。

---

## 6. Fn Media Combos / Fn 媒体组合键（按住 `Assistant` 1 秒以上 + 其它键）

Hold `Assistant` for `>= 1.0s`, then press D-Pad / `A` / `B`. Those buttons are suppressed from the game while `Assistant` is held.
先按住 `Assistant` 超过 `1.0 秒`，再按对应方向键 / `A` / `B` 即可触发；触发时对应按键会自动屏蔽，不会误传给游戏手柄。

| Combo / 组合键 | Function / 功能说明 | System Action / 系统快捷键 |
| :--- | :--- | :--- |
| **`Assistant + D-Pad Up / 上`** | Volume Up / 音量 + | `Volume Up` |
| **`Assistant + D-Pad Down / 下`** | Volume Down / 音量 - | `Volume Down` |
| **`Assistant + D-Pad Left / 左`** | Previous Track / 上一曲 | `Media Previous` |
| **`Assistant + D-Pad Right / 右`** | Next Track / 下一曲 | `Media Next` |
| **`Assistant + A`** | Play / Pause / 播放或暂停 | `Media Play / Pause` |
| **`Assistant + B`** | System Mute Toggle / 系统静音开关 | `Volume Mute` |

---

## 7. Auto Microphone Switching / 麦克风与耳麦自动切换说明

- **Wi-Fi Mode / 无线模式**：Uses the controller's built-in mic only (3.5mm headset audio is not supported in Wi-Fi mode). Default Windows input switches to `CABLE Output (VB-Audio Virtual Cable)`.
  仅支持使用手柄内置麦克风（不支持 3.5mm 耳机），系统默认录音输入自动切换为 `CABLE Output (VB-Audio Virtual Cable)`，单击 `Assistant` 即可开关录音。
- **Wired USB Mode / 有线模式**：Plug a **4-pole 3.5mm headset with mic** into the controller. Default Windows input switches to `Stadia Controller rev. A` (unplugging switches back to `CABLE Output`).
  需在手柄底部 3.5mm 孔插入 **4 段式带麦耳机**，插上后系统默认输入自动切换为 `麦克风 (Stadia Controller rev. A)`，拔掉耳机或 USB 线后自动切回 `CABLE Output`。

---

## 8. Management Scripts / 常用管理脚本（`D:\google stadia\scripts\` & `firmware_lab\`）

- **One-Click Flasher / 一键刷机**: `firmware_lab\一键刷机-FlashFirmware.bat`
- **PC Setup & HidHide / 安装配置与驱动**: `scripts\install-stadiaremote-安装配置.vbs`
- **Configure Wi-Fi / 配置手柄 Wi-Fi**: `scripts\wifi-setup-配置手柄WiFi.vbs`
- **Restart / 重启服务** (Desktop shortcut `Restart StadiaRemote - 重启StadiaRemote`): `scripts\restart-stadiaremote-重启.vbs`
- **Switch Xbox 360 / PS4 / 切换手柄模式**: `scripts\switch-gamepad-切换手柄模式.vbs` (Rumble: 1× Xbox / 2× PS4)
- **Status & Battery / 状态与电量查询**: `scripts\status-stadiaremote-状态查询.vbs`
- **Start / Stop / 启动与停止**: `scripts\start-stadiaremote-启动.vbs` / `scripts\stop-stadiaremote-停止.vbs`
