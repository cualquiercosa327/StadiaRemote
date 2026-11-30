# Firmware checksums

File: `ota.316382.stable-channel.gotham-pvt-b.da986392604309ea67eab5fa84f747e955f2875c.bin`

| Algorithm | Expected value |
|---|---|
| SHA1 | `da986392604309ea67eab5fa84f747e955f2875c` |
| SHA256 | `4545a7bcc889b911f19409ae363586806922c1423ca519ccdb44c595c1d9c261` |
| Size | `4163944` bytes |

Verify on Windows:

```cmd
certutil -hashfile ota.316382...bin SHA1
certutil -hashfile ota.316382...bin SHA256
```

Verify on Linux/macOS:

```sh
shasum -a 1 ota.316382*.bin
shasum -a 256 ota.316382*.bin
```

Do not flash unless both hashes match.

## StadiaRemote v1.5.0 custom images

Built from the stock `316382` image above with `firmware_lab/build_316382_custom.py`.

| File | SHA-256 | Size |
|---|---|---:|
| `firmware_lab/out/316382_1000hz_wired_only.bin` | `666023c3d3376be07bcfdb3e1acd5471fe383d0d6caadce1bc1b2b64445d3fcb` | 4163944 bytes |
| `firmware_lab/out/316382_1000hz_wired_250hz_wifi.bin` | `fa6e505ada18632d8a2c0a9bda8982bd20010bb62e6bb124ff17409f8ed2b5b0` | 4163944 bytes |

## Bundled flashing tool

| File | SHA-256 |
|---|---|
| `firmware_lab/tools/zadig-2.9.exe` | `4ecaa95df3da3621486a043aef8b3050b8bafe7c901402871e816229ef82039b` |

## Release archive

| File | SHA-256 |
|---|---|
| `StadiaRemote-v1.5.0-release.zip` | `ffcb096619227bf0f7f3c38b2f4e3197ae5f88ade41f289487f3fbcd714f785d` |

This is a Google OTA image. It is shipped inside the bundled WebHID flasher at
`../tools/flasher/src/data/` so the flasher works out of the box; the standalone
`firmware/` folder holds checksums only. If you need a separate copy, obtain it from a
community source and verify the hashes above before use. Use it only for restoring your
own controller. See `../NOTICE.md` for attribution and legal notes.
