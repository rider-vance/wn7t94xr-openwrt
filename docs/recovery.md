# Recovery / returning to stock

The WN-7T94XR has a wireless recovery path in its bootloader, so a bad flash of
the `rootfs` is recoverable **without opening the case**. Keep a copy of the
official firmware and its checksum before you flash anything.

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

## Method 1 — U-Boot recovery web server (WPS) — the real unbrick
Works even if the installed system does not boot.

1. Set your PC to **192.168.10.1/24** and connect it to a LAN port.
2. **Hold the WPS button and power the unit on.** The bootloader prints
   `Join recovery mode.` and starts an HTTP server at **192.168.10.10**.
3. Open `http://192.168.10.10/` and upload the image:
   - To **return to stock**: upload the official `wn-7t94xr_v*.img`.
   - To (re)install OpenWrt: upload a method-B recovery FIT you build yourself
     from `installer/recovery.its` + `installer/flash.txt` and your own OpenWrt
     UBI. (No prebuilt OpenWrt recovery image is shipped — it would embed the
     non-redistributable Wi-Fi board data.)
4. The bootloader runs the image's embedded flash script and resets.

The uploaded image is an I-O DATA FIT (64-byte header + FIT). The stock one
reflashes the full system; the OpenWrt recovery image only rewrites the `rootfs`
UBI, validating the board `machid` first.

## Method 2 — from a running OpenWrt
If OpenWrt still boots, flash the official firmware with sysupgrade and force
vendor format:
```
sysupgrade -F -n /tmp/wn-7t94xr_v2.5.1.img
```
(`-F` because it is a foreign/vendor image. The stock updater normally writes the
inactive A/B slot and flips BOOTCONFIG.)

## Notes & safety
- The A/B layout means the OpenWrt stock-Web-UI installer (method A in the
  README) writes the **inactive** slot, so the running system is a fallback until
  BOOTCONFIG is switched.
- Do **not** interrupt power during a write.
- Boot-critical partitions (SBL/MIBIB/TZ/U-Boot/BOOTCONFIG/ART) are not touched
  by the OpenWrt images in this repo; only `rootfs` is written.
- Secure boot is off, and the vendor update path has no signature check — which
  is why these recovery options work, but also why you must be careful what you
  upload.
