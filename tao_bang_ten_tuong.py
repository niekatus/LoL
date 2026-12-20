"""Tao bang ten ghep champion -> Data Dragon name tu champion.json moi nhat."""
from __future__ import annotations

import argparse
import csv
import json
from pathlib import Path


def tao_bang(thu_muc: Path, dich: Path) -> int:
    cac_tep = sorted(
        thu_muc.glob("*.json"),
        key=lambda tep: tuple(int(p) if p.isdigit() else 0 for p in tep.stem.split(".")),
    )
    if not cac_tep:
        raise FileNotFoundError(f"Khong tim thay champion.json trong {thu_muc}")

    du_lieu = json.loads(cac_tep[-1].read_text(encoding="utf-8"))
    anh_xa: dict[str, str] = {}
    for tuong in du_lieu.get("data", {}).values():
        ten_dd = str(tuong.get("name", "")).strip()
        ma_dd = str(tuong.get("id", "")).strip()
        if ten_dd:
            for ten_nguon in (ten_dd, ma_dd):
                if ten_nguon:
                    anh_xa[ten_nguon] = ten_dd

    dich.parent.mkdir(parents=True, exist_ok=True)
    with dich.open("w", encoding="utf-8", newline="") as tep:
        ghi = csv.writer(tep)
        ghi.writerow(["champion", "data_dragon_name"])
        ghi.writerows(sorted(anh_xa.items(), key=lambda dong: dong[0].casefold()))
    return len(anh_xa)


def main() -> None:
    go = argparse.ArgumentParser(description=__doc__)
    go.add_argument("--champion-dir", type=Path, default=Path("data/external/datadragon/champion"))
    go.add_argument("--output", type=Path, default=Path("data/interim/champion_name_mapping.csv"))
    args = go.parse_args()
    print(f"Da tao {tao_bang(args.champion_dir, args.output)} ten ghep tai {args.output}")


if __name__ == "__main__":
    main()
