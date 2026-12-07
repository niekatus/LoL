"""Lam sach du lieu (V3 - bao cao & tich hop): chuan hoa, ep kieu, trung lap va bao cao."""
from __future__ import annotations

import logging

import pandas as pd

from .lop_co_so import BangRongError, CotToanThieuError, ThieuCotError

nhat_ky = logging.getLogger(__name__)

COT_BAT_BUOC = ["gameid", "league", "patch", "position", "champion", "result"]
VI_TRI_HOP_LE = {"top", "jng", "mid", "bot", "sup", "team"}

VI_TRI_CHUAN = {
    "top": "top",
    "jng": "jng",
    "jungle": "jng",
    "jg": "jng",
    "mid": "mid",
    "middle": "mid",
    "bot": "bot",
    "adc": "bot",
    "sup": "sup",
    "support": "sup",
    "team": "team",
}


def _chuan_hoa_ten_cot(df: pd.DataFrame) -> pd.DataFrame:
    """Chuan hoa ten cot: cat khoang trang hai dau va dua ve chu thuong."""
    ket_qua = df.copy()
    ket_qua.columns = [str(cot).strip().lower() for cot in ket_qua.columns]
    return ket_qua


def _lam_sach_gia_tri_chuoi(gia_tri: object) -> object:
    """Cat khoang trang cho mot gia tri chuoi; tra ve pd.NA neu chi co khoang trang."""
    if not isinstance(gia_tri, str):
        return gia_tri
    sach = gia_tri.strip()
    return pd.NA if sach == "" else sach


def _chuan_hoa_chuoi(df: pd.DataFrame) -> pd.DataFrame:
    """Cat khoang trang hai dau cho gia tri chuoi; chuoi rong thanh pd.NA."""
    ket_qua = df.copy()
    for cot in ket_qua.columns:
        if pd.api.types.is_string_dtype(ket_qua[cot]) or ket_qua[cot].dtype == object:
            ket_qua[cot] = ket_qua[cot].map(_lam_sach_gia_tri_chuoi)
    return ket_qua


def _chuan_hoa_vi_tri(df: pd.DataFrame) -> pd.DataFrame:
    """Chuan hoa gia tri cot position ve tap chuan (top, jng, mid, bot, sup, team)."""
    ket_qua = df.copy()
    if "position" in ket_qua.columns:
        ket_qua["position"] = ket_qua["position"].map(
            lambda v: VI_TRI_CHUAN.get(v.lower(), v.lower()) if isinstance(v, str) else v
        )
    return ket_qua


def _ep_kieu_du_lieu(df: pd.DataFrame) -> pd.DataFrame:
    """Chuyen date sang datetime va result sang Int64 hop le (chi giu 0 hoac 1)."""
    ket_qua = df.copy()
    if "date" in ket_qua.columns and not pd.api.types.is_datetime64_any_dtype(ket_qua["date"]):
        ket_qua["date"] = pd.to_datetime(ket_qua["date"], errors="coerce")

    if "result" in ket_qua.columns:
        so_result = pd.to_numeric(ket_qua["result"], errors="coerce")
        hop_le = so_result.where(so_result.isin([0, 1]))
        ket_qua["result"] = hop_le.astype("Int64")

    return ket_qua


def _loai_bo_trung_lap(df: pd.DataFrame) -> pd.DataFrame:
    """Loai bo ban ghi trung lap theo khoa nghiep vu (uu tien gameid, side, position)."""
    if "side" in df.columns:
        khoa = ["gameid", "side", "position"]
        return df.drop_duplicates(subset=khoa, keep="first")
    if "participantid" in df.columns:
        khoa = ["gameid", "participantid"]
        return df.drop_duplicates(subset=khoa, keep="first")
    return df.drop_duplicates(keep="first")


def _kiem_tra_cot_bat_buoc(df: pd.DataFrame, cot_bat_buoc: list[str]) -> None:
    """Kiem tra du cac cot bat buoc va khong co cot nao toan gia tri thieu."""
    thieu = [c for c in cot_bat_buoc if c not in df.columns]
    if thieu:
        raise ThieuCotError(f"Thieu cot bat buoc: {thieu}")

    for cot in cot_bat_buoc:
        if df[cot].isna().all():
            raise CotToanThieuError(f"Cot bat buoc toan gia tri thieu: {cot}")


def _kiem_tra_cung_tap_cot(truoc_chuan: pd.DataFrame, sau_chuan: pd.DataFrame) -> None:
    """Kiem tra hai bang co cung tap cot de doi chieu."""
    if set(truoc_chuan.columns) != set(sau_chuan.columns):
        thieu_o_sau = sorted(set(truoc_chuan.columns) - set(sau_chuan.columns))
        thieu_o_truoc = sorted(set(sau_chuan.columns) - set(truoc_chuan.columns))
        raise ThieuCotError(
            f"Hai bang khong cung tap cot: thieu o sau={thieu_o_sau}, thieu o truoc={thieu_o_truoc}"
        )


def _dem_loi_ep_kieu(
    truoc_chuan: pd.DataFrame, sau_chuan: pd.DataFrame
) -> dict[str, int]:
    """Dem so o bi loi ep kieu theo tung cot (date, result) tren cac dong giu lai."""
    loi_theo_cot = {"date": 0, "result": 0}
    chi_so_chung = sau_chuan.index.intersection(truoc_chuan.index)
    if len(chi_so_chung) == 0:
        return loi_theo_cot

    t_doi_chieu = truoc_chuan.loc[chi_so_chung]
    s_doi_chieu = sau_chuan.loc[chi_so_chung]
    for cot in ("date", "result"):
        if cot in t_doi_chieu.columns:
            loi = (~t_doi_chieu[cot].isna()) & s_doi_chieu[cot].isna()
            loi_theo_cot[cot] = int(loi.sum())
    return loi_theo_cot


def tach_dong_team(df: pd.DataFrame) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Tach bang da lam sach thanh (bang_nguoi_choi, bang_team) theo cot position."""
    if "position" not in df.columns:
        raise ThieuCotError("Thieu cot bat buoc: ['position']")
    la_team = df["position"].astype("string").str.lower() == "team"
    return df.loc[~la_team].copy(), df.loc[la_team].copy()


def lam_sach(df: pd.DataFrame) -> pd.DataFrame:
    """Lam sach bang du lieu (V3), khong sua bang truyen vao.

    Tham so:
        df: bang du lieu tho sau khi nap.

    Tra ve:
        Bang moi da chuan hoa ten cot, chuoi, vi tri, ep kieu va loai trung lap.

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
    ket_qua = _chuan_hoa_vi_tri(ket_qua)
    ket_qua = _ep_kieu_du_lieu(ket_qua)
    ket_qua = _loai_bo_trung_lap(ket_qua)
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
    _kiem_tra_cung_tap_cot(truoc_chuan, sau_chuan)

    thieu_truoc = int(truoc_chuan.isna().sum().sum())
    thieu_sau = int(sau_chuan.isna().sum().sum())

    loi_ep_kieu = _dem_loi_ep_kieu(truoc_chuan, sau_chuan)
    kieu_sai = loi_ep_kieu["date"] + loi_ep_kieu["result"]

    so_o_chuan_hoa = 0
    chi_so_chung = sau_chuan.index.intersection(truoc_chuan.index)
    if len(chi_so_chung) > 0:
        t_doi_chieu = truoc_chuan.loc[chi_so_chung]
        s_doi_chieu = sau_chuan.loc[chi_so_chung]
        for cot in t_doi_chieu.columns:
            if cot in ("date", "result"):
                continue
            if pd.api.types.is_string_dtype(t_doi_chieu[cot]) or t_doi_chieu[cot].dtype == object:
                s_truoc = t_doi_chieu[cot]
                s_sau = s_doi_chieu[cot]
                khac = (s_truoc != s_sau) & (~s_truoc.isna()) & (~s_sau.isna())
                so_o_chuan_hoa += int(khac.sum())

    return {
        "gia_tri_thieu": abs(thieu_sau - thieu_truoc),
        "ban_ghi_trung": max(0, len(truoc_chuan) - len(sau_chuan)),
        "kieu_sai": kieu_sai,
        "danh_muc_chuan_hoa": so_o_chuan_hoa,
    }


def bao_cao_lam_sach(truoc: pd.DataFrame, sau: pd.DataFrame) -> dict[str, object]:
    """Tao bao cao chi tiet so dong truoc/sau va tung loai loi sau khi lam sach."""
    truoc_chuan = _chuan_hoa_ten_cot(truoc)
    sau_chuan = _chuan_hoa_ten_cot(sau)
    _kiem_tra_cung_tap_cot(truoc_chuan, sau_chuan)

    thong_ke = thong_ke_lam_sach(truoc_chuan, sau_chuan)
    loi_ep_kieu = _dem_loi_ep_kieu(truoc_chuan, sau_chuan)

    vi_tri_loi = 0
    if "position" in sau_chuan.columns:
        vi_tri = sau_chuan["position"].dropna().astype(str).str.lower()
        vi_tri_loi = int((~vi_tri.isin(VI_TRI_HOP_LE)).sum())

    thieu_theo_cot = {
        cot: int(sau_chuan[cot].isna().sum())
        for cot in sau_chuan.columns
        if sau_chuan[cot].isna().any()
    }

    bao_cao: dict[str, object] = {
        "so_dong_truoc": int(len(truoc_chuan)),
        "so_dong_sau": int(len(sau_chuan)),
        "so_dong_loai_bo": max(0, len(truoc_chuan) - len(sau_chuan)),
        "so_cot": int(len(sau_chuan.columns)),
        "thong_ke": thong_ke,
        "thieu_theo_cot": thieu_theo_cot,
        "chi_tiet_loi": {
            "date_khong_hop_le": loi_ep_kieu["date"],
            "result_khong_hop_le": loi_ep_kieu["result"],
            "vi_tri_khong_hop_le": vi_tri_loi,
            "ban_ghi_trung": thong_ke["ban_ghi_trung"],
        },
    }

    nhat_ky.info(
        "Bao cao lam sach: %d -> %d dong (loai bo %d trung), kieu_sai=%d, chuan_hoa=%d",
        bao_cao["so_dong_truoc"],
        bao_cao["so_dong_sau"],
        bao_cao["so_dong_loai_bo"],
        thong_ke["kieu_sai"],
        thong_ke["danh_muc_chuan_hoa"],
    )
    return bao_cao
