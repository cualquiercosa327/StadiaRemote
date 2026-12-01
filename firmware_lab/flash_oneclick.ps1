$ErrorActionPreference = "Stop"

# All paths are resolved relative to this script so the repo works from any
# clone location. Override the Python interpreter with $env:STADIA_PY if needed.
$fwLab   = $PSScriptRoot                      # firmware_lab/

$py = if ($env:STADIA_PY) { $env:STADIA_PY } else { "python" }
if (-not (Get-Command $py -ErrorAction SilentlyContinue)) {
    Write-Host "Python was not found in PATH." -ForegroundColor Red
    Write-Host "请先安装 Python，或将环境变量 STADIA_PY 设置为 python.exe 的完整路径。" -ForegroundColor Red
    exit 1
}

$sdpDir  = Join-Path $fwLab "sdp_win"
$toolDir = Join-Path $fwLab "stadiatool_win"
$zadig   = Join-Path $fwLab "tools\zadig-2.9.exe"

$fwDual  = Join-Path $fwLab "out\316382_1000hz_wired_250hz_wifi.bin"
$fwWired = Join-Path $fwLab "out\316382_1000hz_wired_only.bin"
$fwStock = Join-Path $toolDir "data\ota.316382.stable-channel.gotham-pvt-b.da986392604309ea67eab5fa84f747e955f2875c.bin"

Write-Host "==================================================================" -ForegroundColor Cyan
Write-Host "  StadiaRemote v1.5.0 - Windows One-Click Flasher / 一键自动刷机工具" -ForegroundColor Cyan
Write-Host "==================================================================" -ForegroundColor Cyan
Write-Host ""
Write-Host "[WARNING / 警告] Retail units only! Do NOT use on DVT units (serial starting with 91/92/93/94)." -ForegroundColor Yellow
Write-Host "                 仅限零售版手柄！请确认背面序列号不是 91/92/93/94 开头的 DVT 工程机。" -ForegroundColor Yellow
Write-Host ""
Write-Host "Select firmware / 请选择要刷入的固件："
Write-Host "  1) [Recommended / 推荐] Dual-Mode High-Rate (USB 1000 Hz + Wi-Fi 250 Hz)"
Write-Host "  2) Wired-Only High-Rate (USB 1000 Hz + Stock Wi-Fi 125 Hz)"
Write-Host "  3) Restore Stock 316382 / 恢复原厂 316382 固件"
$choice = Read-Host "Enter number (default 1) / 请输入编号 (默认 1)"
if ([string]::IsNullOrWhiteSpace($choice)) { $choice = "1" }

$targetFw = switch ($choice.Trim()) {
    "1" { $fwDual }
    "2" { $fwWired }
    "3" { $fwStock }
    default { throw "Invalid choice / 无效选项: $choice" }
}
if (-not (Test-Path -LiteralPath $targetFw)) {
    throw "Firmware not found / 未找到固件文件: $targetFw"
}
Write-Host "Selected / 已选择固件: $targetFw" -ForegroundColor Green
Write-Host ""

Write-Host "Is this a BRAND-NEW retail controller needing permanent unlock (FIELD_RETURN eFuse)?"
Write-Host "这是否是【首次刷定制固件的全新零售手柄】（尚未烧写 FIELD_RETURN 解锁熔丝）？"
Write-Host "  - Y = First time flashing custom firmware / 首次刷定制固件必选（可随时刷回原厂）"
Write-Host "  - N = Already unlocked before or restoring stock / 之前已解锁过或只刷原厂选 N"
$permChoice = Read-Host "Permanent unlock (--permanent)? / 是否执行永久解锁？[y/N]"
$usePermanent = $false
if ($permChoice.Trim().ToLower() -eq "y") {
    $confirm = Read-Host "Confirm irreversible FIELD_RETURN eFuse blow (type YES) / 二次确认：请输入 YES 继续"
    if ($confirm.Trim() -ieq "yes") {
        $usePermanent = $true
    } else {
        throw "Cancelled. / 已取消操作。"
    }
}

Write-Host ""
Write-Host "Put controller into SDP mode (1FC9:0135) / 请按以下步骤进入 SDP 刷机模式：" -ForegroundColor Yellow
Write-Host "  1. Unplug USB and power off / 拔掉 USB 线，确保手柄已关机；"
Write-Host "  2. Hold [...] (Options) and plug in USB / 按住【...（三个点）】键不放，插上 USB 数据线；"
Write-Host "  3. Release [...], then hold [... + Assistant + A + Y] for ~1s / 松开后同时按住【... + Assistant + A + Y】约 1 秒。"
Write-Host ""

$modeFound = ""
while ($true) {
    $check = & $py -c "
import libusb_package, usb.core, usb.util
if libusb_package.find(idVendor=0x15a2, idProduct=0x0073) is not None:
    print('FLASHLOADER')
    raise SystemExit(0)
dev = libusb_package.find(idVendor=0x1fc9, idProduct=0x0135)
if dev is None:
    print('NONE')
    raise SystemExit(0)
try:
    try: dev.set_configuration()
    except Exception: pass
    cfg = dev.get_active_configuration()
    usb.util.claim_interface(dev, cfg[(0,0)].bInterfaceNumber)
    print('SDP_OK')
except Exception as e:
    print('SDP_NODRIVER:' + str(e))
" 2>&1

    if ($check -match 'FLASHLOADER') {
        $modeFound = "FLASHLOADER"
        Write-Host "Detected Flashloader mode (15A2:0073). / 检测到手柄已处于 Flashloader 模式。" -ForegroundColor Green
        break
    } elseif ($check -match 'SDP_OK') {
        $modeFound = "SDP"
        Write-Host "Detected SDP (1FC9:0135) with WinUSB ready! / 检测到 SDP 设备且 WinUSB 驱动正常！" -ForegroundColor Green
        break
    } elseif ($check -match 'SDP_NODRIVER') {
        Write-Host "1FC9:0135 detected, but WinUSB driver is not installed! / 检测到 1FC9:0135，尚未绑定 WinUSB 驱动！" -ForegroundColor Yellow
        Write-Host "Launching Zadig / 正在启动 Zadig，请按以下步骤："
        Write-Host "  1. Options -> List All Devices"
        Write-Host "  2. Select 'SE/FR Blank RT Family' (1FC9:0135)"
        Write-Host "  3. Target driver = WinUSB -> Replace Driver / Install Driver"
        if (Test-Path -LiteralPath $zadig) {
            Start-Process -FilePath $zadig
        }
        Read-Host "Press Enter after driver installation / 驱动安装完成后请按回车继续检测..."
    } else {
        Start-Sleep -Milliseconds 1000
    }
}

if ($modeFound -eq "SDP") {
    Write-Host ""
    Write-Host "[1/3] Running SDP overrun unlock... / 正在执行 SDP 溢出解锁..." -ForegroundColor Cyan
    Set-Location $sdpDir
    if ($usePermanent) {
        & $py win_sdp_overrun.py --permanent
    } else {
        & $py win_sdp_overrun.py
    }
    if ($LASTEXITCODE -ne 0) { throw "win_sdp_overrun.py failed! / 执行失败！" }

    Write-Host "Waiting for SDP (1FC9:0135) to re-enumerate... / 等待 SDP 设备重新就绪..."
    for ($i = 0; $i -lt 20; $i++) {
        Start-Sleep -Milliseconds 500
        $sdpReady = & $py -c "import libusb_package; print('1' if libusb_package.find(idVendor=0x1fc9, idProduct=0x0135) else '0')" 2>$null
        if ($sdpReady -eq "1") { break }
    }

    Write-Host ""
    Write-Host "[2/3] Loading Flashloader... / 正在加载 Flashloader..." -ForegroundColor Cyan
    Set-Location $toolDir
    & $py stadiatool.py flashloader
    if ($LASTEXITCODE -ne 0) { throw "stadiatool.py flashloader failed! / 执行失败！" }

    Write-Host "Waiting for Flashloader (15A2:0073)... / 等待 15A2:0073 重新枚举..."
    $ready = $false
    for ($i = 0; $i -lt 20; $i++) {
        Start-Sleep -Milliseconds 500
        $fl = & $py -c "import libusb_package; print('1' if libusb_package.find(idVendor=0x15a2, idProduct=0x0073) else '0')" 2>$null
        if ($fl -eq "1") { $ready = $true; break }
    }
    if (-not $ready) { throw "Timed out waiting for 15A2:0073! / 等待 Flashloader 超时！" }
}

Write-Host ""
Write-Host "[3/3] Flashing firmware to Application B (0x60840000), do NOT unplug... / 正在写入固件，请勿拔线..." -ForegroundColor Cyan
Set-Location $toolDir
& $py stadiatool.py flash_firmware $targetFw
if ($LASTEXITCODE -ne 0) { throw "stadiatool.py flash_firmware failed! / 写入失败！" }

Write-Host ""
Write-Host "==================================================================" -ForegroundColor Green
Write-Host "  Flash complete! Controller rebooted with new firmware." -ForegroundColor Green
Write-Host "  刷机成功！手柄已自动重启并应用新固件。" -ForegroundColor Green
Write-Host "==================================================================" -ForegroundColor Green
