param()

$ErrorActionPreference = "Stop"
[Net.ServicePointManager]::SecurityProtocol = [Net.SecurityProtocolType]::Tls12

$root = Split-Path -Parent $PSScriptRoot
$destinations = @(
    (Join-Path $root "firmware_lab\stadiatool_win\data"),
    (Join-Path $root "tools\flasher\src\data")
)
$baseUrl = "https://edgedl.me.gvt1.com/edgedl/googletv-eureka/stable-channel/"
$firmware = @(
    [pscustomobject]@{
        Name = "ota.316382.stable-channel.gotham-pvt-b.da986392604309ea67eab5fa84f747e955f2875c.bin"
        Size = 4163944
        Sha256 = "4545a7bcc889b911f19409ae363586806922c1423ca519ccdb44c595c1d9c261"
    },
    [pscustomobject]@{
        Name = "ota.282115.stable-channel.gotham-pvt-a.214f6fe20f7b993046c77a9245c5805b056882dc.bin"
        Size = 4163944
        Sha256 = "269bb21160ea6d1366e71bb9c9b148e2782ea967b81c7b6ff038e7d49b61e00f"
    }
)

function Test-FirmwareFile([string]$Path, $Item) {
    if (-not (Test-Path -LiteralPath $Path -PathType Leaf)) { return $false }
    if ((Get-Item -LiteralPath $Path).Length -ne $Item.Size) { return $false }
    $actual = (Get-FileHash -LiteralPath $Path -Algorithm SHA256).Hash.ToLowerInvariant()
    return $actual -eq $Item.Sha256
}

foreach ($item in $firmware) {
    foreach ($dir in $destinations) {
        New-Item -ItemType Directory -Path $dir -Force | Out-Null
    }

    $source = $null
    foreach ($dir in $destinations) {
        $candidate = Join-Path $dir $item.Name
        if (Test-FirmwareFile $candidate $item) {
            $source = $candidate
            break
        }
    }

    if (-not $source) {
        $source = Join-Path $destinations[0] $item.Name
        $temp = Join-Path $destinations[0] ".$($item.Name).$PID.tmp"
        try {
            Write-Host "Downloading $($item.Name)"
            Invoke-WebRequest -Uri ($baseUrl + $item.Name) -OutFile $temp -UseBasicParsing
            if (-not (Test-FirmwareFile $temp $item)) {
                throw "Firmware size or SHA-256 mismatch; refusing to install: $($item.Name)"
            }
            Move-Item -LiteralPath $temp -Destination $source -Force
        }
        finally {
            if (Test-Path -LiteralPath $temp) { Remove-Item -LiteralPath $temp -Force }
        }
    }

    foreach ($dir in $destinations) {
        $target = Join-Path $dir $item.Name
        if (-not [string]::Equals($source, $target, [StringComparison]::OrdinalIgnoreCase)) {
            Copy-Item -LiteralPath $source -Destination $target -Force
        }
    }

    $hash = (Get-FileHash -LiteralPath $source -Algorithm SHA256).Hash.ToLowerInvariant()
    Write-Host "Verified $($item.Name) | SHA256 $hash"
}

Write-Host "Firmware downloaded and verified. The binaries are local-only and ignored by Git."
