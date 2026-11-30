Add-Type -AssemblyName System.Windows.Forms
Add-Type -AssemblyName System.Drawing

$modeFile = "D:\google stadia\gamepad_mode.txt"
$cur = "Xbox 360"
if (Test-Path $modeFile) {
    $raw = (Get-Content $modeFile -Raw).Trim().ToLower()
    if ($raw -eq "ps4" -or $raw -eq "ds4") { $cur = "PS4 (DualShock 4)" }
}

$form = New-Object System.Windows.Forms.Form
$form.Text = "StadiaRemote - Switch Mode / 切换手柄模式"
$form.Size = New-Object System.Drawing.Size(370, 165)
$form.StartPosition = "CenterScreen"
$form.FormBorderStyle = "FixedDialog"
$form.MaximizeBox = $false
$form.MinimizeBox = $false
$form.TopMost = $true

$lbl = New-Object System.Windows.Forms.Label
$lbl.Text = "Current / 当前模式: $cur`r`nSelect target mode (applies to Wired & Wi-Fi) / 请选择目标模式："
$lbl.Location = New-Object System.Drawing.Point(18, 15)
$lbl.Size = New-Object System.Drawing.Size(330, 44)
$form.Controls.Add($lbl)

$btnXbox = New-Object System.Windows.Forms.Button
$btnXbox.Text = "Xbox 360"
$btnXbox.Location = New-Object System.Drawing.Point(32, 72)
$btnXbox.Size = New-Object System.Drawing.Size(135, 36)
$btnXbox.Add_Click({
    [System.IO.File]::WriteAllText($modeFile, "xbox", [System.Text.Encoding]::ASCII)
    [System.Windows.Forms.MessageBox]::Show("Switched to Xbox 360 mode (Wired & Wi-Fi active).`r`n已切换为 Xbox 360 模式（有线 & 无线均生效）。", "StadiaRemote") | Out-Null
    $form.Close()
})
$form.Controls.Add($btnXbox)

$btnPs4 = New-Object System.Windows.Forms.Button
$btnPs4.Text = "PS4"
$btnPs4.Location = New-Object System.Drawing.Point(188, 72)
$btnPs4.Size = New-Object System.Drawing.Size(135, 36)
$btnPs4.Add_Click({
    [System.IO.File]::WriteAllText($modeFile, "ps4", [System.Text.Encoding]::ASCII)
    [System.Windows.Forms.MessageBox]::Show("Switched to PS4 (DualShock 4) mode (Wired & Wi-Fi active).`r`n已切换为 PS4 (DualShock 4) 模式（有线 & 无线均生效）。", "StadiaRemote") | Out-Null
    $form.Close()
})
$form.Controls.Add($btnPs4)

[void]$form.ShowDialog()
