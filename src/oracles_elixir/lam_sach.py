"""Lam sach du lieu: chuan hoa, ep kieu, loc du lieu day du, loai trung lap va bao cao."""
from __future__ import annotations

import logging

import pandas as pd

from .cau_hinh import ANH_XA_VI_TRI_MAC_DINH, VI_TRI_HOP_LE_MAC_DINH, CauHinhError, QuanLyCauHinh
from .lop_co_so import BangRongError, CotToanThieuError, ThieuCotError

nhat_ky = logging.getLogger(__name__)

COT_BAT_BUOC = ["gameid", "league", "patch", "position", "champion", "result"]
VI_TRI_HOP_LE = set(VI_TRI_HOP_LE_MAC_DINH)
VI_TRI_CHUAN = dict(ANH_XA_VI_TRI_MAC_DINH)


def _lam_sach_gia_tri_chuoi(gia_tri: object) -> object:
    """Cat khoang trang cho mot gia tri chuoi; tra ve pd.NA neu chi co khoang trang."""
    if not isinstance(gia_tri, str):
        return gia_tri
    sach = gia_tri.strip()
    return pd.NA if sach == "" else sach


class LamSachDuLieu:
    """Chuan hoa, ep kieu, loc ban ghi khong day du, loai trung lap va thong ke lam sach."""

    def __init__(self, cau_hinh: QuanLyCauHinh | None = None) -> None:
        """Khoi tao bo lam sach du lieu theo cau hinh du an.

        Tham so:
            cau_hinh: doi tuong cau hinh; mac dinh doc `cau_hinh.yaml` neu ton tai.
        """
        if cau_hinh is None:
            try:
                cau_hinh = QuanLyCauHinh.mac_dinh()
            except CauHinhError:
                cau_hinh = None
        self._cau_hinh = cau_hinh

    def __repr__(self) -> str:
        """Tra ve bieu dien tom tat cua bo lam sach du lieu."""
        return f"LamSachDuLieu(chi_giu_complete={self.chi_giu_complete})"

    @property
    def chi_giu_complete(self) -> bool:
        """Co loc giu dong `complete` khi bang co cot `datacompleteness` hay khong."""
        return self._cau_hinh.chi_giu_complete if self._cau_hinh is not None else True

    @property
    def gia_tri_complete(self) -> str:
        """Gia tri chuan danh dau ban ghi du lieu day du."""
        return self._cau_hinh.gia_tri_complete if self._cau_hinh is not None else "complete"

    @property
    def vi_tri_hop_le(self) -> set[str]:
        """Tap gia tri vi tri thi dau hop le."""
        return self._cau_hinh.vi_tri_hop_le if self._cau_hinh is not None else VI_TRI_HOP_LE

    @property
    def anh_xa_vi_tri(self) -> dict[str, str]:
        """Tu dien quy chuan ten vi tri thi dau."""
        return self._cau_hinh.anh_xa_vi_tri if self._cau_hinh is not None else VI_TRI_CHUAN

    @staticmethod
    def _chuan_hoa_ten_cot(df: pd.DataFrame) -> pd.DataFrame:
        """Chuan hoa ten cot: cat khoang trang hai dau va dua ve chu thuong."""
        ket_qua = df.copy()
        ket_qua.columns = [str(cot).strip().lower() for cot in ket_qua.columns]
        return ket_qua

    @staticmethod
    def _chuan_hoa_chuoi(df: pd.DataFrame) -> pd.DataFrame:
        """Cat khoang trang hai dau cho gia tri chuoi; chuoi rong thanh pd.NA."""
        ket_qua = df.copy()
        for cot in ket_qua.columns:
            if pd.api.types.is_string_dtype(ket_qua[cot]) or ket_qua[cot].dtype == object:
                ket_qua[cot] = ket_qua[cot].map(_lam_sach_gia_tri_chuoi)
        return ket_qua

    def _chuan_hoa_vi_tri(self, df: pd.DataFrame) -> pd.DataFrame:
        """Chuan hoa gia tri cot position ve tap chuan."""
        ket_qua = df.copy()
        anh_xa = self.anh_xa_vi_tri
        if "position" in ket_qua.columns:
            ket_qua["position"] = ket_qua["position"].map(
                lambda v: anh_xa.get(v.lower(), v.lower()) if isinstance(v, str) else v
            )
        if "datacompleteness" in ket_qua.columns:
            ket_qua["datacompleteness"] = ket_qua["datacompleteness"].map(
                lambda v: v.lower() if isinstance(v, str) else v
            )
        return ket_qua

    @staticmethod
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

    def _loc_ban_ghi_day_du(self, df: pd.DataFrame) -> pd.DataFrame:
        """Giu cac dong co datacompleteness hop le neu cau hinh bat che do loc."""
        if not self.chi_giu_complete or "datacompleteness" not in df.columns:
            return df
        ket_qua = df.loc[df["datacompleteness"].eq(self.gia_tri_complete)].copy()
        if ket_qua.empty:
            raise BangRongError(
                f"Khong con dong nao co datacompleteness == '{self.gia_tri_complete}'"
            )
        return ket_qua

    @staticmethod
    def _khoa_trung_lap(df: pd.DataFrame) -> list[str] | None:
        """Xac dinh tap cot dung de kiem tra ban ghi trung lap."""
        if "side" in df.columns:
            return ["gameid", "side", "position"]
        if "participantid" in df.columns:
            return ["gameid", "participantid"]
        return None

    @classmethod
    def _loai_bo_trung_lap(cls, df: pd.DataFrame) -> pd.DataFrame:
        """Loai bo ban ghi trung lap theo khoa nghiep vu."""
        khoa = cls._khoa_trung_lap(df)
        if khoa is not None:
            return df.drop_duplicates(subset=khoa, keep="first")
        return df.drop_duplicates(keep="first")

    @staticmethod
    def _kiem_tra_cot_bat_buoc(df: pd.DataFrame, cot_bat_buoc: list[str]) -> None:
        """Kiem tra du cac cot bat buoc va khong co cot nao toan gia tri thieu."""
        thieu = [c for c in cot_bat_buoc if c not in df.columns]
        if thieu:
            raise ThieuCotError(f"Thieu cot bat buoc: {thieu}")

        for cot in cot_bat_buoc:
            if df[cot].isna().all():
                raise CotToanThieuError(f"Cot bat buoc toan gia tri thieu: {cot}")

    @staticmethod
    def _kiem_tra_cung_tap_cot(truoc_chuan: pd.DataFrame, sau_chuan: pd.DataFrame) -> None:
        """Kiem tra hai bang co cung tap cot de doi chieu."""
        if set(truoc_chuan.columns) != set(sau_chuan.columns):
            thieu_o_sau = sorted(set(truoc_chuan.columns) - set(sau_chuan.columns))
            thieu_o_truoc = sorted(set(sau_chuan.columns) - set(truoc_chuan.columns))
            raise ThieuCotError(
                f"Hai bang khong cung tap cot: thieu o sau={thieu_o_sau}, "
                f"thieu o truoc={thieu_o_truoc}"
            )

    @staticmethod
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

    def lam_sach(self, df: pd.DataFrame) -> pd.DataFrame:
        """Lam sach bang du lieu, khong lam thay doi bang truyen vao.

        Tham so:
            df: bang du lieu tho sau khi nap.

        Tra ve:
            Bang moi da chuan hoa ten cot, chuoi, vi tri, ep kieu, loc day du va loai trung lap.

        Ngoai le:
            BangRongError: khi df khong co dong nao hoac rong sau loc.
            ThieuCotError: khi df thieu mot cot bat buoc.
            CotToanThieuError: khi mot cot bat buoc toan gia tri thieu.
        """
        if df.empty:
            raise BangRongError("Bang du lieu khong co dong nao")

        ket_qua = self._chuan_hoa_ten_cot(df)
        self._kiem_tra_cot_bat_buoc(ket_qua, COT_BAT_BUOC)
        ket_qua = self._chuan_hoa_chuoi(ket_qua)
        ket_qua = self._chuan_hoa_vi_tri(ket_qua)
        ket_qua = self._ep_kieu_du_lieu(ket_qua)
        ket_qua = self._loc_ban_ghi_day_du(ket_qua)
        ket_qua = self._loai_bo_trung_lap(ket_qua)
        self._kiem_tra_cot_bat_buoc(ket_qua, COT_BAT_BUOC)
        return ket_qua

    def thong_ke(self, truoc: pd.DataFrame, sau: pd.DataFrame) -> dict[str, int]:
        """Dem so o va so dong da xu ly giua hai bang truoc va sau khi lam sach.

        Tham so:
            truoc: bang truoc khi lam sach.
            sau: bang sau khi lam sach.

        Tra ve:
            Tu dien co dung bon khoa `gia_tri_thieu`, `ban_ghi_trung`,
            `kieu_sai`, `danh_muc_chuan_hoa`, moi khoa ung voi mot so nguyen.

        Ngoai le:
            ThieuCotError: khi hai bang khong co cung tap cot can doi chieu.
        """
        truoc_chuan = self._chuan_hoa_ten_cot(truoc)
        sau_chuan = self._chuan_hoa_ten_cot(sau)
        self._kiem_tra_cung_tap_cot(truoc_chuan, sau_chuan)

        chi_so_chung = sau_chuan.index.intersection(truoc_chuan.index)
        so_dong_bi_loai = max(0, len(truoc_chuan) - len(sau_chuan))

        khoa = self._khoa_trung_lap(truoc_chuan)
        if khoa is not None:
            so_trung_trong_truoc = int(truoc_chuan.duplicated(subset=khoa, keep="first").sum())
        else:
            so_trung_trong_truoc = int(truoc_chuan.duplicated(keep="first").sum())

        ban_ghi_trung = min(so_dong_bi_loai, so_trung_trong_truoc)
        so_dong_khong_du = max(0, so_dong_bi_loai - ban_ghi_trung)

        if len(chi_so_chung) > 0:
            t_doi_chieu = truoc_chuan.loc[chi_so_chung]
            s_doi_chieu = sau_chuan.loc[chi_so_chung]
            thieu_truoc = int(t_doi_chieu.isna().sum().sum())
            thieu_sau = int(s_doi_chieu.isna().sum().sum())
            gia_tri_thieu = abs(thieu_sau - thieu_truoc) + so_dong_khong_du
        else:
            thieu_truoc = int(truoc_chuan.isna().sum().sum())
            thieu_sau = int(sau_chuan.isna().sum().sum())
            gia_tri_thieu = abs(thieu_sau - thieu_truoc)

        loi_ep_kieu = self._dem_loi_ep_kieu(truoc_chuan, sau_chuan)
        kieu_sai = loi_ep_kieu["date"] + loi_ep_kieu["result"]

        so_o_chuan_hoa = 0
        if len(chi_so_chung) > 0:
            t_doi_chieu = truoc_chuan.loc[chi_so_chung]
            s_doi_chieu = sau_chuan.loc[chi_so_chung]
            for cot in t_doi_chieu.columns:
                if cot in ("date", "result"):
                    continue
                la_chuoi = (
                    pd.api.types.is_string_dtype(t_doi_chieu[cot])
                    or t_doi_chieu[cot].dtype == object
                )
                if la_chuoi:
                    s_truoc = t_doi_chieu[cot]
                    s_sau = s_doi_chieu[cot]
                    khac = (s_truoc != s_sau) & (~s_truoc.isna()) & (~s_sau.isna())
                    so_o_chuan_hoa += int(khac.sum())

        return {
            "gia_tri_thieu": int(gia_tri_thieu),
            "ban_ghi_trung": int(ban_ghi_trung),
            "kieu_sai": int(kieu_sai),
            "danh_muc_chuan_hoa": int(so_o_chuan_hoa),
        }

    def bao_cao(self, truoc: pd.DataFrame, sau: pd.DataFrame) -> dict[str, object]:
        """Tao bao cao chi tiet so dong truoc/sau va tung loai loi sau khi lam sach.

        Tham so:
            truoc: bang truoc khi lam sach.
            sau: bang sau khi lam sach.

        Tra ve:
            Tu dien bao cao gom so dong, thong ke lam sach va chi tiet tung loai loi.

        Ngoai le:
            ThieuCotError: khi hai bang khong cung tap cot.
        """
        truoc_chuan = self._chuan_hoa_ten_cot(truoc)
        sau_chuan = self._chuan_hoa_ten_cot(sau)
        self._kiem_tra_cung_tap_cot(truoc_chuan, sau_chuan)

        thong_ke = self.thong_ke(truoc_chuan, sau_chuan)
        loi_ep_kieu = self._dem_loi_ep_kieu(truoc_chuan, sau_chuan)
        so_dong_loai_bo = max(0, len(truoc_chuan) - len(sau_chuan))
        so_dong_khong_du = max(0, so_dong_loai_bo - thong_ke["ban_ghi_trung"])

        vi_tri_loi = 0
        if "position" in sau_chuan.columns:
            vi_tri = sau_chuan["position"].dropna().astype(str).str.lower()
            vi_tri_loi = int((~vi_tri.isin(self.vi_tri_hop_le)).sum())

        thieu_theo_cot = {
            cot: int(sau_chuan[cot].isna().sum())
            for cot in sau_chuan.columns
            if sau_chuan[cot].isna().any()
        }

        ket_qua: dict[str, object] = {
            "so_dong_truoc": int(len(truoc_chuan)),
            "so_dong_sau": int(len(sau_chuan)),
            "so_dong_loai_bo": int(so_dong_loai_bo),
            "so_dong_khong_du_du_lieu": int(so_dong_khong_du),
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
            "Bao cao lam sach (%r): %d -> %d dong (loai %d dong: trung=%d, khong_du=%d), "
            "kieu_sai=%d, chuan_hoa=%d",
            self,
            ket_qua["so_dong_truoc"],
            ket_qua["so_dong_sau"],
            ket_qua["so_dong_loai_bo"],
            thong_ke["ban_ghi_trung"],
            so_dong_khong_du,
            thong_ke["kieu_sai"],
            thong_ke["danh_muc_chuan_hoa"],
        )
        return ket_qua


def tach_dong_team(df: pd.DataFrame) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Tach bang da lam sach thanh (bang_nguoi_choi, bang_team) theo cot position.

    Tham so:
        df: bang du lieu da lam sach.

    Tra ve:
        Cap DataFrame `(bang_nguoi_choi, bang_team)`.

    Ngoai le:
        ThieuCotError: khi bang thieu cot `position`.
    """
    if "position" not in df.columns:
        raise ThieuCotError("Thieu cot bat buoc: ['position']")
    la_team = df["position"].astype("string").str.lower() == "team"
    return df.loc[~la_team].copy(), df.loc[la_team].copy()


def lam_sach(df: pd.DataFrame) -> pd.DataFrame:
    """Lam sach bang du lieu tho, khong sua bang truyen vao.

    Tham so:
        df: bang du lieu tho sau khi nap.

    Tra ve:
        Bang moi da chuan hoa ten cot, chuoi, vi tri, ep kieu va loai trung lap.

    Ngoai le:
        BangRongError: khi df khong co dong nao.
        ThieuCotError: khi df thieu mot cot bat buoc.
        CotToanThieuError: khi mot cot bat buoc toan gia tri thieu.
    """
    return LamSachDuLieu().lam_sach(df)


def thong_ke_lam_sach(truoc: pd.DataFrame, sau: pd.DataFrame) -> dict[str, int]:
    """Dem so o va so dong da xu ly giua hai bang truoc va sau khi lam sach.

    Tham so:
        truoc: bang truoc khi lam sach.
        sau: bang sau khi lam sach.

    Tra ve:
        Tu dien co dung bon khoa `gia_tri_thieu`, `ban_ghi_trung`,
        `kieu_sai`, `danh_muc_chuan_hoa`, moi khoa ung voi mot so nguyen.

    Ngoai le:
        ThieuCotError: khi hai bang khong co cung tap cot can doi chieu.
    """
    return LamSachDuLieu().thong_ke(truoc, sau)


def bao_cao_lam_sach(truoc: pd.DataFrame, sau: pd.DataFrame) -> dict[str, object]:
    """Tao bao cao chi tiet so dong truoc/sau va tung loai loi sau khi lam sach.

    Tham so:
        truoc: bang truoc khi lam sach.
        sau: bang sau khi lam sach.

    Tra ve:
        Tu dien chua so dong, thong ke lam sach va chi tiet tung loai loi.

    Ngoai le:
        ThieuCotError: khi hai bang khong co cung tap cot can doi chieu.
    """
    return LamSachDuLieu().bao_cao(truoc, sau)
