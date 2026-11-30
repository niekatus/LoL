"""Lam sach du lieu: xu ly gia tri thieu, kieu sai, danh muc chua chuan."""
from __future__ import annotations

import pandas as pd


def lam_sach(df: pd.DataFrame) -> pd.DataFrame:
    """Lam sach bang du lieu, khong sua bang truyen vao.

    Tham so:
        df: bang du lieu tho sau khi nap.

    Tra ve:
        Bang moi da lam sach.

    Ngoai le:
        BangRongError: khi df khong co dong nao.
        ThieuCotError: khi df thieu mot cot bat buoc.
        CotToanThieuError: khi mot cot bat buoc toan gia tri thieu.
    """
    raise NotImplementedError


def thong_ke_lam_sach(truoc: pd.DataFrame, sau: pd.DataFrame) -> dict[str, int]:
    """Dem so o va so dong da xu ly giua hai bang truoc va sau khi lam sach.

    Tham so:
        truoc: bang truoc khi lam sach.
        sau: bang sau khi lam sach.

    Tra ve:
        Tu dien co dung bon khoa "gia_tri_thieu", "ban_ghi_trung",
        "kieu_sai", "danh_muc_chuan_hoa", moi khoa ung voi mot so nguyen.

    Ngoai le:
        ThieuCotError: khi hai bang khong co cung tap cot can doi chieu.
    """
    raise NotImplementedError
