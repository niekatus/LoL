"""Phan tich: tong hop so lieu va tra loi cau hoi phan tich."""
from __future__ import annotations

import logging
from pathlib import Path

import numpy as np
import pandas as pd

from .cau_hinh import QuanLyCauHinh
from .lop_co_so import BangRongError, CotToanThieuError, ThieuCotError
from .nap import NapJson, chuan_hoa_patch

nhat_ky = logging.getLogger(__name__)


def _mac_dinh_cau_hinh() -> QuanLyCauHinh:
    """Tim va doc tep cau_hinh.yaml o thu muc hien hanh hoac thu muc goc du an."""
    return QuanLyCauHinh.mac_dinh()


class PhanTichDuLieu:
    """Tong hop ty le chon, cam, thang va do lech co cau lop tuong theo cau hinh."""

    def __init__(
        self,
        df: pd.DataFrame,
        cau_hinh: QuanLyCauHinh | None = None,
        bang_tuong: pd.DataFrame | None = None,
    ) -> None:
        """Khoi tao doi tuong phan tich tu bang du lieu va cau hinh.

        Tham so:
            df: bang du lieu da lam sach.
            cau_hinh: doi tuong cau hinh; mac dinh doc tu `cau_hinh.yaml`.
            bang_tuong: bang tra cuu lop tuong tuy chon dung cho kiem thu.

        Ngoai le:
            BangRongError: khi df khong co dong nao.
        """
        if df.empty:
            raise BangRongError("Bang du lieu rong, khong the phan tich")
        self._cau_hinh = cau_hinh if cau_hinh is not None else _mac_dinh_cau_hinh()
        self._df = df.copy()
        self._bang_tuong = bang_tuong.copy() if bang_tuong is not None else None

    def __len__(self) -> int:
        """Tra ve so van dau duy nhat trong bang du lieu."""
        cot_tran = self._cau_hinh.cot("match_id")
        if cot_tran in self._df.columns:
            return int(self._df[cot_tran].dropna().nunique())
        return len(self._df)

    def __repr__(self) -> str:
        """Tra ve chuoi mo ta tom tat doi tuong phan tich."""
        return f"PhanTichDuLieu(so_dong={len(self._df)}, so_van={len(self)})"

    @property
    def du_lieu(self) -> pd.DataFrame:
        """Tra ve ban sao bang du lieu dau vao."""
        return self._df.copy()

    @property
    def nguong_van_vi_tri(self) -> int:
        """Nguong so van toi thieu cho moi cap lop tuong va vi tri."""
        return self._cau_hinh.nguong_van_vi_tri

    @property
    def nguong_van_lech(self) -> int:
        """Nguong so van toi thieu cho moi giai dau khi do do lech phan bo."""
        return self._cau_hinh.nguong_van_lech

    @staticmethod
    def tinh_khoang_cach_phan_bo(p: np.ndarray, q: np.ndarray) -> float:
        """Tinh khoang cach bien thien toan phan giua hai phan bo xac suat.

        Tham so:
            p: vector ty trong cua mot giai dau.
            q: vector ty trong chung toan mua giai.

        Tra ve:
            Gia tri do lech trong doan [0, 1].
        """
        return float(0.5 * np.sum(np.abs(p - q)))

    def _kiem_tra_cot(
        self,
        cot_can: list[str],
        cot_khong_toan_thieu: list[str] | None = None,
    ) -> None:
        """Kiem tra cac cot bat buoc ton tai va khong bi thieu toan bo gia tri."""
        thieu = [c for c in cot_can if c not in self._df.columns]
        if thieu:
            raise ThieuCotError(f"Thieu cot bat buoc: {thieu}")
        kiem_tra_rong = cot_can if cot_khong_toan_thieu is None else cot_khong_toan_thieu
        for cot in kiem_tra_rong:
            if cot in self._df.columns and self._df[cot].isna().all():
                raise CotToanThieuError(f"Cot '{cot}' chi toan gia tri thieu")

    def _lay_cot_cam(self) -> list[str]:
        """Lay danh sach cot cam tu bang du lieu va kiem tra tinh hop le."""
        cac_cot_cam = self._cau_hinh.cot_cam(self._df.columns)
        if not cac_cot_cam:
            tien_to = self._cau_hinh.cot("ban_column")
            raise ThieuCotError(f"Thieu cot cam bat dau bang '{tien_to}'")
        if self._df[cac_cot_cam].isna().all().all():
            raise CotToanThieuError("Cac cot cam chi toan gia tri thieu")
        return cac_cot_cam

    def _bang_anh_xa_tuong(self) -> tuple[pd.DataFrame, pd.DataFrame]:
        """Xay dung bang tra cuu lop tuong theo (champion, patch) va du phong theo champion."""
        cot_tuong = self._cau_hinh.cot("champion_name")
        cot_patch = self._cau_hinh.cot("patch")
        cot_lop_1 = self._cau_hinh.cot("champion_class_1")
        cot_lop_2 = self._cau_hinh.cot("champion_class_2")

        nguon_tra: list[pd.DataFrame] = []
        if self._bang_tuong is not None and not self._bang_tuong.empty:
            bang_ngoai = self._bang_tuong.copy()
            ten_cot = "name" if "name" in bang_ngoai.columns else cot_tuong
            nguon_tra.append(bang_ngoai.rename(columns={ten_cot: cot_tuong}))
            if "id" in bang_ngoai.columns and ten_cot != "id":
                ban_id = bang_ngoai.drop(columns=[ten_cot], errors="ignore").rename(
                    columns={"id": cot_tuong}
                )
                nguon_tra.append(ban_id)
        else:
            thu_muc_dd = self._cau_hinh.duong_dan_du_an.du_lieu_ngoai / "champion"
            if thu_muc_dd.is_dir() and any(thu_muc_dd.glob("*.json")):
                bang_dd = NapJson(thu_muc_dd).doc()
                nguon_tra.append(bang_dd.rename(columns={"name": cot_tuong}))
                if "id" in bang_dd.columns:
                    nguon_tra.append(
                        bang_dd.drop(columns=["name"], errors="ignore").rename(
                            columns={"id": cot_tuong}
                        )
                    )

        if cot_tuong in self._df.columns and cot_lop_1 in self._df.columns:
            cac_cot_df = [cot_tuong, cot_lop_1]
            if cot_patch in self._df.columns:
                cac_cot_df.append(cot_patch)
            if cot_lop_2 in self._df.columns:
                cac_cot_df.append(cot_lop_2)
            tu_df = self._df[cac_cot_df].dropna(subset=[cot_tuong, cot_lop_1]).copy()
            if cot_patch not in tu_df.columns:
                tu_df[cot_patch] = None
            if cot_lop_2 not in tu_df.columns:
                tu_df[cot_lop_2] = None
            nguon_tra.append(tu_df)

        if not nguon_tra:
            return (
                pd.DataFrame(columns=[cot_tuong, "_patch_chuan", cot_lop_1, cot_lop_2]),
                pd.DataFrame(columns=[cot_tuong, cot_lop_1, cot_lop_2]),
            )

        chuan_hoa: list[pd.DataFrame] = []
        for bang in nguon_tra:
            tam = bang.copy()
            tam[cot_tuong] = tam[cot_tuong].astype("string").str.strip()
            if cot_patch in tam.columns:
                tam["_patch_chuan"] = tam[cot_patch].map(chuan_hoa_patch)
            else:
                tam["_patch_chuan"] = None
            if cot_lop_2 not in tam.columns:
                tam[cot_lop_2] = None
            chuan_hoa.append(tam[[cot_tuong, "_patch_chuan", cot_lop_1, cot_lop_2]])

        gop = pd.concat(chuan_hoa, ignore_index=True)
        gop = gop.dropna(subset=[cot_tuong, cot_lop_1])
        theo_patch = gop.dropna(subset=["_patch_chuan"]).drop_duplicates(
            subset=[cot_tuong, "_patch_chuan"], keep="first"
        )
        theo_tuong = gop[[cot_tuong, cot_lop_1, cot_lop_2]].drop_duplicates(
            subset=[cot_tuong], keep="first"
        )
        return theo_patch, theo_tuong

    def _dong_chon(self) -> pd.DataFrame:
        """Loc cac dong chon tuong cua tuyen thu va bo sung lop tuong neu thieu."""
        cot_vi_tri = self._cau_hinh.cot("position")
        cot_tuong = self._cau_hinh.cot("champion_name")
        cot_patch = self._cau_hinh.cot("patch")
        cot_lop_1 = self._cau_hinh.cot("champion_class_1")
        cot_lop_2 = self._cau_hinh.cot("champion_class_2")

        vi_tri = self._df[cot_vi_tri].astype("string").str.strip()
        la_nguoi_choi = vi_tri.notna() & vi_tri.ne("team")
        chon = self._df.loc[la_nguoi_choi].copy()
        chon[cot_tuong] = chon[cot_tuong].astype("string").str.strip()
        chon = chon.loc[chon[cot_tuong].notna() & chon[cot_tuong].ne("")].copy()

        if chon.empty:
            raise BangRongError("Khong co dong chon tuong hop le nao")

        if cot_lop_2 not in chon.columns:
            chon[cot_lop_2] = None

        if chon[cot_lop_1].isna().any():
            theo_patch, theo_tuong = self._bang_anh_xa_tuong()
            if cot_patch in chon.columns and not theo_patch.empty:
                chon["_patch_chuan"] = chon[cot_patch].map(chuan_hoa_patch)
                bo_sung = chon.merge(
                    theo_patch,
                    on=[cot_tuong, "_patch_chuan"],
                    how="left",
                    suffixes=("", "_tra"),
                )
                bo_sung.index = chon.index
                chon[cot_lop_1] = chon[cot_lop_1].fillna(bo_sung[f"{cot_lop_1}_tra"])
                chon[cot_lop_2] = chon[cot_lop_2].fillna(bo_sung[f"{cot_lop_2}_tra"])
                chon = chon.drop(columns=["_patch_chuan"])
            if chon[cot_lop_1].isna().any() and not theo_tuong.empty:
                bo_sung_ten = chon.merge(
                    theo_tuong,
                    on=cot_tuong,
                    how="left",
                    suffixes=("", "_tra"),
                )
                bo_sung_ten.index = chon.index
                chon[cot_lop_1] = chon[cot_lop_1].fillna(bo_sung_ten[f"{cot_lop_1}_tra"])
                chon[cot_lop_2] = chon[cot_lop_2].fillna(bo_sung_ten[f"{cot_lop_2}_tra"])

        return chon

    def _dong_cam(self) -> pd.DataFrame:
        """Tach cac luot cam tu ban1..ban5 theo doi va gan lop tuong tuong ung."""
        cot_tran = self._cau_hinh.cot("match_id")
        cot_vi_tri = self._cau_hinh.cot("position")
        cot_patch = self._cau_hinh.cot("patch")
        cot_tuong = self._cau_hinh.cot("champion_name")
        cot_lop_1 = self._cau_hinh.cot("champion_class_1")
        cot_lop_2 = self._cau_hinh.cot("champion_class_2")
        cac_cot_cam = self._lay_cot_cam()

        vi_tri = self._df[cot_vi_tri].astype("string").str.strip()
        co_dong_doi = vi_tri.eq("team").any()
        if co_dong_doi:
            nguon_cam = self._df.loc[vi_tri.eq("team")].copy()
        else:
            khoa_trung = [cot_tran]
            if "side" in self._df.columns:
                khoa_trung.append("side")
            elif self._cau_hinh.cot("win_result") in self._df.columns:
                khoa_trung.append(self._cau_hinh.cot("win_result"))
            nguon_cam = self._df.drop_duplicates(subset=[*khoa_trung, *cac_cot_cam]).copy()

        cot_dinh_danh = [cot_tran]
        if cot_patch in nguon_cam.columns:
            cot_dinh_danh.append(cot_patch)

        cam_dai = nguon_cam[[*cot_dinh_danh, *cac_cot_cam]].melt(
            id_vars=cot_dinh_danh,
            value_vars=cac_cot_cam,
            var_name="vi_tri_cam",
            value_name=cot_tuong,
        )
        cam_dai[cot_tuong] = cam_dai[cot_tuong].astype("string").str.strip()
        cam_dai = cam_dai.loc[cam_dai[cot_tuong].notna() & cam_dai[cot_tuong].ne("")].copy()

        if cam_dai.empty:
            return pd.DataFrame(columns=[cot_tran, cot_tuong, cot_lop_1, cot_lop_2])

        theo_patch, theo_tuong = self._bang_anh_xa_tuong()
        if cot_patch in cam_dai.columns and not theo_patch.empty:
            cam_dai["_patch_chuan"] = cam_dai[cot_patch].map(chuan_hoa_patch)
            ket_qua = cam_dai.merge(theo_patch, on=[cot_tuong, "_patch_chuan"], how="left")
            if ket_qua[cot_lop_1].isna().any() and not theo_tuong.empty:
                du_phong = ket_qua[[cot_tuong]].merge(theo_tuong, on=cot_tuong, how="left")
                du_phong.index = ket_qua.index
                ket_qua[cot_lop_1] = ket_qua[cot_lop_1].fillna(du_phong[cot_lop_1])
                ket_qua[cot_lop_2] = ket_qua[cot_lop_2].fillna(du_phong[cot_lop_2])
            ket_qua = ket_qua.drop(columns=["_patch_chuan"])
        elif not theo_tuong.empty:
            ket_qua = cam_dai.merge(theo_tuong, on=cot_tuong, how="left")
        else:
            ket_qua = cam_dai
            ket_qua[cot_lop_1] = None
            ket_qua[cot_lop_2] = None

        return ket_qua

    def _mo_rong_lop_tuong(self, bang: pd.DataFrame) -> pd.DataFrame:
        """Tach moi ban ghi thanh mot dong cho moi lop tuong ma tuong do so huu."""
        cot_lop_1 = self._cau_hinh.cot("champion_class_1")
        cot_lop_2 = self._cau_hinh.cot("champion_class_2")

        lop_1 = bang.drop(columns=[cot_lop_2], errors="ignore").rename(
            columns={cot_lop_1: "champion_class"}
        )
        if self._cau_hinh.dung_ca_hai_lop and cot_lop_2 in bang.columns:
            lop_2 = bang.drop(columns=[cot_lop_1], errors="ignore").rename(
                columns={cot_lop_2: "champion_class"}
            )
            ket_qua = pd.concat([lop_1, lop_2], ignore_index=True)
        else:
            ket_qua = lop_1

        ket_qua["champion_class"] = ket_qua["champion_class"].astype("string").str.strip()
        return ket_qua.loc[
            ket_qua["champion_class"].notna() & ket_qua["champion_class"].ne("")
        ].copy()

    def ty_le_chon_cam_theo_lop(self) -> pd.DataFrame:
        """Tinh so luot va ty le chon, cam theo tung lop tuong.

        Tra ve:
            Bang gom cac cot `champion_class`, `so_luot_chon`, `ty_le_chon`,
            `so_luot_cam`, `ty_le_cam`.

        Ngoai le:
            BangRongError: khi khong co dong chon tuong hop le.
            ThieuCotError: khi thieu cot tuong, vi tri, ma tran, lop tuong hoac cot cam.
            CotToanThieuError: khi mot cot bat buoc toan gia tri thieu.
        """
        cot_tran = self._cau_hinh.cot("match_id")
        cot_vi_tri = self._cau_hinh.cot("position")
        cot_tuong = self._cau_hinh.cot("champion_name")
        cot_lop_1 = self._cau_hinh.cot("champion_class_1")

        self._kiem_tra_cot([cot_tran, cot_vi_tri, cot_tuong, cot_lop_1])
        self._lay_cot_cam()

        dong_chon = self._dong_chon()
        tong_luot_chon = len(dong_chon)
        chon_theo_lop = self._mo_rong_lop_tuong(dong_chon).groupby("champion_class").size()

        dong_cam = self._dong_cam()
        tong_luot_cam = len(dong_cam)
        if dong_cam.empty:
            cam_theo_lop = pd.Series(dtype="int64")
        else:
            cam_theo_lop = self._mo_rong_lop_tuong(dong_cam).groupby("champion_class").size()

        cac_lop = sorted(set(chon_theo_lop.index) | set(cam_theo_lop.index))
        bang = pd.DataFrame({"champion_class": cac_lop})
        bang["so_luot_chon"] = bang["champion_class"].map(chon_theo_lop).fillna(0).astype(int)
        bang["ty_le_chon"] = bang["so_luot_chon"] / tong_luot_chon * 100.0
        bang["so_luot_cam"] = bang["champion_class"].map(cam_theo_lop).fillna(0).astype(int)
        if tong_luot_cam > 0:
            bang["ty_le_cam"] = bang["so_luot_cam"] / tong_luot_cam * 100.0
        else:
            bang["ty_le_cam"] = 0.0

        return bang.sort_values(
            by=["ty_le_chon", "champion_class"],
            ascending=[False, True],
        ).reset_index(drop=True)

    def ty_le_thang_theo_lop_vi_tri(self) -> pd.DataFrame:
        """Tinh ty le thang theo tung cap lop tuong va vi tri thi dau.

        Tra ve:
            Bang gom `champion_class`, `position`, `so_van`, `so_tran_thang`,
            `ty_le_thang` va `dat_nguong`.

        Ngoai le:
            BangRongError: khi khong co dong chon hop le co ket qua thang thua.
            ThieuCotError: khi thieu cot tuong, vi tri, ket qua hoac lop tuong.
            CotToanThieuError: khi mot cot bat buoc toan gia tri thieu.
        """
        cot_vi_tri = self._cau_hinh.cot("position")
        cot_tuong = self._cau_hinh.cot("champion_name")
        cot_ket_qua = self._cau_hinh.cot("win_result")
        cot_lop_1 = self._cau_hinh.cot("champion_class_1")

        self._kiem_tra_cot([cot_tuong, cot_vi_tri, cot_ket_qua, cot_lop_1])

        dong_chon = self._dong_chon()
        dong_chon[cot_ket_qua] = pd.to_numeric(dong_chon[cot_ket_qua], errors="coerce")
        dong_chon = dong_chon.loc[dong_chon[cot_ket_qua].isin([0, 1])].copy()
        if dong_chon.empty:
            raise BangRongError("Khong co ban ghi ket qua thang thua hop le")

        mo_rong = self._mo_rong_lop_tuong(dong_chon)
        mo_rong["position"] = mo_rong[cot_vi_tri].astype("string").str.strip()
        if mo_rong.empty:
            raise BangRongError("Khong co du lieu lop tuong va vi tri hop le")

        bang = (
            mo_rong.groupby(["champion_class", "position"], as_index=False)
            .agg(
                so_van=(cot_ket_qua, "size"),
                so_tran_thang=(cot_ket_qua, "sum"),
            )
        )
        bang["so_van"] = bang["so_van"].astype(int)
        bang["so_tran_thang"] = bang["so_tran_thang"].astype(int)
        bang["ty_le_thang"] = bang["so_tran_thang"] / bang["so_van"] * 100.0
        bang["dat_nguong"] = bang["so_van"] >= self.nguong_van_vi_tri

        return bang.sort_values(
            by=["position", "ty_le_thang", "champion_class"],
            ascending=[True, False, True],
        ).reset_index(drop=True)

    def do_lech_co_cau_giai(self) -> pd.DataFrame:
        """Tinh do lech co cau lop tuong duoc chon cua tung giai so voi toan mua.

        Tra ve:
            Bang gom ten giai dau, `so_van`, `so_luot_chon`, `do_lech_phan_bo`,
            va `dat_nguong`.

        Ngoai le:
            BangRongError: khi khong co dong chon hop le.
            ThieuCotError: khi thieu cot ma tran, giai dau, tuong, vi tri hoac lop tuong.
            CotToanThieuError: khi mot cot bat buoc toan gia tri thieu.
        """
        cot_tran = self._cau_hinh.cot("match_id")
        cot_giai = self._cau_hinh.cot("league")
        cot_vi_tri = self._cau_hinh.cot("position")
        cot_tuong = self._cau_hinh.cot("champion_name")
        cot_lop_1 = self._cau_hinh.cot("champion_class_1")

        self._kiem_tra_cot([cot_tran, cot_giai, cot_vi_tri, cot_tuong, cot_lop_1])

        dong_chon = self._dong_chon()
        dong_chon[cot_giai] = dong_chon[cot_giai].astype("string").str.strip()
        dong_chon = dong_chon.loc[
            dong_chon[cot_giai].notna() & dong_chon[cot_giai].ne("")
        ].copy()
        if dong_chon.empty:
            raise BangRongError("Khong co du lieu giai dau hop le")

        mo_rong = self._mo_rong_lop_tuong(dong_chon)
        if mo_rong.empty:
            raise BangRongError("Khong co lop tuong hop le de tinh phan bo")

        phan_bo_chung = mo_rong["champion_class"].value_counts(normalize=True).sort_index()
        danh_sach_lop = phan_bo_chung.index
        vector_chung = phan_bo_chung.to_numpy(dtype=float)

        so_van_giai = dong_chon.groupby(cot_giai)[cot_tran].nunique()
        luot_chon_giai = dong_chon.groupby(cot_giai).size()
        dem_lop_giai = (
            mo_rong.groupby([cot_giai, "champion_class"])
            .size()
            .unstack(fill_value=0)
            .reindex(columns=danh_sach_lop, fill_value=0)
        )
        ty_trong_giai = dem_lop_giai.div(dem_lop_giai.sum(axis=1), axis=0)

        ket_qua = []
        for giai, dong in ty_trong_giai.iterrows():
            vector_giai = dong.to_numpy(dtype=float)
            do_lech = self.tinh_khoang_cach_phan_bo(vector_giai, vector_chung)
            so_van = int(so_van_giai.get(giai, 0))
            ket_qua.append(
                {
                    cot_giai: str(giai),
                    "so_van": so_van,
                    "so_luot_chon": int(luot_chon_giai.get(giai, 0)),
                    "do_lech_phan_bo": do_lech,
                    "dat_nguong": so_van >= self.nguong_van_lech,
                }
            )

        bang = pd.DataFrame(ket_qua)
        return bang.sort_values(
            by=["do_lech_phan_bo", cot_giai],
            ascending=[False, True],
        ).reset_index(drop=True)

    def do_lech_co_cau_tran(self) -> pd.DataFrame:
        """Tinh do lech co cau lop tuong cua tung tran dau so voi trung binh toan mua.

        Tra ve:
            Bang gom ma tran (`gameid`), giai dau (neu co), `so_luot_chon`,
            `do_lech_phan_bo` (Total Variation Distance trong [0, 1]) va
            `do_lech_diem_phan_tram` (do lech tuyet doi trung binh theo diem %).

        Ngoai le:
            BangRongError: khi khong co dong chon hop le de tinh do lech.
            ThieuCotError: khi thieu cot ma tran, tuong, vi tri hoac lop tuong.
            CotToanThieuError: khi mot cot bat buoc toan gia tri thieu.
        """
        cot_tran = self._cau_hinh.cot("match_id")
        cot_giai = self._cau_hinh.cot("league")
        cot_vi_tri = self._cau_hinh.cot("position")
        cot_tuong = self._cau_hinh.cot("champion_name")
        cot_lop_1 = self._cau_hinh.cot("champion_class_1")

        self._kiem_tra_cot([cot_tran, cot_vi_tri, cot_tuong, cot_lop_1])

        dong_chon = self._dong_chon()
        mo_rong = self._mo_rong_lop_tuong(dong_chon)
        if mo_rong.empty:
            raise BangRongError("Khong co lop tuong hop le de tinh do lech theo tran")

        co_cau_chung = mo_rong["champion_class"].value_counts(normalize=True).sort_index()
        danh_sach_lop = co_cau_chung.index
        vector_chung = co_cau_chung.to_numpy(dtype=float)

        so_luot_chon_tran = dong_chon.groupby(cot_tran).size()
        ty_le_lop_chung = (
            100.0 * mo_rong.groupby("champion_class").size().reindex(danh_sach_lop, fill_value=0)
            / len(dong_chon)
        )

        dem_tran = (
            mo_rong.groupby([cot_tran, "champion_class"])
            .size()
            .unstack(fill_value=0)
            .reindex(index=so_luot_chon_tran.index, columns=danh_sach_lop, fill_value=0)
        )
        tong_lop_tran = dem_tran.sum(axis=1).replace(0, np.nan)
        co_cau_tran = dem_tran.div(tong_lop_tran, axis=0).fillna(0.0)

        ma_tran_p = co_cau_tran.to_numpy(dtype=float)
        do_lech_tvd = np.array(
            [self.tinh_khoang_cach_phan_bo(p, vector_chung) for p in ma_tran_p],
            dtype=float,
        )

        ty_le_lop_tran = 100.0 * dem_tran.div(so_luot_chon_tran, axis=0)
        do_lech_mad = ty_le_lop_tran.sub(ty_le_lop_chung, axis=1).abs().mean(axis=1).to_numpy(
            dtype=float
        )

        du_lieu_ra: dict[str, object] = {cot_tran: dem_tran.index.astype(str)}
        if cot_giai in dong_chon.columns:
            giai_tran = (
                dong_chon.groupby(cot_tran)[cot_giai]
                .first()
                .reindex(dem_tran.index)
                .astype(str)
            )
            du_lieu_ra[cot_giai] = giai_tran.to_numpy()
        du_lieu_ra["so_luot_chon"] = (
            so_luot_chon_tran.reindex(dem_tran.index).astype(int).to_numpy()
        )
        du_lieu_ra["do_lech_phan_bo"] = do_lech_tvd
        du_lieu_ra["do_lech_diem_phan_tram"] = do_lech_mad

        return pd.DataFrame(du_lieu_ra).sort_values(
            by=["do_lech_phan_bo", cot_tran],
            ascending=[False, True],
        ).reset_index(drop=True)

    def tong_hop(self, theo: list[str]) -> pd.DataFrame:
        """Tong hop so lieu theo cac cot duoc chi dinh.

        Tham so:
            theo: danh sach ten cot dung de nhom.

        Tra ve:
            Bang moi, moi dong la mot nhom, kem cac cot thong ke mo ta.

        Ngoai le:
            ThieuCotError: khi `theo` rong hoac chua ten cot khong co trong du lieu.
            BangRongError: khi khong co du lieu hop le de tong hop.
            CotToanThieuError: khi cot nhom toan gia tri thieu.
        """
        if not theo:
            raise ThieuCotError("Danh sach cot nhom `theo` khong duoc rong")

        cot_tran = self._cau_hinh.cot("match_id")
        cot_vi_tri = self._cau_hinh.cot("position")
        cot_giai = self._cau_hinh.cot("league")

        if theo == ["champion_class"]:
            return self.ty_le_chon_cam_theo_lop()
        if set(theo) == {"champion_class", cot_vi_tri}:
            return self.ty_le_thang_theo_lop_vi_tri()
        if theo == [cot_giai]:
            return self.do_lech_co_cau_giai()
        if theo == [cot_tran]:
            return self.do_lech_co_cau_tran()

        cot_kiem_tra = [c for c in theo if c != "champion_class"]
        if "champion_class" in theo:
            cot_kiem_tra.append(self._cau_hinh.cot("champion_class_1"))
        self._kiem_tra_cot(cot_kiem_tra)

        cot_tuong = self._cau_hinh.cot("champion_name")
        if cot_vi_tri in self._df.columns and cot_tuong in self._df.columns:
            bang_nguon = self._dong_chon()
        else:
            bang_nguon = self._df.copy()

        if "champion_class" in theo:
            bang_nguon = self._mo_rong_lop_tuong(bang_nguon)

        cot_tran = self._cau_hinh.cot("match_id")
        cot_ket_qua = self._cau_hinh.cot("win_result")

        bang_nhom = bang_nguon.dropna(subset=theo).copy()
        if bang_nhom.empty:
            raise BangRongError("Khong co dong hop le sau khi loc gia tri thieu theo cot nhom")

        nhom = bang_nhom.groupby(theo, as_index=False)
        ket_qua = nhom.size().rename(columns={"size": "so_luot_chon"})
        if cot_tran in bang_nhom.columns:
            so_van = nhom[cot_tran].nunique().rename(columns={cot_tran: "so_van"})
            ket_qua = ket_qua.merge(so_van, on=theo, how="left")
        if cot_ket_qua in bang_nhom.columns:
            bang_nhom[cot_ket_qua] = pd.to_numeric(bang_nhom[cot_ket_qua], errors="coerce")
            hop_le = bang_nhom.dropna(subset=[cot_ket_qua])
            if not hop_le.empty:
                thang = (
                    hop_le.groupby(theo, as_index=False)[cot_ket_qua]
                    .agg(so_tran_thang="sum", _dem="count")
                )
                thang["ty_le_thang"] = thang["so_tran_thang"] / thang["_dem"] * 100.0
                ket_qua = ket_qua.merge(
                    thang.drop(columns=["_dem"]),
                    on=theo,
                    how="left",
                )

        return ket_qua.sort_values(by=theo).reset_index(drop=True)

    @staticmethod
    def _loc_theo_nguong(bang: pd.DataFrame, nguong: int, nhan: str) -> pd.DataFrame:
        """Giu cac dong dat nguong; neu khong co dong nao thi giu toan bo bang."""
        dat = bang.loc[bang["dat_nguong"]]
        if not dat.empty:
            return dat
        nhat_ky.warning("Khong co %s dat nguong %d van; dung toan bo bang.", nhan, nguong)
        return bang

    @staticmethod
    def _cuc_tri(
        bang: pd.DataFrame,
        cot_gia_tri: str,
        cot_phu: list[str],
        cao_nhat: bool,
    ) -> pd.Series:
        """Lay dong cao nhat hoac thap nhat theo cot gia tri, uu tien thu tu chu cai khi hoa."""
        cac_cot = [cot_gia_tri, *cot_phu]
        thu_tu = [not cao_nhat] + [True] * len(cot_phu)
        return bang.sort_values(by=cac_cot, ascending=thu_tu).iloc[0]

    def tra_loi_cau_hoi(self) -> dict[str, object]:
        """Tinh day du cac con so tra loi ba ve cua cau hoi phan tich.

        Tra ve:
            Tu dien chi chua gia tri vo huong (int, float, str) cho tung phan tra loi.

        Ngoai le:
            BangRongError: khi khong co du lieu hop le de tinh.
            ThieuCotError: khi thieu mot cot bat buoc.
            CotToanThieuError: khi mot cot bat buoc toan gia tri thieu.
        """
        cot_tran = self._cau_hinh.cot("match_id")
        cot_giai = self._cau_hinh.cot("league")
        cot_patch = self._cau_hinh.cot("patch")
        cot_tuong = self._cau_hinh.cot("champion_name")
        cot_vi_tri = self._cau_hinh.cot("position")
        cot_ket_qua = self._cau_hinh.cot("win_result")
        cot_lop_1 = self._cau_hinh.cot("champion_class_1")

        self._kiem_tra_cot(
            [cot_tran, cot_giai, cot_patch, cot_tuong, cot_vi_tri, cot_ket_qua, cot_lop_1]
        )
        self._lay_cot_cam()

        nhat_ky.info("Bat dau phan tich %s", repr(self))

        bang_chon_cam = self.ty_le_chon_cam_theo_lop()
        bang_thang = self.ty_le_thang_theo_lop_vi_tri()
        bang_lech = self.do_lech_co_cau_giai()

        ket_qua: dict[str, object] = {
            "tong_luot_chon": int(len(self._dong_chon())),
            "tong_luot_cam": int(len(self._dong_cam())),
        }

        chon_cao = self._cuc_tri(bang_chon_cam, "ty_le_chon", ["champion_class"], True)
        chon_thap = self._cuc_tri(bang_chon_cam, "ty_le_chon", ["champion_class"], False)
        cam_cao = self._cuc_tri(bang_chon_cam, "ty_le_cam", ["champion_class"], True)
        cam_thap = self._cuc_tri(bang_chon_cam, "ty_le_cam", ["champion_class"], False)

        ket_qua["lop_chon_nhieu_nhat"] = str(chon_cao["champion_class"])
        ket_qua["ty_le_chon_cao_nhat"] = round(float(chon_cao["ty_le_chon"]), 2)
        ket_qua["lop_chon_it_nhat"] = str(chon_thap["champion_class"])
        ket_qua["ty_le_chon_thap_nhat"] = round(float(chon_thap["ty_le_chon"]), 2)
        ket_qua["lop_cam_nhieu_nhat"] = str(cam_cao["champion_class"])
        ket_qua["ty_le_cam_cao_nhat"] = round(float(cam_cao["ty_le_cam"]), 2)
        ket_qua["lop_cam_it_nhat"] = str(cam_thap["champion_class"])
        ket_qua["ty_le_cam_thap_nhat"] = round(float(cam_thap["ty_le_cam"]), 2)

        for _, dong in bang_chon_cam.iterrows():
            ten_lop = str(dong["champion_class"]).strip().lower().replace(" ", "_")
            ket_qua[f"ty_le_chon_{ten_lop}"] = round(float(dong["ty_le_chon"]), 2)
            ket_qua[f"ty_le_cam_{ten_lop}"] = round(float(dong["ty_le_cam"]), 2)

        ket_qua["nguong_van_vi_tri"] = int(self.nguong_van_vi_tri)
        thang_xet = self._loc_theo_nguong(bang_thang, self.nguong_van_vi_tri, "cap (lop, vi tri)")
        thang_cao = self._cuc_tri(thang_xet, "ty_le_thang", ["champion_class", "position"], True)
        thang_thap = self._cuc_tri(thang_xet, "ty_le_thang", ["champion_class", "position"], False)

        ket_qua["cap_lop_vi_tri_thang_cao_nhat"] = (
            f"{thang_cao['champion_class']} - {thang_cao['position']}"
        )
        ket_qua["ty_le_thang_cao_nhat"] = round(float(thang_cao["ty_le_thang"]), 2)
        ket_qua["cap_lop_vi_tri_thang_thap_nhat"] = (
            f"{thang_thap['champion_class']} - {thang_thap['position']}"
        )
        ket_qua["ty_le_thang_thap_nhat"] = round(float(thang_thap["ty_le_thang"]), 2)

        for vi_tri, nhom_vi_tri in bang_thang.groupby("position", sort=True):
            tap_xet = self._loc_theo_nguong(
                nhom_vi_tri, self.nguong_van_vi_tri, f"lop o vi tri {vi_tri}"
            )
            cao_vt = self._cuc_tri(tap_xet, "ty_le_thang", ["champion_class"], True)
            thap_vt = self._cuc_tri(tap_xet, "ty_le_thang", ["champion_class"], False)
            ten_vt = str(vi_tri).strip().lower().replace(" ", "_")
            ket_qua[f"lop_thang_cao_nhat_{ten_vt}"] = str(cao_vt["champion_class"])
            ket_qua[f"ty_le_thang_cao_nhat_{ten_vt}"] = round(float(cao_vt["ty_le_thang"]), 2)
            ket_qua[f"lop_thang_thap_nhat_{ten_vt}"] = str(thap_vt["champion_class"])
            ket_qua[f"ty_le_thang_thap_nhat_{ten_vt}"] = round(float(thap_vt["ty_le_thang"]), 2)

        ket_qua["nguong_van_toi_thieu"] = int(self.nguong_van_lech)
        ket_qua["so_giai_dat_nguong"] = int(bang_lech["dat_nguong"].sum())
        lech_xet = self._loc_theo_nguong(bang_lech, self.nguong_van_lech, "giai dau")
        lech_xa = self._cuc_tri(lech_xet, "do_lech_phan_bo", [cot_giai], True)
        lech_gan = self._cuc_tri(lech_xet, "do_lech_phan_bo", [cot_giai], False)

        ket_qua["giai_lech_xa_nhat"] = str(lech_xa[cot_giai])
        ket_qua["do_lech_xa_nhat"] = round(float(lech_xa["do_lech_phan_bo"]), 4)
        ket_qua["so_van_giai_lech_xa_nhat"] = int(lech_xa["so_van"])
        ket_qua["giai_gan_muc_chung_nhat"] = str(lech_gan[cot_giai])
        ket_qua["do_lech_thap_nhat"] = round(float(lech_gan["do_lech_phan_bo"]), 4)

        bang_lech_tran = self.do_lech_co_cau_tran()
        tran_xa = self._cuc_tri(bang_lech_tran, "do_lech_phan_bo", [cot_tran], True)
        tran_gan = self._cuc_tri(bang_lech_tran, "do_lech_phan_bo", [cot_tran], False)
        ket_qua["so_tran_tinh_do_lech"] = int(len(bang_lech_tran))
        ket_qua["do_lech_tran_trung_binh"] = round(
            float(bang_lech_tran["do_lech_phan_bo"].mean()), 4
        )
        ket_qua["do_lech_tran_trung_vi"] = round(
            float(bang_lech_tran["do_lech_phan_bo"].median()), 4
        )
        ket_qua["do_lech_tran_do_lech_chuan"] = round(
            float(bang_lech_tran["do_lech_phan_bo"].std(ddof=0)), 4
        )
        ket_qua["do_lech_tran_p95"] = round(
            float(bang_lech_tran["do_lech_phan_bo"].quantile(0.95)), 4
        )
        ket_qua["tran_lech_xa_nhat"] = str(tran_xa[cot_tran])
        ket_qua["do_lech_tran_cao_nhat"] = round(float(tran_xa["do_lech_phan_bo"]), 4)
        ket_qua["tran_gan_trung_binh_nhat"] = str(tran_gan[cot_tran])
        ket_qua["do_lech_tran_thap_nhat"] = round(float(tran_gan["do_lech_phan_bo"]), 4)
        ket_qua["do_lech_tran_mad_trung_binh"] = round(
            float(bang_lech_tran["do_lech_diem_phan_tram"].mean()), 2
        )
        ket_qua["do_lech_tran_mad_cao_nhat"] = round(
            float(tran_xa["do_lech_diem_phan_tram"]), 2
        )

        return ket_qua


def tong_hop(df: pd.DataFrame, theo: list[str]) -> pd.DataFrame:
    """Tong hop so lieu theo cac cot duoc chi dinh.

    Tham so:
        df: bang du lieu da lam sach.
        theo: danh sach ten cot dung de nhom.

    Tra ve:
        Bang moi, moi dong la mot nhom, kem cac cot thong ke mo ta.

    Ngoai le:
        ThieuCotError: khi mot ten cot trong `theo` khong co trong df.
        BangRongError: khi df khong co dong nao.
        CotToanThieuError: khi mot cot bat buoc toan gia tri thieu.
    """
    return PhanTichDuLieu(df).tong_hop(theo)


def tra_loi_cau_hoi(df: pd.DataFrame) -> dict[str, object]:
    """Tinh cac con so tra loi cau hoi phan tich.

    Tham so:
        df: bang du lieu da lam sach.

    Tra ve:
        Tu dien, moi khoa la mot phan cua cau tra loi (so hoac chuoi).

    Ngoai le:
        BangRongError: khi df khong co dong nao.
        ThieuCotError: khi df thieu mot cot bat buoc.
        CotToanThieuError: khi mot cot bat buoc toan gia tri thieu.
    """
    return PhanTichDuLieu(df).tra_loi_cau_hoi()
