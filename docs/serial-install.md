# Serial + TFTP install (developers)

The most reliable path while developing. Requires opening the case and a 3.3 V
USB-UART adapter. **This writes NAND — read [recovery.md](recovery.md) first.**

## Console
- Header on the board, **115200 8N1**, 3.3 V logic.
- Wiring (cross): GND–GND, board TX → adapter RX, adapter TX → board RX.
- `console=ttyMSM0,115200n8`.

> ⚠️ Never feed 5 V into the console pins.

## Host network
Put the host NIC that is wired to a **LAN** port on a static address, e.g.
`192.168.1.10/24`, no gateway, DHCP client off. Run a TFTP server rooted at the
directory holding the image. Unplug the WAN cable during TFTP (the stock U-Boot
also ARPs on the WAN side).

## Interrupt U-Boot
Power on and spam space / Ctrl-C until the `IPQ5332#` prompt appears
(`reset` from the prompt, then spam again, is the repeatable way).

## RAM-boot the initramfs (no write)
```
# at IPQ5332#
setenv serverip 192.168.1.10
setenv ipaddr   192.168.1.11
tftpboot 0x44000000 openwrt-...-iodata_wn-7t94xr-nand-initramfs-uImage.itb
bootm   0x44000000
```
OpenWrt comes up in RAM; NAND is untouched. Good for testing before you commit.

## Install to NAND from the running initramfs
`sysupgrade` does **not** work here. This writes the **A** slot, replacing the stock
system there, using the A-slot (`-nand`) image. Copy the factory UBI to `/tmp`, then:
```
grep '"rootfs"' /proc/mtd        # must print exactly one line; note its number N
ubiformat /dev/mtdN -y -f /tmp/openwrt-...-iodata_wn-7t94xr-nand-squashfs-factory.ubi
reboot
```
This only boots if the A slot is the active one (the factory state).

The device then boots OpenWrt from NAND via the stock `bootipq`. Settings persist
in the `rootfs_data` overlay.

## Notes
- Keep `panic=10` in bootargs during tests so a panic auto-reboots.
- The stock U-Boot has no `iminfo`; inspect a FIT with `fdt addr <addr>` then
  `fdt list /configurations`.
