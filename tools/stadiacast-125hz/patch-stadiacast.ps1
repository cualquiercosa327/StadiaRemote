param(
    [string]$ExePath = "",
    [switch]$Restore
)

$ErrorActionPreference = "Stop"

# Precompiled zlib-compressed Python 3.13 marshal payload from launcher_125hz.py
$PatchedUlen = 33168
$PatchedSha256 = "ae97cd41992378934bdc18e79870ecf9ac0120b43279a38db90c139f71240bbb"
$PatchedB64 = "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"

function Read-UInt32BE([byte[]]$buf, [int]$off) {
    return ([uint32]$buf[$off] -shl 24) -bor ([uint32]$buf[$off+1] -shl 16) -bor ([uint32]$buf[$off+2] -shl 8) -bor [uint32]$buf[$off+3]
}

function Write-UInt32BE([byte[]]$buf, [int]$off, [uint32]$val) {
    $buf[$off]   = [byte](($val -shr 24) -band 0xFF)
    $buf[$off+1] = [byte](($val -shr 16) -band 0xFF)
    $buf[$off+2] = [byte](($val -shr 8) -band 0xFF)
    $buf[$off+3] = [byte]($val -band 0xFF)
}

if ([string]::IsNullOrWhiteSpace($ExePath)) {
    $kitRoot = Split-Path -Parent (Split-Path -Parent $PSScriptRoot)
    $v140 = Join-Path $kitRoot "stadiacast\stadiacast-1.4.0-windows-x86_64\stadiacast.exe"
    $v120 = Join-Path $kitRoot "stadiacast\stadiacast-1.2.0-windows-x86_64\stadiacast.exe"
    $ExePath = if (Test-Path -LiteralPath $v140) { $v140 } else { $v120 }
}

if (-not (Test-Path -LiteralPath $ExePath)) {
    throw "stadiacast.exe not found: $ExePath"
}

$ExePath = (Resolve-Path -LiteralPath $ExePath).Path
$OrigPath = "$ExePath.orig"

$running = Get-Process -Name ([System.IO.Path]::GetFileNameWithoutExtension($ExePath)) -ErrorAction SilentlyContinue |
    Where-Object { $_.Path -eq $ExePath }
if ($running) {
    throw "stadiacast.exe is currently running ($($running.Count) processes). Stop it first before patching/restoring."
}

if ($Restore) {
    if (-not (Test-Path -LiteralPath $OrigPath)) {
        throw "Backup not found: $OrigPath"
    }
    Copy-Item -LiteralPath $OrigPath -Destination $ExePath -Force
    Write-Host "Restored original stadiacast.exe from $OrigPath"
    exit 0
}

$patchBytes = [Convert]::FromBase64String($PatchedB64)
$sha = [System.Security.Cryptography.SHA256]::Create()
$actualSha = ([BitConverter]::ToString($sha.ComputeHash($patchBytes)) -replace "-", "").ToLowerInvariant()
if ($actualSha -ne $PatchedSha256) {
    throw "Embedded patch payload checksum mismatch."
}

if (-not (Test-Path -LiteralPath $OrigPath)) {
    Copy-Item -LiteralPath $ExePath -Destination $OrigPath -Force
    Write-Host "Saved original backup: $OrigPath"
} else {
    Write-Host "Using existing original backup: $OrigPath"
}

[byte[]]$exe = [System.IO.File]::ReadAllBytes($OrigPath)
[byte[]]$magic = 0x4D, 0x45, 0x49, 0x0C, 0x0B, 0x0A, 0x0B, 0x0E

$cookieIdx = -1
for ($i = $exe.Length - 88; $i -ge 0; $i--) {
    if ($exe[$i] -eq 0x4D -and $exe[$i+1] -eq 0x45 -and $exe[$i+2] -eq 0x49 -and
        $exe[$i+3] -eq 0x0C -and $exe[$i+4] -eq 0x0B -and $exe[$i+5] -eq 0x0A -and
        $exe[$i+6] -eq 0x0B -and $exe[$i+7] -eq 0x0E) {
        $cookieIdx = $i
        break
    }
}
if ($cookieIdx -lt 0) {
    throw "PyInstaller CArchive cookie not found in $OrigPath"
}

$pkgLen = [int](Read-UInt32BE $exe ($cookieIdx + 8))
$tocOff = [int](Read-UInt32BE $exe ($cookieIdx + 12))
$tocLen = [int](Read-UInt32BE $exe ($cookieIdx + 16))
$pyVer  = [int](Read-UInt32BE $exe ($cookieIdx + 20))
if ($pyVer -ne 313) {
    throw "Expected Python 3.13 frozen stadiacast 1.2.0/1.4.0 (got pyver=$pyVer)."
}

$pkgStart = $cookieIdx + 88 - $pkgLen
$pos = $pkgStart + $tocOff
$end = $pos + $tocLen

$entries = New-Object System.Collections.Generic.List[object]
$foundLauncher = $false

while ($pos -lt $end) {
    $entryLen = [int](Read-UInt32BE $exe $pos)
    $dpos     = [int](Read-UInt32BE $exe ($pos + 4))
    $dlen     = [int](Read-UInt32BE $exe ($pos + 8))
    $ulen     = [int](Read-UInt32BE $exe ($pos + 12))
    $cflag    = $exe[$pos + 16]
    $tflag    = $exe[$pos + 17]

    $nameEnd = $pos + 18
    while ($nameEnd -lt ($pos + $entryLen) -and $exe[$nameEnd] -ne 0) {
        $nameEnd++
    }
    $nameLen = $nameEnd - ($pos + 18)
    $nameBytes = New-Object byte[] $nameLen
    [Array]::Copy($exe, $pos + 18, $nameBytes, 0, $nameLen)
    $nameStr = [System.Text.Encoding]::UTF8.GetString($nameBytes)

    if ($nameStr -eq "launcher") {
        $blob = $patchBytes
        $ulen = $PatchedUlen
        $cflag = [byte]1
        $foundLauncher = $true
    } else {
        $blob = New-Object byte[] $dlen
        if ($dlen -gt 0) {
            [Array]::Copy($exe, $pkgStart + $dpos, $blob, 0, $dlen)
        }
    }

    $entries.Add([PSCustomObject]@{
        NameBytes = $nameBytes
        Blob      = $blob
        Ulen      = $ulen
        Cflag     = $cflag
        Tflag     = $tflag
    })
    $pos += $entryLen
}

if (-not $foundLauncher) {
    throw "launcher entry not found in CArchive."
}

$dataLen = 0
$tocOutLen = 0
foreach ($e in $entries) {
    $dataLen += $e.Blob.Length
    $rawLen = 18 + $e.NameBytes.Length + 1
    $tocOutLen += [int]([Math]::Floor(($rawLen + 15) / 16) * 16)
}

$tmpPath = "$ExePath.tmp"
$outLen = $pkgStart + $dataLen + $tocOutLen + 88
$out = New-Object byte[] $outLen
[Array]::Copy($exe, 0, $out, 0, $pkgStart)

$curData = $pkgStart
$curToc  = $pkgStart + $dataLen
$dposOut = 0

foreach ($e in $entries) {
    $blen = $e.Blob.Length
    if ($blen -gt 0) {
        [Array]::Copy($e.Blob, 0, $out, $curData, $blen)
        $curData += $blen
    }
    $rawLen = 18 + $e.NameBytes.Length + 1
    $entryLen = [int]([Math]::Floor(($rawLen + 15) / 16) * 16)
    Write-UInt32BE $out $curToc ([uint32]$entryLen)
    Write-UInt32BE $out ($curToc + 4) ([uint32]$dposOut)
    Write-UInt32BE $out ($curToc + 8) ([uint32]$blen)
    Write-UInt32BE $out ($curToc + 12) ([uint32]$e.Ulen)
    $out[$curToc + 16] = $e.Cflag
    $out[$curToc + 17] = $e.Tflag
    [Array]::Copy($e.NameBytes, 0, $out, $curToc + 18, $e.NameBytes.Length)
    $curToc += $entryLen
    $dposOut += $blen
}

$newCookieOff = $pkgStart + $dataLen + $tocOutLen
[Array]::Copy($exe, $cookieIdx, $out, $newCookieOff, 88)
$newPkgLen = [uint32]($dataLen + $tocOutLen + 88)
Write-UInt32BE $out ($newCookieOff + 8)  $newPkgLen
Write-UInt32BE $out ($newCookieOff + 12) ([uint32]$dataLen)
Write-UInt32BE $out ($newCookieOff + 16) ([uint32]$tocOutLen)

[System.IO.File]::WriteAllBytes($tmpPath, $out)
Move-Item -LiteralPath $tmpPath -Destination $ExePath -Force
Write-Host "Patched $ExePath successfully (125 Hz focus_game + Capture/Assistant patch enabled)."
