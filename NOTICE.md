# NOTICE - Third-Party Components

This kit is **based on [stadiacast](https://github.com/jkfran/stadiacast)** and
bundles/references several open-source projects. All credits and licenses below belong
to their respective authors.

## stadiacast (core receiver)

- Repository: https://github.com/jkfran/stadiacast
- Authors: Francisco Jimenez Cabrera and the Stadiacast contributors
- License: MIT License
- Version used: 1.4.0 Windows x86_64
- Copyright (c) 2026 Francisco Jimenez Cabrera and the Stadiacast contributors
- Role: LAN-side receiver that impersonates the retired Stadia cloud, turns controller
  input into a virtual Xbox 360 gamepad, and streams audio to the headset jack.

> The original MIT notice is reproduced here:
>
> Permission is hereby granted, free of charge, to any person obtaining a copy of this
> software and associated documentation files (the "Software"), to deal in the Software
> without restriction, including without limitation the rights to use, copy, modify,
> merge, publish, distribute, sublicense, and/or sell copies of the Software, and to
> permit persons to whom the Software is furnished to do so, subject to the following
> conditions: the above copyright notice and this permission notice shall be included
> in all copies or substantial portions of the Software. THE SOFTWARE IS PROVIDED "AS IS",
> WITHOUT WARRANTY OF ANY KIND.

## stadiatool (backup / flash utility)

- Repository: https://github.com/GaryOderNichts/StadiaController
- Author: GaryOderNichts
- License: MIT License
- Copyright (c) 2023 GaryOderNichts
- Role: USB-based firmware dump, flashloader loading and soft reset.
- Modifications in this kit: patched read path for the restricted flashloader
  (`setupFlashRegs`, `IPRXFCR` rewrite before each read), hidapi backend to avoid
  Windows HID conflicts.
- License file: `firmware_lab/stadiatool_win/LICENSE.txt` (MIT, reproduced from
  the upstream project).

## nxp-sdp-overrun (SDP / HAB unlock)

- Repository: https://codeberg.org/tchebb/nxp-sdp-overrun
- Author: Thomas Hebb (tchebb)
- License: GNU General Public License v3.0 only (GPL-3.0-only)
- Copyright (c) 2026 Thomas Hebb
- Role: SDP buffer-overflow exploit used to unlock the i.MX RT1060 HAB signature
  check (including the permanent `FIELD_RETURN` eFuse path) before flashing.
- Files: `firmware_lab/sdp_win/` (`main.py`, `structtuple.py`, `targetmemory.py`,
  `win_sdp_overrun.py`). The original `Copyright (C) 2026 Thomas Hebb` and
  `SPDX-License-Identifier: GPL-3.0-only` headers are retained in the source.
- Local changes: CRLF/BOM conversion, two comment wording edits, and the Windows
  launcher `win_sdp_overrun.py`.
- License file: `firmware_lab/sdp_win/LICENSE` (GPL-3.0, reproduced from upstream).

## 0x-dogfood flasher (WebHID web flasher)

- Original: the Google Stadia Controller flasher page that was served at
  https://stadia.google.com/controller/ (proprietary, © Google).
- Archived by: Luigi Mannoni — https://github.com/luigimannoni/stadia-controller-flasher
  (public page: https://luigimannoni.github.io/stadia-controller-flasher/). The archive
  repository carries no open-source license; it is retained so device owners can keep
  flashing their own controllers after Google retired the original site.
- Community research credits (r/stadia): /u/ig-88ms, /u/debianite, /u/madushan1000 and
  /u/parkerlreed, for locating the hidden firmware files and documenting the process.
- Files: `tools/flasher/src/` (`index.html`, `app.js`, `app.css`, `bin.js`, localised
  controller strings, flashloader data binaries).
- Modification in this kit: added the `Revert to Wi-Fi mode (Dogfood only)` button and
  fixed the argument-count bug that made it unclickable.
- Note: included for archival/interoperability purposes only, so owners can restore
  their own devices. No license is claimed over the original Google code and no
  commercial use is intended.

## ffmpeg (headset audio & microphone decoding)

- Website: https://ffmpeg.org/
- License: LGPL-2.1+ with optional GPL components; the gyan.dev "essentials" build
  used here is licensed GPL v3 (https://www.gnu.org/licenses/gpl-3.0.html). Source
  code for the build is available from https://ffmpeg.org/download.html and
  https://www.gyan.dev/ffmpeg/builds/.
- Build used: gyan.dev essentials (v9.1), libopus enabled
- Note: not bundled in this repository; users download the build separately during
  setup (see `docs/08-tools-and-offline.md` for links and checksums).
- Role: Opus codec for controller microphone decoding (`--mic-device`) and headset audio (`--audio-source system`).

## VB-CABLE Virtual Audio Device (controller microphone routing)

- Website: https://vb-audio.com/Cable/
- Author: VB-Audio Software (Vincent Burel)
- License: Donationware (freeware for personal use; redistributed AS-IS without modification)
- License text: `drivers/VBCABLE/readme.txt` (LICENSE section, shipped with the
  original package); terms at https://vb-audio.com/Services/licensing.htm
- Version used: VB-CABLE Driver Pack 46
- Role: Virtual audio loopback cable enabling `CABLE Output (VB-Audio Virtual Cable)` as a Windows microphone input for the Stadia controller.

## HidHide (input device hiding)

- Repository: https://github.com/nefarius/HidHide
- Authors: Eric Korff de Gidts, Benjamin Höglinger-Stelzer and contributors
- License: MIT License
- Files: `drivers/HidHide/HidHide_1.5.230_x64.exe`
- Role: hides the physical Stadia controller from games so the virtual gamepad is
  the only visible input device.
- License file: `drivers/HidHide/LICENSE.txt` (MIT, reproduced from upstream).

## ViGEm (virtual gamepad)

- Repository: https://github.com/nefarius/ViGEmClient
- Author: Benjamin Höglinger-Stelzer (Nefarius)
- License: MIT License
- Copyright (c) 2018 Benjamin Höglinger-Stelzer
- Files: `tools/stadiacast-125hz/ViGEmClient.dll` (client library). The ViGEmBus
  driver itself is not bundled and is installed separately by the setup script;
  it is licensed BSD-3-Clause (https://github.com/nefarius/ViGEmBus).
- Role: ViGEmClient is used to expose a virtual Xbox 360 or PS4 gamepad on Windows.
- License file: `tools/stadiacast-125hz/ViGEmClient.LICENSE.txt` (MIT, reproduced
  from the upstream project).

## Zadig (WinUSB driver binding)

- Repository: https://github.com/pbatard/libwdi (Zadig is built from libwdi)
- Author: Pete Batard and libwdi contributors
- License: GNU General Public License v3.0 (GPL-3.0)
- Files: `firmware_lab/tools/zadig-2.9.exe` (bundled, unmodified)
- Role: binds WinUSB when the controller is in SDP mode; launched by the
  one-click flasher.
- License file: `firmware_lab/tools/LICENSE-zadig.txt` (GPL-3.0, reproduced from
  the upstream project). Source code is available at the repository above.

## Google firmware images (Gotham / Bruce)

- Files: `ota.*.stable-channel.gotham-pvt-*.bin` (Wi-Fi mode) and
  `bruce_dvt_a_dev_signed.bin` / `bruce_dvt_a_stage_signed.bin` /
  `bruce_pvt_a_prod_signed.bin` (Bluetooth mode)
- Origin: Google official firmware packages (Wi-Fi-mode OTA images; Bluetooth-mode
  images from the original Google Bluetooth updater)
- Role: restoring an own device to a working retail firmware, and the Bluetooth-mode
  upgrade path for controllers still on 169429.
- Note: none of these binaries are committed or bundled in the repository or in
  release archives. Wi-Fi-mode images: run `scripts/download-firmware-下载固件.ps1`
  to download the official OTA image and verify its fixed SHA-256. Bluetooth-mode
  images: obtain them from a community archive (see
  `docs/08-tools-and-offline.md`) and verify the SHA-256 listed there.
  The images remain Google's proprietary software and the Google Terms of Service
  (https://policies.google.com/terms) apply to them; evaluate applicable terms
  before any redistribution.

---

## Reuse and upstream contributions

The documentation, configurator and glue scripts added by this kit are MIT
licensed (see `LICENSE`). Upstream authors — in particular the maintainers of
stadiacast and nxp-sdp-overrun — are welcome to copy, modify, merge, publish and
redistribute any of this code in their own projects, including upstream
stadiacast, without asking for permission. The only condition is that the MIT
copyright notice and permission notice travel with any copied or substantially
used portion.

This permission covers only the code written for this kit. The bundled
third-party components listed above keep their own licenses (notably
nxp-sdp-overrun, GPL-3.0); those terms still apply to those files and this
project cannot relicense them.

Special thanks again to tchebb and jkfran — this project is based on stadiacast
and would not exist without their work.
