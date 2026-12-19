#!/usr/bin/env python3
"""Build the WN-7T94XR Wi-Fi board data (board-2.bin / BDF) from I-O DATA's
*official* firmware. The vendor board data is not redistributed in this repo;
this script extracts it from the firmware you download yourself.

What it does:
  1. Take the official firmware image (download it, or pass --firmware).
  2. Strip the 64-byte I-O DATA header to get the FIT, pull out the `ubi`
     section, parse the UBI, and extract the `wifi_fw` volume (a squashfs).
  3. unsquashfs it and pick the board data files for this model.
  4. Build the two board-2.bin files with board2.py and drop them into the
     OpenWrt tree at package/firmware/ipq-wifi/src/.

Requirements: python3, unsquashfs (squashfs-tools). board2.py sits next to this
file.

Only the two small per-model board-data blobs are produced; nothing from the
vendor firmware is committed to this repo. Per-unit calibration (caldata) is
NOT needed here — OpenWrt reads it from the device's ART partition at runtime.

Usage:
  build-bdf.py --out <openwrt>/package/firmware/ipq-wifi/src [--firmware FILE]
               [--url URL] [--keep-tmp]
"""
import argparse, os, struct, subprocess, sys, tempfile, shutil, urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
# The published firmware URL changes with each release. This is the version
# this port was validated against; override with --url for a newer one.
DEFAULT_URL = "http://iosupdate1.iodata.jp/lib/auto/wn/wn-7t94xr/wn-7t94xr_v2.5.1.img"

# model board-data selection (qmi board-id -> source file inside wifi_fw)
SPECS = [
    ("board-iodata_wn-7t94xr.ipq5332", "ATH12K",
     "bus=ahb,qmi-chip-id=0,qmi-board-id=18", "bdwlan.b12", "regdb.bin"),
    ("board-iodata_wn-7t94xr.qcn9274", "ATH12K",
     "bus=pci,qmi-chip-id=0,qmi-board-id=4102", "qcn9224/bdwlan.b1006", "qcn9224/regdb.bin"),
]


def extract_ubi_section(fw: bytes) -> bytes:
    """Strip the 64-byte I-O DATA header, then return the FIT's `ubi` data."""
    if fw[:7] == b"I-ODATA":
        fw = fw[64:]
    if fw[:4] != b"\xd0\x0d\xfe\xed":
        sys.exit("not a FIT (bad magic after header strip)")
    (magic, total, off_s, off_str, off_rsv, ver, lastver, bootcpu,
     size_str, size_s) = struct.unpack(">10I", fw[:40])
    strs = fw[off_str:off_str + size_str]

    def name(o):
        e = strs.find(b"\0", o)
        return strs[o:e].decode()

    p, path, found = off_s, [], None
    while p < off_s + size_s:
        tag = struct.unpack(">I", fw[p:p + 4])[0]; p += 4
        if tag == 1:
            e = fw.find(b"\0", p); nm = fw[p:e].decode() or "/"
            p = (e + 1 + 3) & ~3; path.append(nm)
        elif tag == 2:
            path.pop()
        elif tag == 3:
            ln, no = struct.unpack(">II", fw[p:p + 8]); p += 8
            val = fw[p:p + ln]; p = (p + ln + 3) & ~3
            if name(no) == "data" and path and path[-1].startswith("ubi"):
                found = val
        elif tag == 9:
            break
    if not found:
        sys.exit("no `ubi` section in the firmware FIT")
    return found


def extract_volume(ubi: bytes, want: str, peb=131072) -> bytes:
    """Reassemble a named volume out of a static UBI image."""
    vols = {}
    for pi in range(len(ubi) // peb):
        b = pi * peb
        if ubi[b:b + 4] != b"UBI#":
            continue
        vid_off, data_off = struct.unpack(">II", ubi[b + 16:b + 24])
        vh = b + vid_off
        if ubi[vh:vh + 4] != b"UBI!":
            continue
        vol_id, lnum = struct.unpack(">II", ubi[vh + 8:vh + 16])
        vols.setdefault(vol_id, {})[lnum] = ubi[b + data_off:b + peb]
    LV = 0x7fffefff
    if LV not in vols:
        sys.exit("no UBI layout volume found")
    vt = b"".join(vols[LV][k] for k in sorted(vols[LV]))
    names = {}
    for i in range(0, 128 * 172, 172):
        rec = vt[i:i + 172]
        if len(rec) < 172:
            break
        nl = struct.unpack(">H", rec[14:16])[0]
        if 0 < nl <= 128:
            names[i // 172] = rec[16:16 + nl].decode(errors="replace")
    for vid, lebs in vols.items():
        if vid != LV and names.get(vid) == want:
            return b"".join(lebs[k] for k in sorted(lebs))
    sys.exit(f"volume {want!r} not found (have: {sorted(names.values())})")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", required=True, help="package/firmware/ipq-wifi/src")
    ap.add_argument("--firmware", help="local official firmware image")
    ap.add_argument("--url", default=DEFAULT_URL)
    ap.add_argument("--keep-tmp", action="store_true")
    args = ap.parse_args()

    tmp = tempfile.mkdtemp(prefix="wn7t94xr-bdf-")
    try:
        if args.firmware:
            fw = open(args.firmware, "rb").read()
        else:
            print(f"downloading {args.url}")
            fw = urllib.request.urlopen(args.url, timeout=180).read()
        if fw[:7] != b"I-ODATA":
            print("warning: firmware does not start with the I-O DATA header",
                  file=sys.stderr)

        ubi = extract_ubi_section(fw)
        sqfs = os.path.join(tmp, "wifi_fw.sqfs")
        open(sqfs, "wb").write(extract_volume(ubi, "wifi_fw"))
        root = os.path.join(tmp, "wifi_fw_root")
        subprocess.run(["unsquashfs", "-d", root, "-no-progress", sqfs],
                       check=True, stdout=subprocess.DEVNULL)

        os.makedirs(args.out, exist_ok=True)
        for outname, magic, boardname, bdf, regdb in SPECS:
            spec = f"{boardname}={os.path.join(root, bdf)},{os.path.join(root, regdb)}"
            dst = os.path.join(args.out, outname)
            subprocess.run([sys.executable, os.path.join(HERE, "board2.py"),
                            "make", dst, magic, spec], check=True)
        print("\nboard data written to", args.out)
    finally:
        if args.keep_tmp:
            print("kept", tmp)
        else:
            shutil.rmtree(tmp, ignore_errors=True)


if __name__ == "__main__":
    main()
