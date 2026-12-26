# OpenWrt on the I-O DATA WN-7T94XR (Wi-Fi 7 / IPQ5332)

**Community OpenWrt port for the I-O DATA WN-7T94XR.** This is an unofficial,
experimental project and is **not affiliated with or endorsed by I-O DATA**.

> ⚠️ **Experimental. Use at your own risk.** Flashing the wrong image or
> interrupting a write can brick the device. **There is no verified cable-free way
> back to the stock firmware** (see [Recovery](#recovery)); plan on needing a
> serial adapter. **No warranty of any kind.** Make and verify your own backups
> before you start.

日本語の説明は [下の「日本語」節](#日本語) にあります。

---

## Status

Verified on real hardware (one unit):

| Area | Status |
|---|---|
| Boot from NAND (A-side rootfs), stock U-Boot `bootipq` | ✅ working |
| RAM boot (TFTP initramfs) for development | ✅ working |
| LAN — 3 ports via QCA8386 DSA | ✅ working |
| WAN — Aquantia AQR113C | ✅ 1 Gbps link (no 10G peer available to test higher) |
| Wi-Fi 2.4 / 5 / 6 GHz (Wi-Fi 7 / EHT) | ✅ working |
| MLO (Multi-Link Operation, 3 links) | ✅ working (tested with an iPhone) |
| Aquantia PHY firmware | ✅ reloaded by Linux from the on-flash blob (no U-Boot dependency) |
| Install method A (stock Web UI, no UART) | ✅ verified end-to-end with a build that included the Wi-Fi board data; ⚠️ the exact prebuilt image published here (same target, board data removed) has **not** been booted on hardware |
| `sysupgrade` | ⚠️ not supported by the prebuilt image; added in `patches/0003`, not yet tested on hardware |
| U-Boot recovery mode (method B) | ❌ not working in our tests — do not rely on it |

> **About Wi-Fi in the prebuilt installer:** Wi-Fi (2.4/5/6 GHz, Wi-Fi 7, MLO)
> is fully working, but it needs a `board-2.bin` (board data) that is derived
> from the vendor firmware and is **not redistributable**. The prebuilt
> `installer/` image therefore ships **without** it — LAN and WAN are expected to
> work, and Wi-Fi is not expected to work until you add your own board data. A **self-built** image (see [Building](#building)) generates it
> locally and has Wi-Fi enabled. See [Enabling Wi-Fi](#enabling-wi-fi).

Known issues / caveats:

- **Occasional LAN RX stall at boot** (seen rarely): the switch port comes up
  but receives no frames until a reboot. Cause not yet identified.
- **10 GbE WAN untested** — only a 1 GbE peer was available.
- **No RTC** — the clock is at 1970 until NTP sync.
- **First boot after method A does an extra automatic reboot** (a few seconds):
  the stock Web UI leaves the data partition intact, so on first boot OpenWrt
  detects the leftover stock config, runs `firstboot`, and reboots once to come
  up clean. This is expected — see [Installation](#installation).
- **The default root password is empty.** Set one immediately after install —
  see [First login](#first-login).

## Hardware

| Component | Detail |
|---|---|
| SoC | Qualcomm IPQ5332 (quad Cortex-A53, aarch64) |
| RAM | 1 GiB |
| Flash | SPI-NAND, 128 MiB (GD5F1GM7REYIG), 2048-byte pages, on-die 8-bit ECC |
| Ethernet switch | QCA8386 (LAN1–3) via PPE/uniphy0, 2.5G SGMII+ |
| WAN PHY | Aquantia AQR113C via PPE/uniphy1, USXGMII |
| Wi-Fi | IPQ5332 built-in 2.4 GHz (AHB) + QCN9224 (PCIe, 5/6 GHz dual-MAC) |
| Bootloader | QSDK U-Boot 2016.01, secure boot **off** |
| Partitioning | dual rootfs (A/B), BOOTCONFIG, ART calibration, etc. |

The stock firmware is itself OpenWrt-based (Qualcomm QSDK). There is **no secure
boot and no cryptographic signature check** on the I-O DATA update path, which is
what makes an unsigned OpenWrt image installable.

## What's in this repo

| Path | Description |
|---|---|
| `patches/` | The OpenWrt source patch adding the `iodata_wn-7t94xr` targets |
| `installer/` | Wireless installer image (method A) + how it is built |
| `scripts/build-bdf.py` | Builds `board-2.bin` (Wi-Fi BDF) from the **official** firmware (uses `board2.py`) |
| `docs/` | Install, recovery and hardware notes |

**Not included (you must generate these yourself):** the Wi-Fi board data
(`board-2.bin` / BDF) and calibration are derived from I-O DATA's firmware and
are **not redistributed** here — neither as standalone files nor baked into the
prebuilt installer image. `scripts/build-bdf.py` downloads the official firmware
and extracts them locally. See [Building](#building) and [Enabling Wi-Fi](#enabling-wi-fi).

## Base tree & credits

- Built on **[perceival/openwrt-flint3](https://github.com/perceival/openwrt-flint3)**
  (branch `flint3-be9300`, `qualcommbe/ipq53xx`, kernel 6.18.55) — a community
  tree with working IPQ5332 PPE/uniphy Ethernet.
- QCA8386 DSA switch support is ported from **OpenWrt PR #25902** (Linksys
  SPNMX57, ipq50xx). Thanks to its authors.
- Upstream OpenWrt and the Qualcomm `qualcommbe` target maintainers.

## Installation

Three paths, from most convenient to most involved. **All of them write NAND —
back up first and read [Recovery](#recovery).**

### Method A — stock Web UI (wireless, no cables) — *recommended, verified*

The stock firmware-update page accepts an image in I-O DATA's package format
(a 64-byte header + a FIT + a trailing MD5). `installer/wn-7t94xr-openwrt-installer.img`
is exactly that: the header, a FIT whose single `ubi` section is the OpenWrt
rootfs, and the payload's MD5. Upload it on the stock **firmware update** page.

The stock updater checks only the manufacturer/product name in the header and
the payload MD5 — **no signature** — and writes the image to the **inactive A/B
slot**, then flips BOOTCONFIG. The stock system stays intact in the other slot,
but OpenWrt cannot switch back to it by itself (BOOTCONFIG is read-only there);
see [Recovery](#recovery).

> **First boot runs `firstboot` automatically.** The stock Web UI writes only the
> rootfs; it does **not** wipe the data partition, so the stock firmware's old
> `/etc/config/*` would otherwise linger in the overlay and break networking. A
> `uci-defaults` script (`90-reset-foreign-overlay`) detects that leftover config
> on first boot, runs `firstboot`, and reboots once so OpenWrt comes up with its
> own correct config. Expect one extra reboot the first time; it is silent and
> automatic. On a clean install the script does nothing. See `installer/README.md`.

### Method B — U-Boot recovery mode — *not working in our tests*

The vendor U-Boot contains a recovery web server (192.168.10.10). On our unit:

- holding **WPS while powering on did not enter it** (it booted normally);
- starting it by hand (`httpd` at the serial U-Boot prompt) brought the server
  up, but we never managed to connect to it or upload anything.

So it is **neither a verified install path nor a verified unbrick path**. The
script-FIT recipe (`recovery.its` + `flash.txt`) is kept under `installer/` for
anyone who wants to investigate.

### Method C — serial + TFTP (developers)

With a 3.3 V USB-UART on the console header (115200 8N1), interrupt U-Boot and
`tftpboot` the initramfs image, then write the UBI image with `ubiformat`.
See `docs/serial-install.md`.

## First login

This is a minimal image with **no LuCI web interface**. After install, reach the
router at **192.168.1.1** over a LAN port, via SSH or the serial console:

```sh
ssh root@192.168.1.1      # or: use the serial console at 115200 8N1
```

**The root password is empty by default** (standard OpenWrt first-boot state).
That means anyone on the LAN can log in as root until you set one, so do it
right away:

```sh
passwd        # set a root password; this also enables password SSH securely
```

If you prefer, add an SSH public key to `/etc/dropbear/authorized_keys` and then
disable password login in `/etc/config/dropbear`.

## Enabling Wi-Fi

The prebuilt installer ships **without** Wi-Fi board data, so after installing it
the radios stay off. To turn Wi-Fi on, generate the board data from the official
firmware **on your own machine** and copy it onto the router:

```sh
# On your own machine: extract the board data from the official firmware
python3 scripts/build-bdf.py --out /tmp/bdf
# -O: the router has no SFTP server
scp -O /tmp/bdf/board-iodata_wn-7t94xr.ipq5332 root@192.168.1.1:/lib/firmware/ath12k/IPQ5332/hw1.0/board-2.bin
scp -O /tmp/bdf/board-iodata_wn-7t94xr.qcn9274 root@192.168.1.1:/lib/firmware/ath12k/QCN9274/hw2.0/board-2.bin
# then reboot and configure /etc/config/wireless
```

This copy-in route has not been tested on hardware.

The simpler route is to **build your own image** (next section) — it bakes the
board data in during the build, so Wi-Fi works immediately.

## Building

The prebuilt `installer/` image corresponds to this source: base tree
**perceival/openwrt-flint3 at commit `cd14979`** (branch `flint3-be9300`, kernel
6.18.55), plus `patches/0001` and `patches/0002`, target `iodata_wn-7t94xr-nandB`,
with the `ipq-wifi-iodata_wn-7t94xr` package removed. `patches/0003` (sysupgrade)
is newer than the prebuilt image. (`patches/0002` was missing from the first
publication; without it the method-A image cannot be rebuilt.) (This is the GPL "corresponding source" for the GPL components in the
image; the base commit is pinned because `flint3-be9300` is a moving branch.)

```sh
git clone https://github.com/perceival/openwrt-flint3
cd openwrt-flint3
git checkout cd14979          # the pinned base the installer image was built from
git apply /path/to/this/repo/patches/*.patch

# Wi-Fi board data from the OFFICIAL firmware (not redistributed here).
# Downloads the official firmware, extracts the BDF, writes board-2.bin into the tree:
python3 /path/to/this/repo/scripts/build-bdf.py --out package/firmware/ipq-wifi/src

./scripts/feeds update -a && ./scripts/feeds install -a
make menuconfig    # target: Qualcomm Atheros 802.11be -> ipq53xx ; select iodata_wn-7t94xr-nandB for method A
make -j$(nproc)
```

Outputs land in `bin/targets/qualcommbe/ipq53xx/`:
- `...-iodata_wn-7t94xr-nandB-squashfs-factory.ubi` — the UBI packed into the
  method-A installer (targets the **B** slot, which is inactive when the stock
  firmware is running from the A slot)
- `...-iodata_wn-7t94xr-nand-squashfs-factory.ubi` — the same for the **A** slot
  (method C). Do not mix them up: an image built for the other slot will not boot.
- `...-squashfs-sysupgrade.bin` — for updating an OpenWrt that already includes
  `patches/0003`; untested so far
- `...-iodata_wn-7t94xr-initramfs-uImage.itb` — RAM-boot / serial install

> `mdio-tools` / `kmod-mdio-netlink` are **not** in the default image; they were
> only used while bringing up the Ethernet PHYs. Enable them in menuconfig if you
> need to debug the PHY/switch yourself.

## Recovery

**There is no verified way back to stock without a serial adapter.** What has
worked on our unit after a method-A install: RAM-boot an initramfs over serial +
TFTP and restore a backup of both BOOTCONFIG partitions, which makes U-Boot boot
the untouched stock slot again. Back these partitions up **before** installing.
Details in `docs/recovery.md`.

## MAC addresses

Addresses follow the vendor scheme, read from the ART partition at runtime
(nothing device-specific is hard-coded in this repo): LAN/bridge = ART slot 6;
2.4/5/6 GHz = that +1/+2/+3; WAN = ART slot 0 (the label MAC).

## Firmware provenance

To be explicit about what is and isn't in the prebuilt image:

- The **only** vendor-*extracted* blob this project ever used is the Wi-Fi
  `board-2.bin` (from the official firmware). It is **not** in the prebuilt
  image and **not** in this repo — you generate it yourself.
- The ath12k main firmware (`q6_fw*`, `iu_fw*`, `regdb.bin`, etc.) in the image
  comes from the standard OpenWrt packages `ath12k-firmware-ipq5332` /
  `ath12k-firmware-qcn9274` — the same blobs official OpenWrt images ship, with
  their Qualcomm `Notice.txt` included. (One generic `QCN9274/board-2.bin` from
  that package remains; it is the upstream file, not vendor-extracted.)
- The Wi-Fi **calibration** (ART) and the **Aquantia PHY firmware** are read
  from the device's own flash at runtime (nvmem / caldata hotplug) and are **not
  bundled**.

## Regulatory note (Japan / 技適)

This is a Japan-market device. Its stock firmware ships under Japanese radio-type
certification (技適). Custom firmware can change Wi-Fi channels/power, so once you
**enable Wi-Fi** you are responsible for operating within 電波法 — the 6 GHz band
in particular has conditions (e.g. indoor/low-power). All SSIDs are
disabled by default, so Wi-Fi is not started until you configure `wireless`; you can also just run it as a **wired
router** and leave the radios off. This is not legal advice.

## License

The patches and scripts here are provided under the **GNU GPL v2**, matching
OpenWrt and the Linux kernel. Firmware blobs belonging to I-O DATA / Qualcomm
are **not** redistributed here and remain under their original licenses; you
obtain them from the official firmware yourself. See
[Firmware provenance](#firmware-provenance) for exactly what the image contains.

---

## 日本語

I-O DATA **WN-7T94XR**（Wi-Fi 7 / IPQ5332）向けの **非公式・実験的な OpenWrt 移植**です。
**I-O DATA とは無関係**で、動作保証はありません。

> ⚠️ **自己責任で。** 誤ったイメージの書き込みや書き込み中断で文鎮化する恐れがあります。
> 配線不要の復旧手段（[Recovery](#recovery)）はありますが**無保証**です。開始前にバックアップを取り照合してください。

### 現状（実機 1 台で確認）

- NAND（A 面）からの起動、開発用の RAM 起動: ✅
- 有線 LAN 3 ポート（QCA8386 DSA）、WAN（AQR113C, 1Gbps リンク）: ✅
- Wi-Fi 2.4/5/6GHz（Wi-Fi 7/EHT）、MLO 3 リンク: ✅（iPhone で確認）
- Aquantia PHY FW は Linux がフラッシュ上の blob から再ロード（U-Boot 非依存）: ✅
- **方式 A（純正 Web UI 経由・配線不要）**: board data 入りビルドで実機検証済み ✅。ただし**ここで配布している
  プリビルトそのもの（board data を抜いたもの）は実機で未起動** ⚠️
- **`sysupgrade`**: プリビルトは**非対応**。`patches/0003` で追加したが実機未検証 ⚠️
- **U-Boot 救済モード（方式 B）**: 検証では**使えなかった**。復旧手段として当てにしないこと ❌
- **配布イメージの Wi-Fi について**: Wi-Fi は完全動作するが、純正ファーム由来で**再配布しない** `board-2.bin` が必要。
  このため `installer/` のプリビルトは board-2.bin を**含まず**（LAN/WAN は動作する見込み、Wi-Fi は各自が
  board data を投入するまで動作しない見込み）。**自前ビルド**なら board-2.bin がローカル生成され Wi-Fi 有効。手順は「ビルド」節。
- 既知の課題: ごくまれに起動時 LAN 受信が止まる（再起動で復帰）／10GbE 未検証／RTC なし／
  **方式 A の初回起動は自動 firstboot のため再起動が 1 回余分に入る**（数秒・自動）／
  **root パスワードは既定で空**（導入後すぐ `passwd` で設定すること）

### 導入方法

- **方式 A（純正 Web UI・配線不要／推奨・検証済み）**: 純正の更新画面に
  `installer/wn-7t94xr-openwrt-installer.img`（64 バイトの I-O DATA ヘッダ＋ubi 入り FIT＋末尾 MD5）を
  アップロード。純正はメーカー/製品名と MD5 だけを確認（**署名なし**）、**A/B の非アクティブ面**に書き
  BOOTCONFIG を切替。純正は元の面に残るが、OpenWrt 側から自力で切り戻すことはできない（「復旧」参照）。
  **初回起動で自動 firstboot**: 純正 Web UI は rootfs しか書き換えず、データ領域（overlay）に純正の
  旧 `/etc/config/*` が残るため、そのままだと LAN が壊れる。`uci-defaults` の `90-reset-foreign-overlay`
  が初回に旧設定を検出 → `firstboot` → 1 回だけ自動再起動し、OpenWrt 本来の設定で立ち上がる
  （クリーン導入では何もしない）。
- **方式 B（U-Boot 救済モード）— 検証では使えず**: WPS を押しながら電源 ON しても**救済モードに入らなかった**。
  シリアルから手動で `httpd` を起動するとサーバーは立ち上がるが、接続・アップロードには成功していない。
  **導入手段としても復旧手段としても未確認**。
- **方式 C（シリアル＋TFTP・開発者向け）**: USB-UART（3.3V, 115200 8N1）で U-Boot を止め、
  initramfs を `tftpboot` → OpenWrt 上で `ubiformat`。

### 初回ログイン

LuCI（Web 管理画面）を含まない最小イメージです。導入後は LAN ポート経由で **192.168.1.1** に
SSH またはシリアルコンソールで接続します（`ssh root@192.168.1.1` / シリアル 115200 8N1）。

**root パスワードは既定で空**（OpenWrt の初回起動の標準状態）です。設定するまで LAN 上の誰でも
root でログインできてしまうため、**導入後すぐに `passwd` でパスワードを設定**してください。
鍵認証にする場合は `/etc/dropbear/authorized_keys` に公開鍵を置き、`/etc/config/dropbear` で
パスワードログインを無効化します。

### ビルド

上記 English の手順参照。Wi-Fi の board データ（BDF/caldata）は**純正ファーム由来のため同梱せず**、
`scripts/build-bdf.py` が公式ファームを取得してローカルで生成します
（`--out package/firmware/ipq-wifi/src`）。デバッグ用の `mdio-tools`/`kmod-mdio-netlink` は既定イメージには含みません。

### 復旧

**シリアル接続なしで純正へ戻せると確認できた方法はありません。** 実機で成功したのは、シリアル＋TFTP で
initramfs を RAM 起動し、バックアップしておいた BOOTCONFIG 2 面を書き戻して純正面から起動させる方法です。
**導入前に必ずバックアップ**してください。詳細は `docs/recovery.md`。

### ファームの出所

- ベンダーから**抽出**した blob は Wi-Fi `board-2.bin` のみ。これはプリビルトにもリポジトリにも**含めず**、各自が生成。
- イメージ内の ath12k 本体ファーム（`q6_fw*` 等）は OpenWrt 標準パッケージ `ath12k-firmware-*` 由来＝公式 OpenWrt が配るのと同じもの（Qualcomm の `Notice.txt` 同梱）。残る汎用 `QCN9274/board-2.bin` は上流ファイルで抽出物ではない。
- ART キャリブレーションと Aquantia PHY ファームは**同梱せず**、起動時に実機フラッシュから読む。

### 技適・電波法について

本機は国内向けで、出荷時ファームは技適を取得済み。カスタムファームは Wi-Fi のチャンネル/出力を変え得るため、
**Wi-Fi を有効にした時点から**電波法の責任は利用者にある（特に 6GHz は屋内限定等の条件あり）。
SSID は既定ですべて無効で、各自が `wireless` を設定するまで Wi-Fi は起動しない。**有線ルーターとして無線を切ったまま使う**選択もできる。これは法的助言ではない。

### ライセンス

本リポジトリのパッチ・スクリプトは OpenWrt / Linux に合わせ **GPL v2**。
I-O DATA / Qualcomm のファーム blob は再配布せず、各自が公式ファームから取得します。
プリビルトは **perceival/openwrt-flint3 commit `cd14979` + patches/0001** から生成（GPL の対応ソース）。
イメージの中身の詳細は上記「ファームの出所」を参照。
