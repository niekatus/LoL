"""Bieu do: lop VeBieuDo va ham ve_bieu_do xuat cac bieu do ket qua ra tep PNG."""
from __future__ import annotations

import logging
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd

from .cau_hinh import QuanLyCauHinh
from .lop_co_so import BangRongError
from .phan_tich import PhanTichDuLieu
from .phan_tich_patch import PhanTichPatch

nhat_ky = logging.getLogger(__name__)

THU_TU_VI_TRI = ["top", "jng", "mid", "bot", "sup"]
THU_TU_SU_KIEN = ["buff", "adjustment", "nerf"]
THU_TU_CHI_SO = ["win_rate", "pick_rate", "ban_rate"]
NHAN_CHI_SO = {
    "win_rate": "Win rate",
    "pick_rate": "Pick rate",
    "ban_rate": "Ban rate",
}
MAU_SU_KIEN = {
    "buff": "#16A34A",
    "adjustment": "#D97706",
    "nerf": "#DC2626",
}


class VeBieuDo:
    """Tao va luu bo bieu do PNG phan tich lop tuong LoL Esports."""

    def __init__(
        self,
        df: pd.DataFrame,
        cau_hinh: QuanLyCauHinh | None = None,
        phan_tich: PhanTichDuLieu | None = None,
        bang_anh_huong: pd.DataFrame | None = None,
    ) -> None:
        """Khoi tao doi tuong ve bieu do tu bang du lieu va cau hinh.

        Tham so:
            df: bang du lieu da lam sach.
            cau_hinh: doi tuong cau hinh; mac dinh doc tu `cau_hinh.yaml`.
            phan_tich: doi tuong PhanTichDuLieu tuy chon de tai su dung ket qua.
            bang_anh_huong: bang B5 phan tich buff/nerf tuy chon de ve them bieu do thu 5.

        Ngoai le:
            BangRongError: khi df khong co dong nao.
        """
        if df.empty:
            raise BangRongError("Bang du lieu khong co dong nao de ve")
        self._cau_hinh = cau_hinh if cau_hinh is not None else QuanLyCauHinh.mac_dinh()
        self._phan_tich = (
            phan_tich
            if phan_tich is not None
            else PhanTichDuLieu(df, cau_hinh=self._cau_hinh)
        )
        self._bang_anh_huong = bang_anh_huong.copy() if bang_anh_huong is not None else None

    def __repr__(self) -> str:
        """Tra ve mo ta ngan doi tuong ve bieu do kem so van va DPI."""
        return f"VeBieuDo(so_van={len(self._phan_tich)}, dpi={self._cau_hinh.dpi})"

    @staticmethod
    def _gan_nhan_cot(ax: Any, cac_cot: Any, dinh_dang: str = "{:.1f}%") -> None:
        """Gan nhan gia tri phan tram phia tren moi cot trong bieu do cot."""
        for cot in cac_cot:
            cao = float(cot.get_height())
            ax.text(
                cot.get_x() + cot.get_width() / 2.0,
                cao + 0.6,
                dinh_dang.format(cao),
                ha="center",
                va="bottom",
                fontsize=8,
            )

    def _ve_chon_cam_theo_lop(self, bang: pd.DataFrame, thu_muc: Path, plt: Any) -> Path:
        """Ve bieu do cot ghep ty le pick va ban theo tung lop tuong."""
        fig, ax = plt.subplots(figsize=self._cau_hinh.kich_thuoc_hinh)
        vi_tri = np.arange(len(bang))
        do_rong = 0.38

        cot_chon = ax.bar(
            vi_tri - do_rong / 2,
            bang["ty_le_chon"],
            width=do_rong,
            color="#2563EB",
            label="Ty le chon (% luot pick)",
        )
        cot_cam = ax.bar(
            vi_tri + do_rong / 2,
            bang["ty_le_cam"],
            width=do_rong,
            color="#EA580C",
            label="Ty le cam (% luot ban)",
        )
        self._gan_nhan_cot(ax, cot_chon)
        self._gan_nhan_cot(ax, cot_cam)

        gia_tri_max = max(
            float(bang["ty_le_chon"].max()),
            float(bang["ty_le_cam"].max()),
            1.0,
        )
        ax.set_xticks(vi_tri)
        ax.set_xticklabels(bang["champion_class"], fontsize=10)
        ax.set_ylim(0, gia_tri_max * 1.18)
        ax.set_xlabel("Lop tuong (Data Dragon)")
        ax.set_ylabel("Ty le (%)")
        ax.set_title(
            f"Ty le pick va ban theo lop tuong ({len(self._phan_tich):,} van dau)"
        )
        ax.grid(axis="y", linestyle="--", alpha=0.35)
        ax.legend(
            loc="upper right",
            title="Tuong 2 lop duoc tinh vao ca hai nhom",
            fontsize=9,
            title_fontsize=8,
        )
        fig.tight_layout()
        tep = thu_muc / "b1_ty_le_chon_cam_theo_lop.png"
        fig.savefig(tep, dpi=self._cau_hinh.dpi)
        plt.close(fig)
        return tep

    def _ve_ty_le_thang_vi_tri(self, bang: pd.DataFrame, thu_muc: Path, plt: Any) -> Path:
        """Ve heatmap ty le thang theo tung cap (lop tuong, vi tri)."""
        gia_tri = bang.pivot(index="champion_class", columns="position", values="ty_le_thang")
        so_van = bang.pivot(index="champion_class", columns="position", values="so_van")
        dat_ng = bang.pivot(index="champion_class", columns="position", values="dat_nguong")

        cot_uu_tien = [c for c in THU_TU_VI_TRI if c in gia_tri.columns]
        cot_khac = sorted(c for c in gia_tri.columns if c not in cot_uu_tien)
        thu_tu_cot = cot_uu_tien + cot_khac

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
        thanh_mau.set_label(f"Ty le thang (%, thang mau {int(vmin)}-{int(vmax)}%)")

        nguong = self._cau_hinh.nguong_van_vi_tri
        for i, lop in enumerate(gia_tri.index):
            for j, vt in enumerate(gia_tri.columns):
                wr = gia_tri.loc[lop, vt]
                if pd.isna(wr):
                    ax.text(j, i, "--", ha="center", va="center", color="#6B7280", fontsize=9)
                    continue
                n_val = int(so_van.loc[lop, vt])
                hop_nguong = bool(dat_ng.loc[lop, vt])
                dau = "" if hop_nguong else "*"
                chu_mau = "#111827" if 43.0 <= float(wr) <= 57.0 else "#000000"
                ax.text(
                    j,
                    i,
                    f"{float(wr):.1f}%{dau}\n(n={n_val:,})",
                    ha="center",
                    va="center",
                    color=chu_mau,
                    fontsize=8,
                )

        ax.set_xticks(range(len(gia_tri.columns)))
        ax.set_xticklabels(gia_tri.columns, fontsize=10)
        ax.set_yticks(range(len(gia_tri.index)))
        ax.set_yticklabels(gia_tri.index, fontsize=10)
        ax.set_xlabel("Vi tri thi dau (position)")
        ax.set_ylabel("Lop tuong (champion_class)")
        ax.set_title(
            f"Ty le thang theo lop tuong va vi tri (* duoi nguong {nguong} van)"
        )
        fig.tight_layout()
        tep = thu_muc / "b2_ty_le_thang_theo_lop_vi_tri.png"
        fig.savefig(tep, dpi=self._cau_hinh.dpi)
        plt.close(fig)
        return tep

    def _ve_phan_bo_lech_tran(self, bang: pd.DataFrame, thu_muc: Path, plt: Any) -> Path:
        """Ve histogram phan bo do lech co cau lop tuong cua tung tran so voi trung binh."""
        fig, ax = plt.subplots(figsize=self._cau_hinh.kich_thuoc_hinh)
        gia_tri = bang["do_lech_phan_bo"].to_numpy(dtype=float)
        trung_binh = float(np.mean(gia_tri))
        trung_vi = float(np.median(gia_tri))
        gioi_han_phai = max(float(np.max(gia_tri)) * 1.08, 0.05)

        ax.hist(
            gia_tri,
            bins=self._cau_hinh.so_nhom_hist,
            range=(0.0, gioi_han_phai),
            color="#3B82F6",
            edgecolor="white",
            alpha=0.85,
            label=f"Phan bo {len(bang):,} tran dau",
        )
        ax.axvline(
            trung_binh,
            color="#DC2626",
            linestyle="--",
            linewidth=1.8,
            label=f"Trung binh: {trung_binh:.4f}",
        )
        ax.axvline(
            trung_vi,
            color="#059669",
            linestyle=":",
            linewidth=1.8,
            label=f"Trung vi: {trung_vi:.4f}",
        )
        ax.set_xlim(0.0, gioi_han_phai)
        ax.set_ylim(bottom=0)
        ax.set_xlabel("Do lech co cau lop tuong (Total Variation Distance, 0-1)")
        ax.set_ylabel("So tran dau (tran)")
        ax.set_title("Phan bo do lech co cau lop tuong cua cac tran dau so voi trung binh")
        ax.grid(axis="y", linestyle="--", alpha=0.35)
        ax.legend(loc="upper right", fontsize=9)
        fig.tight_layout()
        tep = thu_muc / "b3_phan_bo_do_lech_co_cau_tran.png"
        fig.savefig(tep, dpi=self._cau_hinh.dpi)
        plt.close(fig)
        return tep

    def _ve_lech_giai(self, bang: pd.DataFrame, thu_muc: Path, plt: Any) -> Path:
        """Ve bieu do cot do lech co cau chon tuong cua cac giai dau so voi toan mua."""
        cot_giai = self._cau_hinh.cot("league")
        nguong = self._cau_hinh.nguong_van_lech
        fig, ax = plt.subplots(figsize=self._cau_hinh.kich_thuoc_hinh)

        vi_tri = np.arange(len(bang))
        mau_cot = ["#2563EB" if dat else "#9CA3AF" for dat in bang["dat_nguong"]]
        ax.bar(vi_tri, bang["do_lech_phan_bo"], color=mau_cot)

        from matplotlib.patches import Patch

        chu_giai = [
            Patch(facecolor="#2563EB", label=f"Dat nguong (>= {nguong} van)"),
            Patch(facecolor="#9CA3AF", label=f"Duoi nguong (< {nguong} van)"),
        ]
        gia_tri_max = max(float(bang["do_lech_phan_bo"].max()), 0.01)
        ax.set_xticks(vi_tri)
        ax.set_xticklabels(bang[cot_giai], rotation=90 if len(bang) > 12 else 0, fontsize=8)
        ax.set_ylim(0, gia_tri_max * 1.15)
        ax.set_xlabel("Giai dau (league)")
        ax.set_ylabel("Do lech co cau (Total Variation Distance, 0-1)")
        ax.set_title("Do lech co cau lop tuong duoc chon theo giai dau so voi toan mua")
        ax.grid(axis="y", linestyle="--", alpha=0.35)
        ax.legend(handles=chu_giai, loc="upper right", fontsize=9)
        fig.tight_layout()
        tep = thu_muc / "b4_do_lech_co_cau_giai.png"
        fig.savefig(tep, dpi=self._cau_hinh.dpi)
        plt.close(fig)
        return tep

    def _ve_anh_huong_patch(self, bang_b5: pd.DataFrame, thu_muc: Path, plt: Any) -> Path | None:
        """Ve bieu do cot thay doi trung binh win/pick/ban (diem %) quanh su kien buff/nerf."""
        tom_tat = PhanTichPatch.tong_hop_theo_loai_su_kien(bang_b5)
        hop_le = tom_tat.loc[tom_tat["so_dong_ok"] > 0]
        if hop_le.empty:
            return None

        chi_so_co = [m for m in THU_TU_CHI_SO if m in set(hop_le["metric"])]
        loai_co = [e for e in THU_TU_SU_KIEN if e in set(hop_le["event_type"])]
        if not chi_so_co or not loai_co:
            return None

        fig, ax = plt.subplots(figsize=self._cau_hinh.kich_thuoc_hinh)
        vi_tri = np.arange(len(chi_so_co))
        do_rong = 0.72 / max(len(loai_co), 1)
        gia_tri_abs = 0.5

        for idx, loai in enumerate(loai_co):
            do_dich = (idx - (len(loai_co) - 1) / 2.0) * do_rong
            du_lieu_loai = hop_le.loc[hop_le["event_type"].eq(loai)].set_index("metric")
            chieu_cao = [
                float(du_lieu_loai.loc[m, "delta_trung_binh_pp"])
                if m in du_lieu_loai.index and pd.notna(du_lieu_loai.loc[m, "delta_trung_binh_pp"])
                else 0.0
                for m in chi_so_co
            ]
            so_mau = [
                int(du_lieu_loai.loc[m, "so_dong_ok"]) if m in du_lieu_loai.index else 0
                for m in chi_so_co
            ]
            cac_cot = ax.bar(
                vi_tri + do_dich,
                chieu_cao,
                width=do_rong * 0.92,
                color=MAU_SU_KIEN.get(loai, "#6B7280"),
                label=loai.capitalize(),
            )
            for cot, n_val in zip(cac_cot, so_mau):
                cao = float(cot.get_height())
                gia_tri_abs = max(gia_tri_abs, abs(cao))
                va = "bottom" if cao >= 0 else "top"
                offset = 0.08 if cao >= 0 else -0.08
                ax.text(
                    cot.get_x() + cot.get_width() / 2.0,
                    cao + offset,
                    f"{cao:+.2f}\n(n={n_val})",
                    ha="center",
                    va=va,
                    fontsize=7.5,
                )

        ax.axhline(0.0, color="#111827", linewidth=1.0)
        ax.set_ylim(-gia_tri_abs * 1.45, gia_tri_abs * 1.45)
        ax.set_xticks(vi_tri)
        ax.set_xticklabels([NHAN_CHI_SO.get(m, m) for m in chi_so_co], fontsize=10)
        ax.set_xlabel("Chi so theo doi")
        ax.set_ylabel("Thay doi trung binh sau - truoc (diem %)")
        ax.set_title("Bien dong trung binh win/pick/ban quanh su kien patch (cac dong ok)")
        ax.grid(axis="y", linestyle="--", alpha=0.35)
        ax.legend(loc="upper right", fontsize=9, title="Loai su kien", title_fontsize=8)
        fig.tight_layout()
        tep = thu_muc / "b5_anh_huong_buff_nerf.png"
        fig.savefig(tep, dpi=self._cau_hinh.dpi)
        plt.close(fig)
        return tep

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
        bang_chon_cam = self._phan_tich.ty_le_chon_cam_theo_lop()
        bang_thang = self._phan_tich.ty_le_thang_theo_lop_vi_tri()
        bang_lech_giai = self._phan_tich.do_lech_co_cau_giai()
        bang_lech_tran = self._phan_tich.do_lech_co_cau_tran()

        import matplotlib

        matplotlib.use("Agg")
        import matplotlib.pyplot as plt

        thu_muc = Path(thu_muc_ra)
        thu_muc.mkdir(parents=True, exist_ok=True)
        nhat_ky.info("Bat dau ve bieu do voi %r", self)

        cac_tep = [
            self._ve_chon_cam_theo_lop(bang_chon_cam, thu_muc, plt),
            self._ve_ty_le_thang_vi_tri(bang_thang, thu_muc, plt),
            self._ve_phan_bo_lech_tran(bang_lech_tran, thu_muc, plt),
            self._ve_lech_giai(bang_lech_giai, thu_muc, plt),
        ]
        if self._bang_anh_huong is not None and not self._bang_anh_huong.empty:
            tep_b5 = self._ve_anh_huong_patch(self._bang_anh_huong, thu_muc, plt)
            if tep_b5 is not None:
                cac_tep.append(tep_b5)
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
