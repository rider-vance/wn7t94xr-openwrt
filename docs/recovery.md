# Recovery / returning to stock

> **Correction (2026-12-26):** earlier versions of this page said the device could
> be recovered without opening the case, and that `sysupgrade` could restore the
> stock firmware. **Neither is true as far as we have been able to verify.**

Plan on needing a 3.3 V serial adapter. Back up your partitions and keep a copy of
the official firmware before you flash anything.

## Get the official firmware (do this first)
I-O DATA publishes the firmware image. Download it and record its SHA-256:
```
curl -O http://iosupdate1.iodata.jp/lib/auto/wn/wn-7t94xr/wn-7t94xr_v2.5.1.img
sha256sum wn-7t94xr_v2.5.1.img
```
(The version/filename change over time; the current one is listed in
`http://iosupdate1.iodata.jp/lib/auto/wn/wn-7t94xr/wn-7t94xr_2.xml`.)
This same file is both the restore image and the source for the Wi-Fi board data
(`scripts/build-bdf.py`).

## What worked: serial + restoring BOOTCONFIG
After a method-A install the stock system is still intact in the other slot; only
BOOTCONFIG selects which slot boots. On our unit this brought stock back:

1. **Before installing**, back up both BOOTCONFIG partitions (`0:BOOTCONFIG` and
   `0:BOOTCONFIG1`) while stock is the active slot. They must come from your own unit.
2. RAM-boot an initramfs over serial + TFTP (see [serial-install.md](serial-install.md)).
   It must be one whose DTS leaves both BOOTCONFIG partitions writable. The targets
   in this repo keep them **read-only on purpose**, so you have to build such an
   image yourself by dropping `read-only;` from those two partitions.
3. Write the two backups back with `mtd write`, compare checksums, reboot.

Writing the wrong data to BOOTCONFIG can stop the device from booting.

## What did not work
- **U-Boot recovery web server (WPS):** holding WPS while powering on did not enter
  recovery mode on our unit. Starting it manually with `httpd` from the serial U-Boot
  prompt worked, but we never got a connection or an upload through.
- **`sysupgrade` with the official firmware from OpenWrt:** not supported. The
  prebuilt image has no sysupgrade support for this board, and `patches/0003` only
  accepts OpenWrt images.

## Notes & safety
- The A/B layout means the OpenWrt stock-Web-UI installer (method A in the
  README) writes the **inactive** slot; the stock slot is left untouched.
- Do **not** interrupt power during a write.
- Boot-critical partitions (SBL/MIBIB/TZ/U-Boot/BOOTCONFIG/ART) are not touched
  by the OpenWrt images in this repo; only `rootfs` is written.
- Secure boot is off and the vendor update path has no signature check, so be
  careful what you upload.
