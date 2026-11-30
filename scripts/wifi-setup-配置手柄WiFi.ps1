Add-Type -AssemblyName System.Windows.Forms
Add-Type -AssemblyName System.Drawing

$py = "C:\Users\nobodon\AppData\Local\Programs\WorkBuddy\resources\vendor\python\python.exe"
$script = "D:\google stadia\tools\stadiacast-125hz\wifi_provision.py"

$defaultSsid = ""
try {
    $wlan = netsh wlan show interfaces 2>$null | Out-String
    if ($wlan -match '(?m)^\s*SSID\s*:\s*(.+)$') {
        $defaultSsid = $Matches[1].Trim()
    }
} catch {}

$form = New-Object System.Windows.Forms.Form
$form.Text = "StadiaRemote - Wi-Fi Setup / 配置手柄 Wi-Fi"
$form.Size = New-Object System.Drawing.Size(450, 305)
$form.StartPosition = "CenterScreen"
$form.FormBorderStyle = "FixedDialog"
$form.MaximizeBox = $false
$form.MinimizeBox = $false
$form.TopMost = $true

$tip = New-Object System.Windows.Forms.Label
$tip.Text = "1) Turn ON PC Bluetooth / 打开电脑蓝牙`r`n2) Power on controller, hold Assistant + Capture (~6s) until blinking orange / 开机后长按 Assistant+Capture 约 6 秒至橙灯闪烁`r`n3) Enter Wi-Fi SSID & Password / 输入 Wi-Fi 名称与密码："
$tip.Location = New-Object System.Drawing.Point(16, 12)
$tip.Size = New-Object System.Drawing.Size(412, 62)
$form.Controls.Add($tip)

$lblSsid = New-Object System.Windows.Forms.Label
$lblSsid.Text = "Wi-Fi 名称 / SSID:"
$lblSsid.Location = New-Object System.Drawing.Point(16, 86)
$lblSsid.Size = New-Object System.Drawing.Size(130, 22)
$form.Controls.Add($lblSsid)

$tbSsid = New-Object System.Windows.Forms.TextBox
$tbSsid.Location = New-Object System.Drawing.Point(150, 83)
$tbSsid.Size = New-Object System.Drawing.Size(265, 24)
$tbSsid.Text = $defaultSsid
$form.Controls.Add($tbSsid)

$lblPwd = New-Object System.Windows.Forms.Label
$lblPwd.Text = "密码 / Password:"
$lblPwd.Location = New-Object System.Drawing.Point(16, 122)
$lblPwd.Size = New-Object System.Drawing.Size(130, 22)
$form.Controls.Add($lblPwd)

$tbPwd = New-Object System.Windows.Forms.TextBox
$tbPwd.Location = New-Object System.Drawing.Point(150, 119)
$tbPwd.Size = New-Object System.Drawing.Size(265, 24)
$tbPwd.UseSystemPasswordChar = $true
$form.Controls.Add($tbPwd)

$chkShow = New-Object System.Windows.Forms.CheckBox
$chkShow.Text = "Show password / 显示密码"
$chkShow.Location = New-Object System.Drawing.Point(150, 148)
$chkShow.Size = New-Object System.Drawing.Size(200, 22)
$chkShow.Add_CheckedChanged({ $tbPwd.UseSystemPasswordChar = -not $chkShow.Checked })
$form.Controls.Add($chkShow)

$lblStatus = New-Object System.Windows.Forms.Label
$lblStatus.Text = ""
$lblStatus.Location = New-Object System.Drawing.Point(16, 178)
$lblStatus.Size = New-Object System.Drawing.Size(405, 26)
$form.Controls.Add($lblStatus)

$btnGo = New-Object System.Windows.Forms.Button
$btnGo.Text = "开始配网 / Provision"
$btnGo.Location = New-Object System.Drawing.Point(150, 214)
$btnGo.Size = New-Object System.Drawing.Size(165, 36)
$btnGo.Add_Click({
    $ssid = $tbSsid.Text.Trim()
    if ([string]::IsNullOrEmpty($ssid)) {
        [System.Windows.Forms.MessageBox]::Show("Please enter Wi-Fi SSID. / 请输入 Wi-Fi 名称 (SSID)。", "StadiaRemote") | Out-Null
        return
    }
    $btnGo.Enabled = $false
    $lblStatus.Text = "Scanning & provisioning... / 正在扫描橙灯手柄并写入 Wi-Fi..."
    $form.Refresh()
    try {
        $psi = New-Object System.Diagnostics.ProcessStartInfo
        $psi.FileName = $py
        $pwdEsc = $tbPwd.Text.Replace('"', '\"')
        $ssidEsc = $ssid.Replace('"', '\"')
        $psi.Arguments = "`"$script`" --ssid `"$ssidEsc`" --password `"$pwdEsc`""
        $psi.RedirectStandardOutput = $true
        $psi.RedirectStandardError = $true
        $psi.UseShellExecute = $false
        $psi.CreateNoWindow = $true
        $p = [System.Diagnostics.Process]::Start($psi)
        $stdout = $p.StandardOutput.ReadToEnd()
        $stderr = $p.StandardError.ReadToEnd()
        $p.WaitForExit()
        if ($p.ExitCode -eq 0) {
            $lblStatus.Text = "Success! / 配网成功！"
            [System.Windows.Forms.MessageBox]::Show("Wi-Fi provisioned! Hold Stadia (~4s) to power off, then power back on.`r`n手柄 Wi-Fi 配网成功！请长按西瓜键关机后重新开机。`r`nSSID: $ssid", "StadiaRemote") | Out-Null
            $form.Close()
        } else {
            $lblStatus.Text = "Failed. / 配网失败，请检查提示。"
            $msg = ($stderr + "`r`n" + $stdout).Trim()
            [System.Windows.Forms.MessageBox]::Show("Provisioning failed / 配网失败：`r`n$msg", "StadiaRemote") | Out-Null
        }
    } finally {
        $btnGo.Enabled = $true
    }
})
$form.Controls.Add($btnGo)

[void]$form.ShowDialog()
