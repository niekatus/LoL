"""Phan tich bien dong win/pick/ban cua tuong quanh cac patch co su kien buff/nerf."""
from __future__ import annotations

import json
import logging
from pathlib import Path
from typing import Any

import pandas as pd

from .cau_hinh import QuanLyCauHinh
from .lop_co_so import (
    BangRongError,
    DuLieuKhongHopLeError,
    KhongTimThayNguonError,
    ThieuCotError,
)
from .nap import NapSuKienPatch, chuan_hoa_patch

nhat_ky = logging.getLogger(__name__)
COT_SU_KIEN = ["champion_name", "event_patch", "event_type"]
LOAI_SU_KIEN_HOP_LE = {"buff", "nerf", "adjustment"}


def _thu_tu_patch(value: str) -> tuple[int, int]:
    """Chuyen chuoi patch 'major.minor' thanh tuple so de sap xep dung thu tu."""
    phan = value.split(".")
    return int(phan[0]), int(phan[1])


def su_kien_tu_datadragon(thu_muc: str | Path) -> pd.DataFrame:
    """Suy ra buff/nerf/adjustment tu thay doi base stats trong cac tep champion.json.

    Day chi la phuong an du phong tham do; JSON Data Dragon khong mo ta day du
    thay doi ky nang hay noi dung patch notes chinh thuc.

    Tham so:
        thu_muc: thu muc chua cac tep `<version>.json` cua Data Dragon.

    Tra ve:
        Bang su kien gom `champion_name`, `event_patch`, `event_type`, `prev_patch`.

    Ngoai le:
        KhongTimThayNguonError: khi thu muc co it hon hai tep champion.json.
    """
    thu_muc_path = Path(thu_muc)
    cac_tep = sorted(
        thu_muc_path.glob("*.json"),
        key=lambda p: tuple(int(x) if x.isdigit() else 0 for x in p.stem.split(".")),
    )
    if len(cac_tep) < 2:
        raise KhongTimThayNguonError(
            f"Can it nhat hai champion.json de so sanh patch: {thu_muc_path}"
        )

    snapshots: list[tuple[str, dict[str, dict[str, Any]]]] = []
    for tep in cac_tep:
        du_lieu = json.loads(tep.read_text(encoding="utf-8"))
        patch = chuan_hoa_patch(du_lieu.get("version", tep.stem))
        if patch is None:
            continue
        champ_data = du_lieu.get("data", {})
        by_id = {
            str(champ.get("id", "")): champ
            for champ in champ_data.values()
            if champ.get("id")
        }
        snapshots.append((patch, by_id))

    events: list[dict[str, object]] = []
    for (patch_truoc, truoc), (patch_sau, sau) in zip(snapshots, snapshots[1:]):
        for champion_id in sorted(truoc.keys() & sau.keys()):
            stats_truoc = truoc[champion_id].get("stats", {})
            stats_sau = sau[champion_id].get("stats", {})
            tang = giam = 0
            for chi_so in stats_truoc.keys() & stats_sau.keys():
                try:
                    delta = float(stats_sau[chi_so]) - float(stats_truoc[chi_so])
                except (TypeError, ValueError):
                    continue
                tang += int(delta > 1e-9)
                giam += int(delta < -1e-9)
            if not tang and not giam:
                continue
            loai = "adjustment" if tang and giam else "buff" if tang else "nerf"
            events.append({
                "champion_name": str(sau[champion_id].get("name", champion_id)),
                "event_patch": patch_sau,
                "event_type": loai,
                "prev_patch": patch_truoc,
            })
    return pd.DataFrame(events, columns=[*COT_SU_KIEN, "prev_patch"])


def chuan_hoa_bang_su_kien(events: pd.DataFrame) -> pd.DataFrame:
    """Chuan hoa ten cot va gia tri cua bang su kien buff/nerf/adjustment.

    Tham so:
        events: bang su kien patch tho.

    Tra ve:
        Bang moi gom dung ba cot `champion_name`, `event_patch`, `event_type`.

    Ngoai le:
        ThieuCotError: khi bang thieu mot trong ba cot bat buoc.
        DuLieuKhongHopLeError: khi `event_type` co gia tri ngoai buff/nerf/adjustment.
    """
    anh_xa = NapSuKienPatch.ANH_XA_COT
    bang = events.rename(
        columns={c: anh_xa[c] for c in events.columns if c in anh_xa}
    ).copy()
    thieu = [c for c in COT_SU_KIEN if c not in bang.columns]
    if thieu:
        raise ThieuCotError(f"Bang su kien patch thieu cot: {thieu}")

    bang = bang[COT_SU_KIEN].copy()
    bang["champion_name"] = bang["champion_name"].astype("string").str.strip()
    bang["event_patch"] = bang["event_patch"].map(chuan_hoa_patch)
    bang["event_type"] = (
        bang["event_type"]
        .astype("string")
        .str.strip()
        .str.lower()
        .replace({"adjust": "adjustment"})
    )
    bang = bang.dropna(subset=COT_SU_KIEN)
    bang = bang.loc[bang["champion_name"].ne("")].copy()

    sai = sorted(set(bang["event_type"]) - LOAI_SU_KIEN_HOP_LE)
    if sai:
        raise DuLieuKhongHopLeError(f"Loai su kien patch khong hop le: {sai}")
    return bang.drop_duplicates(COT_SU_KIEN).reset_index(drop=True)


def doc_su_kien_patch_kem_nguon(cau_hinh: QuanLyCauHinh) -> tuple[pd.DataFrame, str]:
    """Doc bang su kien patch tu CSV cau hinh, hoac du phong tu Data Dragon.

    Tham so:
        cau_hinh: doi tuong cau hinh du an.

    Tra ve:
        Cap `(bang_su_kien, ma_nguon)` voi `ma_nguon` la `'csv'` hoac `'datadragon_fallback'`.

    Ngoai le:
        KhongTimThayNguonError: khi khong co CSV va thu muc Data Dragon khong du tep.
        ThieuCotError: khi CSV su kien thieu cot bat buoc.
        DuLieuKhongHopLeError: khi CSV su kien chua loai su kien khong hop le.
    """
    tep_su_kien = cau_hinh.duong_dan_su_kien_patch
    if tep_su_kien.is_file():
        return NapSuKienPatch(tep_su_kien).doc(), "csv"
    nhat_ky.warning(
        "Khong thay %s; suy ra su kien tu thay doi base stats Data Dragon",
        tep_su_kien,
    )
    events = su_kien_tu_datadragon(cau_hinh.duong_dan_du_an.du_lieu_ngoai / "champion")
    return chuan_hoa_bang_su_kien(events), "datadragon_fallback"


def doc_su_kien_patch(cau_hinh: QuanLyCauHinh) -> pd.DataFrame:
    """Doc bang su kien patch theo cau hinh du an.

    Tham so:
        cau_hinh: doi tuong cau hinh du an.

    Tra ve:
        Bang su kien gom `champion_name`, `event_patch`, `event_type`.

    Ngoai le:
        KhongTimThayNguonError: khi khong co CSV va khong du tep Data Dragon de du phong.
        ThieuCotError: khi CSV su kien thieu cot bat buoc.
        DuLieuKhongHopLeError: khi CSV su kien chua loai su kien khong hop le.
    """
    bang, _ = doc_su_kien_patch_kem_nguon(cau_hinh)
    return bang


class PhanTichPatch:
    """So sanh win/pick/ban rate cua tung tuong truoc va sau cac su kien buff/nerf."""

    def __init__(
        self,
        df: pd.DataFrame,
        events: pd.DataFrame,
        cau_hinh: QuanLyCauHinh | None = None,
    ) -> None:
        """Khoi tao doi tuong phan tich tac dong patch.

        Tham so:
            df: bang du lieu tran dau da lam sach.
            events: bang su kien patch gom `champion_name`, `event_patch`, `event_type`.
            cau_hinh: doi tuong cau hinh; mac dinh doc tu `cau_hinh.yaml`.

        Ngoai le:
            BangRongError: khi `df` hoac `events` rong.
            ThieuCotError: khi `df` hoac `events` thieu cot bat buoc.
            DuLieuKhongHopLeError: khi loai su kien patch khong hop le.
        """
        self._cau_hinh = cau_hinh if cau_hinh is not None else QuanLyCauHinh.mac_dinh()
        self._events = chuan_hoa_bang_su_kien(events)
        if df.empty or self._events.empty:
            raise BangRongError("Khong co du lieu tran hoac su kien patch de phan tich")
        self._df = df.copy()
        self._kiem_tra_cot()

    def __len__(self) -> int:
        """Tra ve so su kien patch hop le duoc dua vao phan tich."""
        cfg = self._cau_hinh.lay("adjust_impact")
        return int(self._events["event_type"].isin(cfg["patch_events"]).sum())

    def __repr__(self) -> str:
        """Tra ve chuoi tom tat doi tuong phan tich patch."""
        return (
            f"PhanTichPatch(so_su_kien={len(self)}, "
            f"mau_so={self.mau_so_pick_ban}, min_games={self.nguong_van})"
        )

    @property
    def mau_so_pick_ban(self) -> str:
        """Che do mau so tinh pick/ban rate ('games' hoac 'slots')."""
        return self._cau_hinh.mau_so_pick_ban

    @property
    def nguong_van(self) -> int:
        """So tran toi thieu moi cua so truoc/sau de xem la du co mau."""
        return self._cau_hinh.nguong_van_patch

    def _kiem_tra_cot(self) -> None:
        """Kiem tra cac cot bat buoc trong bang tran dau."""
        cac_cot = [
            self._cau_hinh.cot("match_id"),
            self._cau_hinh.cot("patch"),
            self._cau_hinh.cot("champion_name"),
            self._cau_hinh.cot("position"),
            self._cau_hinh.cot("win_result"),
        ]
        thieu = [c for c in cac_cot if c not in self._df.columns]
        if thieu:
            raise ThieuCotError(f"Du lieu tran thieu cot: {thieu}")

    def _tach_pick_ban(self) -> tuple[pd.DataFrame, pd.DataFrame]:
        """Tach bang luot chon va bang luot cam da chuan hoa khoa patch."""
        cot_tran = self._cau_hinh.cot("match_id")
        cot_patch = self._cau_hinh.cot("patch")
        cot_tuong = self._cau_hinh.cot("champion_name")
        cot_vi_tri = self._cau_hinh.cot("position")
        cot_ket_qua = self._cau_hinh.cot("win_result")
        cot_bans = self._cau_hinh.cot_cam(self._df.columns)

        vi_tri = self._df[cot_vi_tri].astype("string").str.strip()
        picks = self._df.loc[vi_tri.ne("team")].copy()
        picks["_patch"] = picks[cot_patch].map(chuan_hoa_patch)
        picks["_result"] = pd.to_numeric(picks[cot_ket_qua], errors="coerce")
        picks[cot_tuong] = picks[cot_tuong].astype("string").str.strip()
        picks = picks.dropna(subset=["_patch", cot_tuong])

        if not cot_bans:
            return picks, pd.DataFrame(columns=[cot_tran, cot_tuong, "_patch"])

        dong_doi = self._df.loc[vi_tri.eq("team")].copy()
        if dong_doi.empty:
            khoa = [cot_tran]
            if "side" in self._df.columns:
                khoa.append("side")
            dong_doi = self._df.drop_duplicates(khoa).copy()

        ban_id = [cot_tran, cot_patch]
        if "side" in dong_doi.columns:
            ban_id.append("side")
        # Tranh xung dot khi ten cot dich trung voi cot co san (vi du `champion`).
        bans = dong_doi[[*ban_id, *cot_bans]].melt(
            id_vars=ban_id,
            value_vars=cot_bans,
            value_name="_ban_champion",
        )
        bans = bans.rename(columns={"_ban_champion": cot_tuong})
        bans["_patch"] = bans[cot_patch].map(chuan_hoa_patch)
        bans[cot_tuong] = bans[cot_tuong].astype("string").str.strip()
        bans = bans.dropna(subset=["_patch", cot_tuong])
        return picks, bans

    def _tinh_metric_cua_so(
        self,
        picks: pd.DataFrame,
        bans: pd.DataFrame,
        patches: list[str],
        champion: str,
        metric: str,
    ) -> tuple[float | None, int, int, int]:
        """Tinh ty le mot chi so trong cua so patch.

        Tra ve:
            Bo bon `(ty_le_pct, so_tran_tuong_ung_voi_nguong, so_tran_co_tuong, tong_so_tran)`.
        """
        cot_tran = self._cau_hinh.cot("match_id")
        cot_tuong = self._cau_hinh.cot("champion_name")

        p_win = picks.loc[picks["_patch"].isin(patches)]
        tong_so_tran = int(p_win[cot_tran].nunique())

        if metric == "win_rate":
            dong_tuong = p_win.loc[p_win[cot_tuong].eq(champion)]
            ket_qua = dong_tuong["_result"]
            hop_le = ket_qua.isin([0, 1])
            so_tran_hop_le = int(dong_tuong.loc[hop_le, cot_tran].nunique())
            ty_le = float(ket_qua.loc[hop_le].mean() * 100.0) if hop_le.any() else None
            return ty_le, so_tran_hop_le, so_tran_hop_le, tong_so_tran

        if metric == "pick_rate":
            dong_tuong = p_win.loc[p_win[cot_tuong].eq(champion)]
            so_tran_co_tuong = int(dong_tuong[cot_tran].nunique())
            if self.mau_so_pick_ban == "games":
                ty_le = (so_tran_co_tuong / tong_so_tran * 100.0) if tong_so_tran > 0 else None
            else:
                ty_le = (len(dong_tuong) / len(p_win) * 100.0) if len(p_win) > 0 else None
            return ty_le, tong_so_tran, so_tran_co_tuong, tong_so_tran

        b_win = bans.loc[bans["_patch"].isin(patches)]
        dong_cam = b_win.loc[b_win[cot_tuong].eq(champion)]
        so_tran_cam = int(dong_cam[cot_tran].nunique())
        if self.mau_so_pick_ban == "games":
            ty_le = (so_tran_cam / tong_so_tran * 100.0) if tong_so_tran > 0 else None
        else:
            ty_le = (len(dong_cam) / len(b_win) * 100.0) if len(b_win) > 0 else None
        return ty_le, tong_so_tran, so_tran_cam, tong_so_tran

    def phan_tich(self) -> pd.DataFrame:
        """Tinh bang bien dong win/pick/ban rate truoc va sau tung su kien patch.

        Tra ve:
            Bang ket qua chi tiet gom cot su kien, cua so patch, mau so, ty le
            truoc/sau, `delta_percentage_points` va `status`.

        Ngoai le:
            BangRongError: khi khong co su kien nao thuoc loai duoc bat trong cau hinh.
        """
        cfg = self._cau_hinh.lay("adjust_impact")
        events = self._events.loc[self._events["event_type"].isin(cfg["patch_events"])].copy()
        if events.empty:
            raise BangRongError("Khong co su kien patch nao duoc bat trong cau hinh")

        so_patch_truoc = int(cfg["comparison"]["patches_before"])
        so_patch_sau = int(cfg["comparison"]["patches_after"])
        nguong = self.nguong_van
        cac_chi_so = list(cfg["tracked_metrics"])

        picks, bans = self._tach_pick_ban()
        thu_tu_patch = sorted(set(picks["_patch"].dropna()), key=_thu_tu_patch)

        dong_ket_qua: list[dict[str, object]] = []
        for sk in events.itertuples(index=False):
            champion = str(sk.champion_name)
            event_patch = str(sk.event_patch)
            event_type = str(sk.event_type)

            if event_patch not in thu_tu_patch:
                for chi_so in cac_chi_so:
                    dong_ket_qua.append({
                        "champion_name": champion,
                        "event_patch": event_patch,
                        "event_type": event_type,
                        "metric": chi_so,
                        "denominator_mode": self.mau_so_pick_ban,
                        "patches_before": "",
                        "patches_after": "",
                        "games_before": None,
                        "games_after": None,
                        "champ_games_before": None,
                        "champ_games_after": None,
                        "total_games_before": None,
                        "total_games_after": None,
                        "rate_before": None,
                        "rate_after": None,
                        "delta_percentage_points": None,
                        "status": "event_patch_not_in_matches",
                    })
                continue

            idx = thu_tu_patch.index(event_patch)
            cua_so_truoc = thu_tu_patch[max(0, idx - so_patch_truoc):idx]
            cua_so_sau = thu_tu_patch[idx:idx + so_patch_sau]
            if len(cua_so_truoc) != so_patch_truoc or len(cua_so_sau) != so_patch_sau:
                for chi_so in cac_chi_so:
                    dong_ket_qua.append({
                        "champion_name": champion,
                        "event_patch": event_patch,
                        "event_type": event_type,
                        "metric": chi_so,
                        "denominator_mode": self.mau_so_pick_ban,
                        "patches_before": ",".join(cua_so_truoc),
                        "patches_after": ",".join(cua_so_sau),
                        "games_before": None,
                        "games_after": None,
                        "champ_games_before": None,
                        "champ_games_after": None,
                        "total_games_before": None,
                        "total_games_after": None,
                        "rate_before": None,
                        "rate_after": None,
                        "delta_percentage_points": None,
                        "status": "insufficient_patch_window",
                    })
                continue

            for chi_so in cac_chi_so:
                ty_le_tr, n_tr, champ_tr, tong_tr = self._tinh_metric_cua_so(
                    picks, bans, cua_so_truoc, champion, chi_so
                )
                ty_le_sau, n_sau, champ_sau, tong_sau = self._tinh_metric_cua_so(
                    picks, bans, cua_so_sau, champion, chi_so
                )
                if ty_le_tr is None or ty_le_sau is None:
                    trang_thai = "metric_without_data"
                elif min(n_tr, n_sau) < nguong:
                    trang_thai = "below_min_games"
                else:
                    trang_thai = "ok"

                delta = (
                    ty_le_sau - ty_le_tr
                    if ty_le_tr is not None and ty_le_sau is not None
                    else None
                )
                dong_ket_qua.append({
                    "champion_name": champion,
                    "event_patch": event_patch,
                    "event_type": event_type,
                    "metric": chi_so,
                    "denominator_mode": self.mau_so_pick_ban,
                    "patches_before": ",".join(cua_so_truoc),
                    "patches_after": ",".join(cua_so_sau),
                    "games_before": n_tr,
                    "games_after": n_sau,
                    "champ_games_before": champ_tr,
                    "champ_games_after": champ_sau,
                    "total_games_before": tong_tr,
                    "total_games_after": tong_sau,
                    "rate_before": ty_le_tr,
                    "rate_after": ty_le_sau,
                    "delta_percentage_points": delta,
                    "status": trang_thai,
                })

        return pd.DataFrame(dong_ket_qua)

    @staticmethod
    def tong_hop_theo_loai_su_kien(bang_anh_huong: pd.DataFrame) -> pd.DataFrame:
        """Tong hop bien dong trung binh theo tung cap `(event_type, metric)` tren dong `ok`.

        Tham so:
            bang_anh_huong: bang ket qua tra ve tu `PhanTichPatch.phan_tich()`.

        Tra ve:
            Bang tom tat gom so dong tong, so dong `ok`, so dong khong dat,
            delta trung binh/trung vi (diem %), va ty le su kien tang (%).
        """
        cot_can = {"event_type", "metric", "delta_percentage_points", "status"}
        thieu = sorted(cot_can - set(bang_anh_huong.columns))
        if thieu:
            raise ThieuCotError(f"Bang anh huong patch thieu cot: {thieu}")

        if bang_anh_huong.empty:
            return pd.DataFrame(
                columns=[
                    "event_type",
                    "metric",
                    "so_dong_tong",
                    "so_dong_ok",
                    "so_dong_khong_dat",
                    "delta_trung_binh_pp",
                    "delta_trung_vi_pp",
                    "ty_le_tang_pct",
                ]
            )

        ket_qua: list[dict[str, object]] = []
        for (loai, chi_so), nhom in bang_anh_huong.groupby(
            ["event_type", "metric"], sort=True
        ):
            hop_le = nhom.loc[
                nhom["status"].eq("ok") & nhom["delta_percentage_points"].notna()
            ]
            delta = pd.to_numeric(hop_le["delta_percentage_points"], errors="coerce").dropna()
            so_ok = int(len(delta))
            ket_qua.append({
                "event_type": str(loai),
                "metric": str(chi_so),
                "so_dong_tong": int(len(nhom)),
                "so_dong_ok": so_ok,
                "so_dong_khong_dat": int(len(nhom) - so_ok),
                "delta_trung_binh_pp": float(delta.mean()) if so_ok > 0 else None,
                "delta_trung_vi_pp": float(delta.median()) if so_ok > 0 else None,
                "ty_le_tang_pct": float((delta > 0).mean() * 100.0) if so_ok > 0 else None,
            })

        return pd.DataFrame(ket_qua)


def phan_tich_anh_huong_patch(
    df: pd.DataFrame,
    events: pd.DataFrame,
    cau_hinh: QuanLyCauHinh,
) -> pd.DataFrame:
    """Tinh thay doi win/pick/ban cua tung tuong truoc va sau event patch.

    Moi ty le la pooled rate trong cac patch cua cua so cau hinh; `delta_percentage_points`
    tinh theo diem phan tram. Ket qua mo ta moi lien he truoc/sau, khong khang dinh nhan qua.

    Tham so:
        df: bang du lieu tran dau da lam sach.
        events: bang su kien patch gom `champion_name`, `event_patch`, `event_type`.
        cau_hinh: doi tuong cau hinh du an.

    Tra ve:
        Bang bien dong chi so theo tung cap `(su kien, metric)`.

    Ngoai le:
        BangRongError: khi `df`, `events` hoac danh sach su kien bat rong.
        ThieuCotError: khi thieu cot bat buoc.
        DuLieuKhongHopLeError: khi loai su kien khong hop le.
    """
    return PhanTichPatch(df, events, cau_hinh=cau_hinh).phan_tich()
