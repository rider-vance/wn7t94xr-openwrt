# WN-7T94XR OpenWrt 導入イメージ（方式A: 純正 Web UI / sysupgrade 経路）

## これは何
純正ファームの管理画面（ファームウェア更新）からアップロードして OpenWrt を入れるためのイメージ。
配線（UART はんだ付け）不要。純正の A/B 二面構成の**非アクティブ面に書き込み** BOOTCONFIG を切り替えるため、
純正側は残るが、戻すにはシリアル接続が必要（`../docs/recovery.md`）。

## 形式（2026-12-18 iodatahota 逆アセンブルで最終確定）
純正 Web UI にアップロードするファイルは **生バイナリ**（tar.gz ではない）。構造は 3 連結：
```
wn-7t94xr-openwrt-installer.img =
    [64 バイト I-O DATA ヘッダ] + [payload = FIT] + [payload の md5sum を表す 32 文字 ASCII]
```
- ヘッダ: 0x00 `I-ODATA`（7 バイト）+ **バイト 7 = 0x00**（0=通常, 0x53'S'=tar.gz 版を要求する亜種）/ 0x08 `WN-7T94XR`（9 バイト、続く 23 バイトは 0）/ **0x28** version(`2.5.1`) / 0x38 `00000000`(OEMID、8 バイト)。純正 `wn-7t94xr_v2.5.1.img`（iosupdate1.iodata.jp の OTA 配布物）のヘッダとバイト完全一致。
- 末尾 32 バイト = payload（＝ヘッダと末尾 md5 を除いた中間部）の `md5sum` の 16 進文字列。純正はこれと payload の md5 を照合する。
- payload の FIT は `ubi` セクション 1 つ（= OpenWrt の squashfs-factory UBI）。純正 `platform_check_image`(NAND) は「FIT + `ubi` セクション + `dumpimage -c`(crc)」のみ要求（**暗号署名なし**）。

### 純正の検査経路（iodatahota/FcgiApp 逆アセンブルで確定）
`POST /api/v1/system/firmware` → FcgiApp `handle_system_firmware` が本文を `/tmp/firmware.bin` に保存 →
`elecomupg.sh` が `mv /tmp/firmware.bin → /tmp/.fwimg/decrypted_firmware_file` →
`/usr/sbin/iodatahota -v`（`VerifyFirmware` 0x12778）が decrypted_firmware_file の
**先頭ヘッダを照合**（製造者名 `I-ODATA`@0 / 製品名 `WN-7T94XR`@8 / OEMID `00000000`@0x38）→
**先頭 64B と末尾 32B を外して `/tmp/firmware.bin`（＝payload）化**（0x12560）→
（ヘッダ byte7=='S' のときだけ `tar -xzf`。通常版は展開しない）→
**MD5 照合**: `md5sum /tmp/firmware.bin` と「末尾 32B」が一致するか（0x12380）→ `/tmp/Download_Verify_Result` に `Verify Success`/`Fail`。
成功時のみ FcgiApp が `iodatahota -u` → `sysupgrade -v /tmp/firmware.bin`（＝payload を書き込み）。
失敗すると JSON `{"result":3}` を返し、画面に「ファイルが壊れています。ファイルを確認してください。」と出る。
**初版 3 回の失敗原因 = 末尾 32B の MD5 が無かったこと（および 3 回目の tar.gz 化は byte7≠'S' のため誤り）。本版で MD5 を付与して解決。**

## 同梱ファイル
- `wn-7t94xr-openwrt-installer.img` = 方式 A でアップロードする本体（[ヘッダ]+[FIT(nandB ubi)]+[MD5]）。md5 / sha256 は `SHA256SUMS`。
- `installer.its` / `recovery.its` / `flash.txt` = 生成レシピ（text）。中の ubi は自分のビルド成果物
  `openwrt-qualcommbe-ipq53xx-iodata_wn-7t94xr-nandB-squashfs-factory.ubi`（純正が A 面で動く間、方式 A は**非アクティブな B 面**に書くので B 面用 ubi）を指す。
- 生の `.ubi` / `.itb` / 中間 `.img` は**同梱しない**（ベンダー由来 BDF を内包するため。下記 Wi-Fi 参照）。

## Wi-Fi（board-2.bin）について
Wi-Fi は完全動作するが、必要な `board-2.bin`（board data）は**純正ファーム由来で再配布しない**方針。
このため本 installer.img は board-2.bin を**含まない**（ath12k 本体 FW は OpenWrt 標準パッケージ由来で同梱・再配布可）。
→ 導入直後は **LAN/WAN は動作、Wi-Fi は動作しない見込み**（未検証）。Wi-Fi を使うには各自が公式ファームから board-2.bin を
生成して投入するか（リポジトリ README「Enabling Wi-Fi」）、自前ビルド（ipq-wifi 入り）で焼き込む。

## 初回起動時の自動 firstboot（重要）
純正 Web UI は **rootfs しか書き換えず、データ領域（overlay = rootfs_data）を初期化しない**。
そのため純正ファームの旧 `/etc/config/network`（存在しない `eth1` をブリッジ、192.168.0.1 等）や `/etc/rc.local` が
overlay に残り、OpenWrt 本来の squashfs 側設定を上書きして **LAN が全く上がらない**。
対策として `uci-defaults/90-reset-foreign-overlay` を同梱し、初回起動で旧設定の痕跡を検出したら
`firstboot` で overlay を初期化 → 1 回だけ自動再起動し、board.d から正しい設定を再生成する。
クリーン導入（overlay が空）では何もせず、次のクリーン起動で本スクリプト自身も消える。
**2026-12-18/19 に、board data 入りの同等ビルドで実機検証済み。**

## 初回ログインと root パスワード
本イメージは LuCI/Web UI を含まない。初回は LAN 経由で 192.168.1.1 に SSH かシリアルで入る。
**root パスワードは OpenWrt 既定どおり空**（board.json に credentials を持たせていない）。
これは純正 Web UI のログインパスワードとは無関係（別システム）。設定するまで LAN 上から
パスワードなしで root ログインできるため、**導入後すぐ `passwd` で設定すること**。

## 使い方（※実機書き込みは自己責任）
1. 純正管理画面の「ファームウェア更新」でこの `wn-7t94xr-openwrt-installer.img`（生バイナリ、[ヘッダ]+[FIT]+[MD5]）をアップロード。
2. 非アクティブ面に書かれ、再起動で OpenWrt が起動。
3. 純正へ戻す場合は `../docs/recovery.md`（シリアル接続が必要）。OpenWrt から純正イメージを書き戻す方法はない。

## 重要な注意
- **末端で実際に書き込む前に必ずバックアップと復旧手段を用意すること。**
- 本方式は 2026-12-18/19 に、board data 入りのビルドで実機検証済み。**配布中の installer.img そのもの（board data 抜き）は実機で未起動。**
- 詳細な経路解析は ../notes/web-recovery-and-ota.md。

---

## 方式B: U-Boot 救済モード用イメージ（レシピのみ・プリビルト非同梱）

純正 OTA と同じ `[64B ヘッダ]+[FIT]` 形式。FIT に **`script`（flash.scr）と `ubi`** を含む。
> **実機では WPS 押し＋電源 ON で救済モードに入れず、アップロードにも成功していない。復旧手段として当てにしないこと。**

以下は解析に基づく想定。192.168.10.10 にこのファイルを上げると、U-Boot が flash.scr を `source` し、
`machid`(mi01.6=8060000) を確認して **ubi を A 面 rootfs に書き込む**（純正コマンド flashinit/xtract_n_flash を使用）。

- **プリビルトの recovery イメージは同梱しない**（ベンダー由来 BDF を内包するため）。`recovery.its` + `flash.txt` を
  レシピとして同梱するので、自分のビルド成果物 ubi を incbin して各自で生成する。
- 純正 U-Boot が前提（stock 個体）。
- flash.txt が書き込みスクリプトの元。純正 flash.scr の作法に準拠し、rootfs 以外は触らない。
- **未検証**（WPS での実機テストが必要）。`$imgaddr` は httpd が FIT 先頭に設定する前提（純正 OTA と同一構成）。
