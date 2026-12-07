"""Lam sach du lieu: xu ly gia tri thieu, kieu sai, danh muc chua chuan."""
from __future__ import annotations

import pandas as pd

from .lop_co_so import BangRongError, CotToanThieuError, ThieuCotError

COT_BAT_BUOC = ["gameid", "league", "patch", "position", "champion", "result"]


def _chuan_hoa_ten_cot(df: pd.DataFrame) -> pd.DataFrame:
    """Chuan hoa ten cot: cat khoang trang hai dau va dua ve chu thuong."""
    ket_qua = df.copy()
    ket_qua.columns = [str(cot).strip().lower() for cot in ket_qua.columns]
    return ket_qua


def _chuan_hoa_chuoi(df: pd.DataFrame) -> pd.DataFrame:
    """Cat khoang trang hai dau cho gia tri chuoi; chuoi rong thanh pd.NA."""
    ket_qua = df.copy()
    for cot in ket_qua.columns:
        if pd.api.types.is_string_dtype(ket_qua[cot]) or ket_qua[cot].dtype == object:
            ket_qua[cot] = ket_qua[cot].map(_lam_sach_gia_tri_chuoi)
    return ket_qua


def _lam_sach_gia_tri_chuoi(gia_tri: object) -> object:
    """Cat khoang trang cho mot gia tri chuoi; tra ve pd.NA neu chi co khoang trang."""
    if not isinstance(gia_tri, str):
        return gia_tri
    sach = gia_tri.strip()
    return pd.NA if sach == "" else sach


def _kiem_tra_cot_bat_buoc(df: pd.DataFrame, cot_bat_buoc: list[str]) -> None:
    """Kiem tra du cac cot bat buoc va khong co cot nao toan gia tri thieu."""
    thieu = [c for c in cot_bat_buoc if c not in df.columns]
    if thieu:
        raise ThieuCotError(f"Thieu cot bat buoc: {thieu}")

    for cot in cot_bat_buoc:
        if df[cot].isna().all():
            raise CotToanThieuError(f"Cot bat buoc toan gia tri thieu: {cot}")


def lam_sach(df: pd.DataFrame) -> pd.DataFrame:
    """Lam sach bang du lieu (V1 - co ban), khong sua bang truyen vao.

    Tham so:
        df: bang du lieu tho sau khi nap.

    Tra ve:
        Bang moi da chuan hoa ten cot va chuoi.

    Ngoai le:
        BangRongError: khi df khong co dong nao.
        ThieuCotError: khi df thieu mot cot bat buoc.
        CotToanThieuError: khi mot cot bat buoc toan gia tri thieu.
    """
    if df.empty:
        raise BangRongError("Bang du lieu khong co dong nao")

    ket_qua = _chuan_hoa_ten_cot(df)
    _kiem_tra_cot_bat_buoc(ket_qua, COT_BAT_BUOC)
    ket_qua = _chuan_hoa_chuoi(ket_qua)
    _kiem_tra_cot_bat_buoc(ket_qua, COT_BAT_BUOC)
    return ket_qua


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
    truoc_chuan = _chuan_hoa_ten_cot(truoc)
    sau_chuan = _chuan_hoa_ten_cot(sau)

    if set(truoc_chuan.columns) != set(sau_chuan.columns):
        thieu_o_sau = sorted(set(truoc_chuan.columns) - set(sau_chuan.columns))
        thieu_o_truoc = sorted(set(sau_chuan.columns) - set(truoc_chuan.columns))
        raise ThieuCotError(
            f"Hai bang khong cung tap cot: thieu o sau={thieu_o_sau}, thieu o truoc={thieu_o_truoc}"
        )

    thieu_truoc = int(truoc_chuan.isna().sum().sum())
    thieu_sau = int(sau_chuan.isna().sum().sum())

    so_o_chuan_hoa = 0
    if len(truoc_chuan) == len(sau_chuan):
        for cot in truoc_chuan.columns:
            if pd.api.types.is_string_dtype(truoc_chuan[cot]) or truoc_chuan[cot].dtype == object:
                s_truoc = truoc_chuan[cot]
                s_sau = sau_chuan[cot]
                khac = (s_truoc != s_sau) & ~(s_truoc.isna() & s_sau.isna())
                so_o_chuan_hoa += int(khac.sum())

    return {
        "gia_tri_thieu": abs(thieu_sau - thieu_truoc),
        "ban_ghi_trung": max(0, len(truoc_chuan) - len(sau_chuan)),
        "kieu_sai": 0,
        "danh_muc_chuan_hoa": so_o_chuan_hoa,
    }
