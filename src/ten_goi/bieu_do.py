"""Bieu do: lop VeBieuDo va ham ve_bieu_do xuat bo bieu do ket qua ra tep PNG."""
from __future__ import annotations

import logging
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd

from .cau_hinh import QuanLyCauHinh
from .lop_co_so import BangRongError
from .nap import chuan_hoa_patch
from .phan_tich import PhanTichDuLieu
from .phan_tich_patch import PhanTichPatch

nhat_ky = logging.getLogger(__name__)

THU_TU_VI_TRI = ["top", "jng", "mid", "bot", "sup"]
THU_TU_LOP = ["Mage", "Fighter", "Tank", "Support", "Marksman", "Assassin"]
THU_TU_SU_KIEN = ["buff", "adjustment", "nerf", "unchanged"]
NHAN_SU_KIEN = {
    "buff": "Buff",
    "adjustment": "Adjustment",
    "nerf": "Nerf",
    "unchanged": "Không đổi",
}
MAU_SU_KIEN = {
    "buff": "#16A34A",
    "adjustment": "#D97706",
    "nerf": "#DC2626",
    "unchanged": "#64748B",
}
MAU_LOP = {
    "Mage": "#2563EB",
    "Fighter": "#DC2626",
    "Tank": "#0D9488",
    "Support": "#7C3AED",
    "Marksman": "#EA580C",
    "Assassin": "#DB2777",
}
NHAN_CHI_SO = {
    "win_rate": "Win rate (tỷ lệ thắng)",
    "pick_rate": "Pick rate (tỷ lệ chọn theo trận)",
    "ban_rate": "Ban rate (tỷ lệ cấm theo trận)",
}


def _thu_tu_patch(value: str) -> tuple[int, int]:
    """Chuyen chuoi patch 'major.minor' thanh tuple so de sap xep."""
    phan = value.split(".")
    return int(phan[0]), int(phan[1])


class VeBieuDo:
    """Tao va luu bo bieu do PNG tra loi nam cau hoi phan tich LoL Esports."""

    def __init__(
        self,
        df: pd.DataFrame,
        cau_hinh: QuanLyCauHinh | None = None,
        phan_tich: PhanTichDuLieu | None = None,
        bang_anh_huong: pd.DataFrame | None = None,
        bang_doi_chung: pd.DataFrame | None = None,
    ) -> None:
        """Khoi tao doi tuong ve bieu do tu bang du lieu va cau hinh.

        Tham so:
            df: bang du lieu da lam sach.
            cau_hinh: doi tuong cau hinh; mac dinh doc tu `cau_hinh.yaml`.
            phan_tich: doi tuong PhanTichDuLieu tuy chon de tai su dung.
            bang_anh_huong: bang B5 su kien buff/nerf/adjustment tuy chon.
            bang_doi_chung: bang nhom doi chung `unchanged` tuy chon.

        Ngoai le:
            BangRongError: khi df khong co dong nao.
        """
        if df.empty:
            raise BangRongError("Bang du lieu khong co dong nao de ve")
        self._cau_hinh = cau_hinh if cau_hinh is not None else QuanLyCauHinh.mac_dinh()
        self._df = df.copy()
        self._phan_tich = (
            phan_tich
            if phan_tich is not None
            else PhanTichDuLieu(df, cau_hinh=self._cau_hinh)
        )
        self._bang_anh_huong = bang_anh_huong.copy() if bang_anh_huong is not None else None
        self._bang_doi_chung = bang_doi_chung.copy() if bang_doi_chung is not None else None

    def __repr__(self) -> str:
        """Tra ve mo ta ngan doi tuong ve bieu do kem so van va DPI."""
        return f"VeBieuDo(so_van={len(self._phan_tich)}, dpi={self._cau_hinh.dpi})"

    def _chu_thich_nguon(self, kem_patch_notes: bool = False) -> str:
        """Tao dong chu thich nguon du lieu va pham vi patch dong tu du lieu."""
        cot_patch = self._cau_hinh.cot("patch")
        pham_vi = "không xác định"
        if cot_patch in self._df.columns:
            cac_patch = sorted(
                {p for p in self._df[cot_patch].map(chuan_hoa_patch).dropna()},
                key=_thu_tu_patch,
            )
            if len(cac_patch) == 1:
                pham_vi = f"patch {cac_patch[0]}"
            elif cac_patch:
                pham_vi = f"patch {cac_patch[0]}–{cac_patch[-1]}"
        nguon = "Oracle's Elixir & Riot Data Dragon"
        if kem_patch_notes:
            nguon += " & Riot Patch Notes"
        return f"Nguồn: {nguon} | Phạm vi: {pham_vi} | n = {len(self._phan_tich):,} trận đấu"

    @staticmethod
    def _gan_chan_trang(fig: Any, chu_thich: str, le_duoi: float = 0.08) -> None:
        """Dat chu thich nguon o chan hinh ma khong chong len nhan truc."""
        fig.text(
            0.01,
            0.012,
            chu_thich,
            fontsize=8,
            color="#475569",
            ha="left",
            va="bottom",
        )
        fig.tight_layout(rect=(0.0, le_duoi, 1.0, 1.0))

    @staticmethod
    def _cau_hinh_font(plt: Any) -> None:
        """Dung font DejaVu Sans ho tro day du dau tieng Viet."""
        plt.rcParams["font.family"] = "DejaVu Sans"
        plt.rcParams["axes.unicode_minus"] = False

    def _co_cau_lop_theo_giai(self, gioi_han_giai: int = 15) -> pd.DataFrame:
        """Tinh ty trong co cau lop tuong (%) cho cac giai nhieu tran nhat va toan mua."""
        cot_tran = self._cau_hinh.cot("match_id")
        cot_giai = self._cau_hinh.cot("league")
        chon = self._phan_tich._dong_chon()
        mo_rong = self._phan_tich._mo_rong_lop_tuong(chon)

        so_van_giai = chon.groupby(cot_giai)[cot_tran].nunique().sort_values(ascending=False)
        nguong = self._cau_hinh.nguong_van_lech
        dat_nguong = so_van_giai.loc[so_van_giai >= nguong]
        chon_giai = dat_nguong.head(gioi_han_giai) if not dat_nguong.empty else so_van_giai
        ds_giai = list(chon_giai.index)

        dem = (
            mo_rong.loc[mo_rong[cot_giai].isin(ds_giai)]
            .groupby([cot_giai, "champion_class"])
            .size()
            .unstack(fill_value=0)
        )
        cac_lop = [c for c in THU_TU_LOP if c in dem.columns]
        cac_lop += sorted(c for c in dem.columns if c not in cac_lop)
        dem = dem.reindex(index=ds_giai, columns=cac_lop, fill_value=0)
        ty_trong = dem.div(dem.sum(axis=1).replace(0, np.nan), axis=0).fillna(0.0) * 100.0

        chung = (
            mo_rong["champion_class"].value_counts(normalize=True).reindex(cac_lop, fill_value=0.0)
            * 100.0
        )
        ty_trong.loc["Toàn mùa"] = chung
        ty_trong.index = [
            f"{g} (n={int(chon_giai[g]):,})" if g in chon_giai.index
            else f"{g} (n={len(self._phan_tich):,})"
            for g in ty_trong.index
        ]
        return ty_trong

    # ---------------------------------------------------------------- Cau 1
    def ve_pick_rate(self, thu_muc: Path, plt: Any) -> Path:
        """Ve bieu do cot ngang ty le pick (%) theo tung lop tuong.

        Tham so:
            thu_muc: thu muc luu tep PNG.
            plt: doi tuong `matplotlib.pyplot`.

        Tra ve:
            Duong dan tep PNG da xuat.
        """
        bang = self._phan_tich.ty_le_chon_cam_theo_lop().sort_values(
            by=["ty_le_chon", "champion_class"], ascending=[True, False]
        )
        fig, ax = plt.subplots(figsize=self._cau_hinh.kich_thuoc_hinh)
        mau = [MAU_LOP.get(c, "#2563EB") for c in bang["champion_class"]]
        cac_cot = ax.barh(bang["champion_class"], bang["ty_le_chon"], color=mau, height=0.62)

        gia_tri_max = max(float(bang["ty_le_chon"].max()), 1.0)
        for cot, n_val in zip(cac_cot, bang["so_luot_chon"]):
            rong = float(cot.get_width())
            ax.text(
                rong + gia_tri_max * 0.015,
                cot.get_y() + cot.get_height() / 2.0,
                f"{rong:.2f}% ({int(n_val):,} lượt)",
                va="center",
                ha="left",
                fontsize=9,
            )

        ax.set_xlim(0, gia_tri_max * 1.32)
        ax.set_xlabel("Tỷ lệ lượt chọn (%) — tướng 2 lớp được tính vào cả 2 nhóm")
        ax.set_ylabel("Lớp tướng (Data Dragon)")
        ax.set_title("Câu 1: Tỷ lệ chọn (Pick rate) theo lớp tướng")
        ax.grid(axis="x", linestyle="--", alpha=0.35)
        self._gan_chan_trang(fig, self._chu_thich_nguon() + " | Tổng 6 lớp > 100% do tướng 2 tag")
        tep = thu_muc / "h1_pick_rate_theo_lop.png"
        fig.savefig(tep, dpi=self._cau_hinh.dpi)
        plt.close(fig)
        return tep

    def ve_co_cau_pick_theo_giai(self, thu_muc: Path, plt: Any) -> Path:
        """Ve bieu do cot chong 100% co cau lop tuong duoc chon theo giai dau.

        Tham so:
            thu_muc: thu muc luu tep PNG.
            plt: doi tuong `matplotlib.pyplot`.

        Tra ve:
            Duong dan tep PNG da xuat.
        """
        ty_trong = self._co_cau_lop_theo_giai()
        chieu_cao = max(self._cau_hinh.kich_thuoc_hinh[1], len(ty_trong) * 0.4 + 1.8)
        fig, ax = plt.subplots(figsize=(self._cau_hinh.kich_thuoc_hinh[0], chieu_cao))

        trai = np.zeros(len(ty_trong))
        for lop in ty_trong.columns:
            gia_tri = ty_trong[lop].to_numpy(dtype=float)
            ax.barh(
                ty_trong.index,
                gia_tri,
                left=trai,
                color=MAU_LOP.get(lop, "#64748B"),
                edgecolor="white",
                linewidth=0.5,
                label=lop,
            )
            trai += gia_tri

        ax.invert_yaxis()
        ax.set_xlim(0, 100)
        ax.set_xlabel("Tỷ trọng trong tổng nhãn lớp tướng được chọn (%)")
        ax.set_ylabel("Giải đấu (số trận)")
        ax.set_title("Câu 1 (bổ trợ): Cơ cấu lớp tướng được chọn theo giải đấu")
        ax.legend(
            loc="upper center",
            bbox_to_anchor=(0.5, -0.09 if len(ty_trong) > 10 else -0.15),
            ncol=min(6, len(ty_trong.columns)),
            frameon=False,
            fontsize=9,
        )
        chu_thich = (
            self._chu_thich_nguon()
            + " | Hiển thị tối đa 15 giải đạt ngưỡng nhiều trận nhất"
        )
        self._gan_chan_trang(fig, chu_thich, le_duoi=0.05 if len(ty_trong) > 10 else 0.07)
        tep = thu_muc / "h2_co_cau_pick_theo_giai.png"
        fig.savefig(tep, dpi=self._cau_hinh.dpi)
        plt.close(fig)
        return tep

    # ---------------------------------------------------------------- Cau 2
    def ve_ban_rate(self, thu_muc: Path, plt: Any) -> Path:
        """Ve bieu do cot ngang ty le ban (%) theo tung lop tuong.

        Tham so:
            thu_muc: thu muc luu tep PNG.
            plt: doi tuong `matplotlib.pyplot`.

        Tra ve:
            Duong dan tep PNG da xuat.
        """
        bang = self._phan_tich.ty_le_chon_cam_theo_lop().sort_values(
            by=["ty_le_cam", "champion_class"], ascending=[True, False]
        )
        fig, ax = plt.subplots(figsize=self._cau_hinh.kich_thuoc_hinh)
        mau = [MAU_LOP.get(c, "#EA580C") for c in bang["champion_class"]]
        cac_cot = ax.barh(bang["champion_class"], bang["ty_le_cam"], color=mau, height=0.62)

        gia_tri_max = max(float(bang["ty_le_cam"].max()), 1.0)
        for cot, n_val in zip(cac_cot, bang["so_luot_cam"]):
            rong = float(cot.get_width())
            ax.text(
                rong + gia_tri_max * 0.015,
                cot.get_y() + cot.get_height() / 2.0,
                f"{rong:.2f}% ({int(n_val):,} lượt)",
                va="center",
                ha="left",
                fontsize=9,
            )

        ax.set_xlim(0, gia_tri_max * 1.32)
        ax.set_xlabel("Tỷ lệ lượt cấm (%) — tướng 2 lớp được tính vào cả 2 nhóm")
        ax.set_ylabel("Lớp tướng (Data Dragon)")
        ax.set_title("Câu 2: Tỷ lệ cấm (Ban rate) theo lớp tướng")
        ax.grid(axis="x", linestyle="--", alpha=0.35)
        self._gan_chan_trang(fig, self._chu_thich_nguon() + " | Tổng 6 lớp > 100% do tướng 2 tag")
        tep = thu_muc / "h3_ban_rate_theo_lop.png"
        fig.savefig(tep, dpi=self._cau_hinh.dpi)
        plt.close(fig)
        return tep

    def ve_pick_ban_comparison(self, thu_muc: Path, plt: Any) -> Path:
        """Ve bieu do cot ghep so sanh ty le pick va ban theo tung lop tuong.

        Tham so:
            thu_muc: thu muc luu tep PNG.
            plt: doi tuong `matplotlib.pyplot`.

        Tra ve:
            Duong dan tep PNG da xuat.
        """
        bang = self._phan_tich.ty_le_chon_cam_theo_lop()
        fig, ax = plt.subplots(figsize=self._cau_hinh.kich_thuoc_hinh)
        vi_tri = np.arange(len(bang))
        do_rong = 0.38

        cot_chon = ax.bar(
            vi_tri - do_rong / 2,
            bang["ty_le_chon"],
            width=do_rong,
            color="#2563EB",
            label="Tỷ lệ chọn (% lượt pick)",
        )
        cot_cam = ax.bar(
            vi_tri + do_rong / 2,
            bang["ty_le_cam"],
            width=do_rong,
            color="#EA580C",
            label="Tỷ lệ cấm (% lượt ban)",
        )
        gia_tri_max = max(float(bang["ty_le_chon"].max()), float(bang["ty_le_cam"].max()), 1.0)
        for cot in (*cot_chon, *cot_cam):
            cao = float(cot.get_height())
            ax.text(
                cot.get_x() + cot.get_width() / 2.0,
                cao + gia_tri_max * 0.015,
                f"{cao:.1f}%",
                ha="center",
                va="bottom",
                fontsize=8,
            )

        ax.set_xticks(vi_tri)
        ax.set_xticklabels(bang["champion_class"], fontsize=10)
        ax.set_ylim(0, gia_tri_max * 1.2)
        ax.set_xlabel("Lớp tướng (Data Dragon)")
        ax.set_ylabel("Tỷ lệ (%)")
        ax.set_title("Câu 2 (bổ trợ): So sánh tỷ lệ chọn (Pick) và cấm (Ban) theo lớp tướng")
        ax.grid(axis="y", linestyle="--", alpha=0.35)
        ax.legend(
            loc="upper right",
            title="Tướng 2 lớp được tính vào cả hai nhóm",
            fontsize=9,
            title_fontsize=8,
        )
        self._gan_chan_trang(fig, self._chu_thich_nguon())
        tep = thu_muc / "h4_so_sanh_pick_ban_theo_lop.png"
        fig.savefig(tep, dpi=self._cau_hinh.dpi)
        plt.close(fig)
        return tep

    # ---------------------------------------------------------------- Cau 3
    def ve_win_rate_heatmap(self, thu_muc: Path, plt: Any) -> Path:
        """Ve heatmap ty le thang theo tung cap (lop tuong, vi tri).

        Tham so:
            thu_muc: thu muc luu tep PNG.
            plt: doi tuong `matplotlib.pyplot`.

        Tra ve:
            Duong dan tep PNG da xuat.
        """
        bang = self._phan_tich.ty_le_thang_theo_lop_vi_tri()
        gia_tri = bang.pivot(index="champion_class", columns="position", values="ty_le_thang")
        so_van = bang.pivot(index="champion_class", columns="position", values="so_van")
        dat_ng = bang.pivot(index="champion_class", columns="position", values="dat_nguong")

        cot_uu_tien = [c for c in THU_TU_VI_TRI if c in gia_tri.columns]
        thu_tu_cot = cot_uu_tien + sorted(c for c in gia_tri.columns if c not in cot_uu_tien)
        gia_tri = gia_tri.reindex(columns=thu_tu_cot).sort_index()
        so_van = so_van.reindex(index=gia_tri.index, columns=thu_tu_cot)
        dat_ng = dat_ng.reindex(index=gia_tri.index, columns=thu_tu_cot)

        min_val = float(np.nanmin(gia_tri.to_numpy(dtype=float)))
        max_val = float(np.nanmax(gia_tri.to_numpy(dtype=float)))
        vmin = 0.0 if (min_val < 35.0 or max_val > 65.0) else 40.0
        vmax = 100.0 if (min_val < 35.0 or max_val > 65.0) else 60.0

        fig, ax = plt.subplots(figsize=self._cau_hinh.kich_thuoc_hinh)
        bang_mau = plt.get_cmap("RdYlGn").with_extremes(bad="#E5E7EB")
        du_lieu_ma = np.ma.masked_invalid(gia_tri.to_numpy(dtype=float))
        anh = ax.imshow(du_lieu_ma, aspect="auto", vmin=vmin, vmax=vmax, cmap=bang_mau)
        thanh_mau = fig.colorbar(anh, ax=ax)
        thanh_mau.set_label(f"Tỷ lệ thắng (%, thang màu {int(vmin)}–{int(vmax)}%)")

        nguong = self._cau_hinh.nguong_van_vi_tri
        for i, lop in enumerate(gia_tri.index):
            for j, vt in enumerate(gia_tri.columns):
                wr = gia_tri.loc[lop, vt]
                if pd.isna(wr):
                    ax.text(j, i, "--", ha="center", va="center", color="#6B7280", fontsize=9)
                    continue
                n_val = int(so_van.loc[lop, vt])
                dau = "" if bool(dat_ng.loc[lop, vt]) else "*"
                ax.text(
                    j,
                    i,
                    f"{float(wr):.1f}%{dau}\n(n={n_val:,})",
                    ha="center",
                    va="center",
                    color="#111827",
                    fontsize=8,
                )

        ax.set_xticks(range(len(gia_tri.columns)))
        ax.set_xticklabels(gia_tri.columns, fontsize=10)
        ax.set_yticks(range(len(gia_tri.index)))
        ax.set_yticklabels(gia_tri.index, fontsize=10)
        ax.set_xlabel("Vị trí thi đấu")
        ax.set_ylabel("Lớp tướng (Data Dragon)")
        ax.set_title(f"Câu 3: Tỷ lệ thắng (Win rate) theo lớp tướng và vị trí (* < {nguong} ván)")
        self._gan_chan_trang(fig, self._chu_thich_nguon())
        tep = thu_muc / "h5_win_rate_heatmap.png"
        fig.savefig(tep, dpi=self._cau_hinh.dpi)
        plt.close(fig)
        return tep

    def ve_win_rate_by_position(self, thu_muc: Path, plt: Any) -> Path:
        """Ve bieu do cot nhom so sanh ty le thang cua cac lop trong tung vi tri.

        Tham so:
            thu_muc: thu muc luu tep PNG.
            plt: doi tuong `matplotlib.pyplot`.

        Tra ve:
            Duong dan tep PNG da xuat.
        """
        from matplotlib.lines import Line2D
        from matplotlib.patches import Patch

        bang = self._phan_tich.ty_le_thang_theo_lop_vi_tri()
        cac_vt = [v for v in THU_TU_VI_TRI if v in set(bang["position"])]
        cac_vt += sorted(v for v in set(bang["position"]) if v not in cac_vt)
        cac_lop = [c for c in THU_TU_LOP if c in set(bang["champion_class"])]
        cac_lop += sorted(c for c in set(bang["champion_class"]) if c not in cac_lop)

        fig, ax = plt.subplots(figsize=(11.5, 6.2))
        vi_tri = np.arange(len(cac_vt))
        do_rong = 0.80 / max(len(cac_lop), 1)
        min_val = float(bang["ty_le_thang"].min())
        max_val = float(bang["ty_le_thang"].max())
        y_thap = 0.0 if min_val < 35.0 else 35.0
        y_cao = min(100.0, max(60.0, max_val + 4.0))

        pivot_wr = bang.pivot(index="position", columns="champion_class", values="ty_le_thang")
        pivot_ok = bang.pivot(index="position", columns="champion_class", values="dat_nguong")

        for idx, lop in enumerate(cac_lop):
            dich = (idx - (len(cac_lop) - 1) / 2.0) * do_rong
            for j, vt in enumerate(cac_vt):
                if vt not in pivot_wr.index or lop not in pivot_wr.columns:
                    continue
                wr = pivot_wr.loc[vt, lop]
                if pd.isna(wr):
                    continue
                dat = bool(pivot_ok.loc[vt, lop])
                ax.bar(
                    vi_tri[j] + dich,
                    float(wr),
                    width=do_rong * 0.90,
                    color=MAU_LOP.get(lop, "#64748B"),
                    alpha=0.92 if dat else 0.35,
                    hatch="" if dat else "//",
                    edgecolor="white",
                    linewidth=0.5,
                )

        ax.axhline(50.0, color="#111827", linestyle="--", linewidth=1.2)
        chu_giai = [
            Patch(facecolor=MAU_LOP.get(lop, "#64748B"), label=lop) for lop in cac_lop
        ]
        chu_giai.append(
            Line2D([0], [0], color="#111827", linestyle="--", linewidth=1.2, label="Mốc 50%")
        )
        nguong = self._cau_hinh.nguong_van_vi_tri
        chu_giai.append(
            Patch(
                facecolor="#94A3B8",
                alpha=0.45,
                hatch="//",
                edgecolor="white",
                label=f"< {nguong} ván",
            )
        )
        ax.set_xticks(vi_tri)
        ax.set_xticklabels(cac_vt, fontsize=10)
        ax.set_ylim(y_thap, y_cao)
        nhan_truc_y = (
            "Tỷ lệ thắng (%)"
            if y_thap == 0.0
            else f"Tỷ lệ thắng (%, trục tung bắt đầu từ {int(y_thap)}%)"
        )
        ax.set_ylabel(nhan_truc_y)
        ax.set_xlabel("Vị trí thi đấu")
        ax.set_title("Câu 3 (bổ trợ): So sánh tỷ lệ thắng giữa các lớp trong từng vị trí")
        ax.grid(axis="y", linestyle="--", alpha=0.35)
        ax.legend(handles=chu_giai, loc="upper center", bbox_to_anchor=(0.5, -0.12), ncol=4)
        chu_thich = (
            self._chu_thich_nguon()
            + f" | Cột mờ/gạch chéo: dưới ngưỡng {nguong} ván"
        )
        self._gan_chan_trang(fig, chu_thich, le_duoi=0.06)
        tep = thu_muc / "h6_win_rate_theo_vi_tri.png"
        fig.savefig(tep, dpi=self._cau_hinh.dpi)
        plt.close(fig)
        return tep

    # ---------------------------------------------------------------- Cau 4
    def ve_lech_theo_giai(self, thu_muc: Path, plt: Any) -> Path:
        """Ve bieu do cot do lech co cau chon tuong cua cac giai dau so voi toan mua.

        Tham so:
            thu_muc: thu muc luu tep PNG.
            plt: doi tuong `matplotlib.pyplot`.

        Tra ve:
            Duong dan tep PNG da xuat.
        """
        from matplotlib.patches import Patch

        bang = self._phan_tich.do_lech_co_cau_giai()
        cot_giai = self._cau_hinh.cot("league")
        nguong = self._cau_hinh.nguong_van_lech
        fig, ax = plt.subplots(figsize=self._cau_hinh.kich_thuoc_hinh)

        vi_tri = np.arange(len(bang))
        mau_cot = ["#2563EB" if dat else "#94A3B8" for dat in bang["dat_nguong"]]
        ax.bar(vi_tri, bang["do_lech_phan_bo"], color=mau_cot)

        chu_giai = [
            Patch(facecolor="#2563EB", label=f"Đạt ngưỡng (≥ {nguong} ván)"),
            Patch(facecolor="#94A3B8", label=f"Dưới ngưỡng (< {nguong} ván)"),
        ]
        gia_tri_max = max(float(bang["do_lech_phan_bo"].max()), 0.01)
        ax.set_xticks(vi_tri)
        ax.set_xticklabels(bang[cot_giai], rotation=90 if len(bang) > 12 else 0, fontsize=8)
        ax.set_ylim(0, gia_tri_max * 1.15)
        ax.set_xlabel("Giải đấu")
        ax.set_ylabel("Độ lệch TVD (Total Variation Distance, 0–1)")
        ax.set_title("Câu 4: Độ lệch cơ cấu lớp tướng được chọn theo giải đấu so với toàn mùa")
        ax.grid(axis="y", linestyle="--", alpha=0.35)
        ax.legend(handles=chu_giai, loc="upper right", fontsize=9)
        self._gan_chan_trang(fig, self._chu_thich_nguon())
        tep = thu_muc / "h7_do_lech_theo_giai.png"
        fig.savefig(tep, dpi=self._cau_hinh.dpi)
        plt.close(fig)
        return tep

    def ve_phan_phoi_do_lech(self, thu_muc: Path, plt: Any) -> Path:
        """Ve histogram phan bo do lech co cau lop tuong cua tung tran so voi trung binh.

        Tham so:
            thu_muc: thu muc luu tep PNG.
            plt: doi tuong `matplotlib.pyplot`.

        Tra ve:
            Duong dan tep PNG da xuat.
        """
        bang = self._phan_tich.do_lech_co_cau_tran()
        fig, ax = plt.subplots(figsize=self._cau_hinh.kich_thuoc_hinh)
        gia_tri = bang["do_lech_phan_bo"].to_numpy(dtype=float)
        trung_binh = float(np.mean(gia_tri))
        trung_vi = float(np.median(gia_tri))
        p95 = float(np.quantile(gia_tri, 0.95))
        gioi_han_phai = max(float(np.max(gia_tri)) * 1.08, 0.05)

        ax.hist(
            gia_tri,
            bins=self._cau_hinh.so_nhom_hist,
            range=(0.0, gioi_han_phai),
            color="#3B82F6",
            edgecolor="white",
            alpha=0.85,
            label=f"Phân bố {len(bang):,} trận đấu",
        )
        ax.axvline(
            trung_binh,
            color="#DC2626",
            linestyle="--",
            linewidth=1.8,
            label=f"Trung bình: {trung_binh:.4f}",
        )
        ax.axvline(
            trung_vi,
            color="#059669",
            linestyle=":",
            linewidth=1.8,
            label=f"Trung vị: {trung_vi:.4f}",
        )
        ax.axvline(
            p95,
            color="#D97706",
            linestyle="-.",
            linewidth=1.6,
            label=f"Phân vị 95%: {p95:.4f}",
        )
        ax.set_xlim(0.0, gioi_han_phai)
        ax.set_ylim(bottom=0)
        ax.set_xlabel("Độ lệch TVD (Total Variation Distance, 0–1)")
        ax.set_ylabel("Số trận đấu (trận)")
        ax.set_title("Câu 4 (bổ trợ): Phân bố độ lệch cơ cấu lớp tướng giữa các trận đấu")
        ax.grid(axis="y", linestyle="--", alpha=0.35)
        ax.legend(loc="upper right", fontsize=9)
        self._gan_chan_trang(fig, self._chu_thich_nguon())
        tep = thu_muc / "h8_phan_phoi_do_lech_tran.png"
        fig.savefig(tep, dpi=self._cau_hinh.dpi)
        plt.close(fig)
        return tep

    # ---------------------------------------------------------------- Cau 5
    def _ve_metric_pre_post_patch(
        self,
        chi_so: str,
        ten_tep: str,
        tieu_de: str,
        thu_muc: Path,
        plt: Any,
    ) -> Path | None:
        """Ve bieu do 2 panel (phan phoi boxplot + trung binh & 95% CI) cho 1 chi so patch."""
        if self._bang_anh_huong is None or self._bang_anh_huong.empty:
            return None

        cac_bang = [self._bang_anh_huong]
        if self._bang_doi_chung is not None and not self._bang_doi_chung.empty:
            cac_bang.append(self._bang_doi_chung)
        gop = pd.concat(cac_bang, ignore_index=True)

        du_lieu = gop.loc[
            gop["metric"].eq(chi_so)
            & gop["status"].eq("ok")
            & gop["delta_percentage_points"].notna()
        ].copy()
        if du_lieu.empty:
            return None

        tom_tat = PhanTichPatch.tong_hop_theo_loai_su_kien(
            self._bang_anh_huong,
            bang_doi_chung=self._bang_doi_chung,
            seed=self._cau_hinh.seed,
        )
        tom_tat_cs = tom_tat.loc[tom_tat["metric"].eq(chi_so)].set_index("event_type")
        loai_co = [e for e in THU_TU_SU_KIEN if e in set(du_lieu["event_type"])]
        if not loai_co:
            return None

        # Lay tap con dong nhat voi win_rate ok de so sanh cong bang tren pick/ban.
        tom_tat_wr_cohort = None
        if chi_so != "win_rate" and {"champion_name", "event_patch"}.issubset(gop.columns):
            tom_tat_wr_cohort = PhanTichPatch.tong_hop_theo_loai_su_kien(
                self._bang_anh_huong,
                bang_doi_chung=self._bang_doi_chung,
                seed=self._cau_hinh.seed,
                chi_cung_tap_win_rate=True,
            )
            tom_tat_wr_cohort = tom_tat_wr_cohort.loc[
                tom_tat_wr_cohort["metric"].eq(chi_so)
            ].set_index("event_type")

        fig, (ax_box, ax_ci) = plt.subplots(
            1, 2, figsize=(12.2, 6.0), gridspec_kw={"width_ratios": [1.15, 1.0]}
        )
        bo_sinh = np.random.default_rng(self._cau_hinh.seed)
        cac_mang = [
            pd.to_numeric(
                du_lieu.loc[du_lieu["event_type"].eq(loai), "delta_percentage_points"],
                errors="coerce",
            )
            .dropna()
            .to_numpy(dtype=float)
            for loai in loai_co
        ]
        vi_tri = np.arange(len(loai_co))

        # Panel trai: Boxplot + scatter jitter hien thi phan phoi va diem ngoai lai.
        bp = ax_box.boxplot(
            cac_mang,
            positions=vi_tri,
            widths=0.52,
            patch_artist=True,
            showfliers=False,
            medianprops={"color": "#0F172A", "linewidth": 1.8},
        )
        for patch, loai in zip(bp["boxes"], loai_co):
            patch.set_facecolor(MAU_SU_KIEN.get(loai, "#64748B"))
            patch.set_alpha(0.32)
            patch.set_edgecolor(MAU_SU_KIEN.get(loai, "#64748B"))
        for idx, (loai, mang) in enumerate(zip(loai_co, cac_mang)):
            mau = MAU_SU_KIEN.get(loai, "#64748B")
            hien_thi = mang
            if len(mang) > 250:
                hien_thi = bo_sinh.choice(mang, size=250, replace=False)
            nhieu = bo_sinh.uniform(-0.16, 0.16, size=len(hien_thi))
            ax_box.scatter(
                idx + nhieu,
                hien_thi,
                color=mau,
                alpha=0.22 if len(mang) > 80 else 0.45,
                s=14,
                edgecolors="none",
            )

        ax_box.axhline(0.0, color="#111827", linestyle="--", linewidth=1.1)
        ax_box.set_xticks(vi_tri)
        ax_box.set_xticklabels([NHAN_SU_KIEN[e] for e in loai_co], fontsize=9.5)
        ax_box.set_ylabel("Δ = sau − trước (điểm phần trăm)")
        ax_box.set_title("Phân phối thay đổi (Boxplot & trung vị)")
        ax_box.grid(axis="y", linestyle="--", alpha=0.35)

        # Panel phai: Trung binh ± 95% Bootstrap CI + doi chieu tap con win_rate ok.
        from matplotlib.lines import Line2D

        gioi_han_duoi = 0.0
        gioi_han_tren = 0.0
        co_cohort = False
        for idx, loai in enumerate(loai_co):
            dong = tom_tat_cs.loc[loai]
            tb = float(dong["delta_trung_binh_pp"])
            ci_lo = float(dong["ci95_thap_pp"])
            ci_hi = float(dong["ci95_cao_pp"])
            n_val = int(dong["so_dong_ok"])
            r_pre = dong["rate_before_tb"]
            r_post = dong["rate_after_tb"]
            mau = MAU_SU_KIEN.get(loai, "#64748B")

            ax_ci.errorbar(
                idx,
                tb,
                yerr=[[max(0.0, tb - ci_lo)], [max(0.0, ci_hi - tb)]],
                fmt="o",
                color=mau,
                ecolor=mau,
                elinewidth=2.2,
                capsize=6,
                markersize=8,
                zorder=4,
            )
            gioi_han_duoi = min(gioi_han_duoi, ci_lo, tb)
            gioi_han_tren = max(gioi_han_tren, ci_hi, tb)

            if tom_tat_wr_cohort is not None and loai in tom_tat_wr_cohort.index:
                wr_row = tom_tat_wr_cohort.loc[loai]
                if pd.notna(wr_row["delta_trung_binh_pp"]):
                    wr_tb = float(wr_row["delta_trung_binh_pp"])
                    ax_ci.scatter(
                        idx + 0.19,
                        wr_tb,
                        marker="D",
                        s=42,
                        facecolors="white",
                        edgecolors="#0F172A",
                        linewidths=1.2,
                        zorder=5,
                    )
                    co_cohort = True
                    gioi_han_duoi = min(gioi_han_duoi, wr_tb)
                    gioi_han_tren = max(gioi_han_tren, wr_tb)

            chu_nhan = f"{tb:+.2f} pp\n(n={n_val})"
            if pd.notna(r_pre) and pd.notna(r_post):
                chu_nhan += f"\n{float(r_pre):.1f}→{float(r_post):.1f}%"
            ax_ci.annotate(
                chu_nhan,
                xy=(idx, ci_hi),
                xytext=(0, 8),
                textcoords="offset points",
                ha="center",
                va="bottom",
                fontsize=7.6,
                color="#0F172A",
                bbox={"facecolor": "white", "alpha": 0.85, "edgecolor": "none", "pad": 1.4},
            )

        tay_legend = [
            Line2D(
                [0],
                [0],
                marker="o",
                color="#0F172A",
                linewidth=1.8,
                markersize=6.5,
                label="Trung bình ± 95% CI",
            )
        ]
        if co_cohort:
            tay_legend.append(
                Line2D(
                    [0],
                    [0],
                    marker="D",
                    color="none",
                    markerfacecolor="white",
                    markeredgecolor="#0F172A",
                    markeredgewidth=1.2,
                    markersize=6,
                    label="Cùng tập win_rate ok",
                )
            )
        bien = max(abs(gioi_han_tren - gioi_han_duoi) * 0.28, 1.5)
        ax_ci.set_ylim(gioi_han_duoi - bien * 0.55, gioi_han_tren + bien * 1.48)
        ax_ci.axhline(0.0, color="#111827", linestyle="--", linewidth=1.1)
        ax_ci.set_xticks(vi_tri)
        ax_ci.set_xticklabels([NHAN_SU_KIEN[e] for e in loai_co], fontsize=9.5)
        ax_ci.set_ylabel("Trung bình Δ (điểm phần trăm)")
        ax_ci.set_title("Trung bình Δ và khoảng tin cậy 95% (Bootstrap)")
        ax_ci.grid(axis="y", linestyle="--", alpha=0.35)
        ax_ci.legend(handles=tay_legend, loc="upper right", fontsize=8.5)

        fig.suptitle(tieu_de, fontsize=12.5, fontweight="bold", y=0.98)
        cau_hinh_patch = self._cau_hinh.lay("adjust_impact")["comparison"]
        mo_ta_cs = (
            f"Cửa sổ: {cau_hinh_patch['patches_before']} patch trước → "
            f"{cau_hinh_patch['patches_after']} patch sau | "
            f"Ngưỡng ≥ {cau_hinh_patch['min_games']} trận | "
            "So sánh mô tả, không khẳng định nhân quả"
        )
        if chi_so == "win_rate":
            mo_ta_cs += " | Lưu ý: cần xét hồi quy về trung bình khi tách pre <50% và ≥50%"
        chu_thich = self._chu_thich_nguon(kem_patch_notes=True) + "\n" + mo_ta_cs
        fig.text(0.01, 0.012, chu_thich, fontsize=7.8, color="#475569", ha="left", va="bottom")
        fig.tight_layout(rect=(0.0, 0.09, 1.0, 0.94))

        tep = thu_muc / ten_tep
        fig.savefig(tep, dpi=self._cau_hinh.dpi)
        plt.close(fig)
        return tep

    def ve_win_rate_pre_post_patch(self, thu_muc: Path, plt: Any) -> Path | None:
        """Ve bieu do bien dong win rate truoc va sau patch kem nhom doi chung.

        Tham so:
            thu_muc: thu muc luu tep PNG.
            plt: doi tuong `matplotlib.pyplot`.

        Tra ve:
            Duong dan tep PNG, hoac `None` neu khong co du lieu B5 hop le.
        """
        return self._ve_metric_pre_post_patch(
            "win_rate",
            "h9_win_rate_pre_post_patch.png",
            "Câu 5: Biến động Win rate trước và sau sự kiện patch",
            thu_muc,
            plt,
        )

    def ve_pick_rate_pre_post_patch(self, thu_muc: Path, plt: Any) -> Path | None:
        """Ve bieu do bien dong pick rate truoc va sau patch kem nhom doi chung.

        Tham so:
            thu_muc: thu muc luu tep PNG.
            plt: doi tuong `matplotlib.pyplot`.

        Tra ve:
            Duong dan tep PNG, hoac `None` neu khong co du lieu B5 hop le.
        """
        return self._ve_metric_pre_post_patch(
            "pick_rate",
            "h10_pick_rate_pre_post_patch.png",
            "Câu 5: Biến động Pick rate (theo trận) trước và sau sự kiện patch",
            thu_muc,
            plt,
        )

    def ve_ban_rate_pre_post_patch(self, thu_muc: Path, plt: Any) -> Path | None:
        """Ve bieu do bien dong ban rate truoc va sau patch kem nhom doi chung.

        Tham so:
            thu_muc: thu muc luu tep PNG.
            plt: doi tuong `matplotlib.pyplot`.

        Tra ve:
            Duong dan tep PNG, hoac `None` neu khong co du lieu B5 hop le.
        """
        return self._ve_metric_pre_post_patch(
            "ban_rate",
            "h11_ban_rate_pre_post_patch.png",
            "Câu 5: Biến động Ban rate (theo trận) trước và sau sự kiện patch",
            thu_muc,
            plt,
        )

    def ve_tat_ca(self, thu_muc_ra: str | Path) -> list[Path]:
        """Ve tat ca bieu do phan tich va luu duoi dang tep PNG trong thu_muc_ra.

        Tham so:
            thu_muc_ra: thu muc dich luu cac tep `.png`.

        Tra ve:
            Danh sach duong dan cac tep PNG da tao.

        Ngoai le:
            BangRongError: khi du lieu khong du de ve.
            ThieuCotError: khi thieu cot bat buoc.
            CotToanThieuError: khi cot bat buoc toan gia tri thieu.
        """
        # Kiem tra hop le du lieu truoc khi tao thu muc hoac khoi tao matplotlib.
        self._phan_tich.ty_le_chon_cam_theo_lop()
        self._phan_tich.ty_le_thang_theo_lop_vi_tri()
        self._phan_tich.do_lech_co_cau_giai()
        self._phan_tich.do_lech_co_cau_tran()

        import matplotlib

        matplotlib.use("Agg")
        import matplotlib.pyplot as plt

        self._cau_hinh_font(plt)
        thu_muc = Path(thu_muc_ra)
        thu_muc.mkdir(parents=True, exist_ok=True)
        nhat_ky.info("Bat dau ve bieu do voi %r", self)

        cac_tep = [
            self.ve_pick_rate(thu_muc, plt),
            self.ve_co_cau_pick_theo_giai(thu_muc, plt),
            self.ve_ban_rate(thu_muc, plt),
            self.ve_pick_ban_comparison(thu_muc, plt),
            self.ve_win_rate_heatmap(thu_muc, plt),
            self.ve_win_rate_by_position(thu_muc, plt),
            self.ve_lech_theo_giai(thu_muc, plt),
            self.ve_phan_phoi_do_lech(thu_muc, plt),
        ]
        for ham in (
            self.ve_win_rate_pre_post_patch,
            self.ve_pick_rate_pre_post_patch,
            self.ve_ban_rate_pre_post_patch,
        ):
            tep_patch = ham(thu_muc, plt)
            if tep_patch is not None:
                cac_tep.append(tep_patch)
        return cac_tep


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
        CotToanThieuError: khi mot cot bat buoc toan gia tri thieu.
    """
    return VeBieuDo(df).ve_tat_ca(thu_muc_ra)
