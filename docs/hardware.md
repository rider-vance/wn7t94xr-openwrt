# Hardware notes — I-O DATA WN-7T94XR

Derived from the stock boot log, the stock device tree, and bring-up on real
hardware. Nothing device-unique (per-unit MAC/calibration) is listed here.

## SoC / memory / flash
- **SoC:** Qualcomm IPQ5332 (quad Cortex-A53, aarch64). The stock QSDK runs a
  32-bit kernel, but the chip is 64-bit and OpenWrt builds `aarch64_cortex-a53`.
- **RAM:** 1 GiB.
- **Flash:** SPI-NAND, 128 MiB (GigaDevice GD5F1GM7REYIG), 2048-byte pages,
  128 KiB blocks, on-die 8-bit ECC. No bad blocks on the sampled unit.
- **Bootloader:** QSDK U-Boot 2016.01, machid `0x8060000` (AP-MI01.6),
  secure boot **off**, autoboot via `aq_load_fw 0x0 && bootipq`.

## Ethernet
Two PPE ports, each on a UNIPHY SerDes:

| PPE port | Link | Peer | Role |
|---|---|---|---|
| port1 / uniphy0 | 2.5G SGMII+ | QCA8386 switch | LAN1–3 |
| port2 / uniphy1 | USXGMII | Aquantia AQR113C (MDIO addr 0) | WAN |

- **Switch:** QCA8386, managed over MDIO, driven by the OpenWrt DSA driver
  (ported from PR #25902). CPU port is `2500base-x` fixed-link.
- **WAN PHY:** Aquantia AQR113C (C45 ID `0x31c31c13`). Its firmware lives on the
  NAND `0:ETHPHYFW` partition. OpenWrt reloads it from there via nvmem after a
  PHY reset (GPIO 33), so cold boot works without relying on U-Boot.
  - EEE must be disabled toward this PHY — the PPE MAC has no LPI, and an
    EEE-advertising PHY breaks unicast RX. Handled by a PPE patch.

## Wi-Fi
- **2.4 GHz:** IPQ5332 built-in radio (ath12k, AHB), board-id `0x12`.
- **5/6 GHz:** QCN9224 (ath12k, PCIe, dual-MAC), board-id `0x1006`.
- One wiphy with three radios; MLO over the internal WSI.
- Board data (BDF) and per-unit calibration come from the stock firmware / ART;
  see the main README and `scripts/build-bdf.py`.

## GPIO / misc
- GPIO 35: WPS button (active low) — also the U-Boot recovery trigger.
- GPIO 33: Aquantia PHY reset.
- No RTC: the clock starts at 1970 until NTP sync.

## Flash layout (summary)
24 partitions incl. dual boot slots: `SBL1`, `MIBIB`, `BOOTCONFIG`/`BOOTCONFIG1`
(A/B age), `QSEE`, `DEVCFG`, `APPSBL` (U-Boot), `ETHPHYFW`, `ART` (calibration),
`rootfs` / `rootfs_1` (A/B). OpenWrt installs into the `rootfs` UBI, which holds
`kernel`, `ubi_rootfs` and `rootfs_data` volumes.
