"""Bieu do: ve va xuat bieu do ra tep png."""
from __future__ import annotations

from pathlib import Path

import pandas as pd


def ve_bieu_do(df: pd.DataFrame, thu_muc_ra: str | Path) -> list[Path]:
    """Ve cac bieu do va ghi vao thu muc ra, khong goi plt.show().

    Tham so:
        df: bang du lieu da lam sach.
        thu_muc_ra: thu muc ghi tep png.

    Tra ve:
        Danh sach duong dan cac tep png da ghi.

    Ngoai le:
        BangRongError: khi df khong co dong nao.
        ThieuCotError: khi df thieu mot cot bat buoc.
    """
    raise NotImplementedError
