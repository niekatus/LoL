"""Tai champion.json cua Data Dragon cho cac patch xuat hien trong data/raw/*.csv.

Chay mot lan truoc pipeline:
    python tai_du_lieu.py
Chi doc data/raw/, chi ghi vao data/external/. Tep nao da co thi bo qua.
"""
from __future__ import annotations

import argparse
import json
import sys
import time
import urllib.request
from pathlib import Path

import pandas as pd

GOC = "https://ddragon.leagueoflegends.com"


def khoa_patch(chuoi: str) -> tuple[int, int] | None:
    """'4.03' va '4.3.2' deu thanh (4, 3); khong doc duoc thi tra None."""
    phan = str(chuoi).strip().split(".")
    if len(phan) < 2 or not (phan[0].isdigit() and phan[1].isdigit()):
        return None
    return int(phan[0]), int(phan[1])


def tai(url: str) -> bytes:
    """Tai mot URL, tra ve noi dung dang bytes."""
    with urllib.request.urlopen(url, timeout=30) as phan_hoi:
        return phan_hoi.read()


def main() -> int:
    """Doc patch tu CSV, doi chieu versions.json, tai champion.json con thieu."""
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--csv", default="./data/raw")
    ap.add_argument("--ra", default="./data/external/datadragon")
    ap.add_argument("--ngon-ngu", default="en_US")
    ap.add_argument("--nghi-giay", type=float, default=0.3)
    tham_so = ap.parse_args()

    patch_csv: set[tuple[int, int]] = set()
    for tep in sorted(Path(tham_so.csv).glob("*.csv")):
        cot = pd.read_csv(tep, usecols=["patch"], dtype=str)["patch"].dropna()
        patch_csv |= {k for k in map(khoa_patch, cot.unique()) if k}

    ra = Path(tham_so.ra)
    (ra / "champion").mkdir(parents=True, exist_ok=True)
    cac_ban = json.loads(tai(f"{GOC}/api/versions.json"))
    (ra / "versions.json").write_text(json.dumps(cac_ban), encoding="utf-8")

    thieu, da_tai = [], 0
    for p in sorted(patch_csv):
        khop = [b for b in cac_ban if khoa_patch(b) == p]
        if not khop:
            thieu.append(f"{p[0]}.{p[1]:02d}")
            continue
        ban = max(khop, key=lambda b: [int(x) if x.isdigit() else 0
                                       for x in b.split(".")])
        dich = ra / "champion" / f"{ban}.json"
        if dich.exists():
            continue
        dich.write_bytes(tai(f"{GOC}/cdn/{ban}/data/{tham_so.ngon_ngu}/champion.json"))
        da_tai += 1
        time.sleep(tham_so.nghi_giay)
    print(f"[xong] {len(patch_csv)} patch, tai moi {da_tai}, khong co tren Data Dragon: {thieu}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
