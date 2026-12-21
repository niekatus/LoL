"""Phan tich bien dong win/pick/ban cua tuong quanh cac patch co su kien buff/nerf."""
from __future__ import annotations

import json
import logging
from pathlib import Path
from typing import Any

import numpy as np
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

    def phan_tich_doi_chung(self) -> pd.DataFrame:
        """Tao nhom doi chung `unchanged` gom cac tuong khong co su kien tai tung event patch.

        Cua so truoc/sau, mau so `games`/`slots` va nguong `min_games` giong het
        `phan_tich()` de co the doi chieu truc tiep voi `buff`, `nerf`, `adjustment`.

        Tra ve:
            Bang dong doi chung co cung luoc do cot voi `phan_tich()` va
            `event_type == 'unchanged'`.
        """
        cfg = self._cau_hinh.lay("adjust_impact")
        so_patch_truoc = int(cfg["comparison"]["patches_before"])
        so_patch_sau = int(cfg["comparison"]["patches_after"])
        nguong = self.nguong_van
        cac_chi_so = list(cfg["tracked_metrics"])

        cot_tran = self._cau_hinh.cot("match_id")
        cot_tuong = self._cau_hinh.cot("champion_name")

        picks, bans = self._tach_pick_ban()
        thu_tu_patch = sorted(set(picks["_patch"].dropna()), key=_thu_tu_patch)
        cap_co_su_kien = set(zip(self._events["champion_name"], self._events["event_patch"]))
        cac_patch_sk = sorted(
            set(self._events["event_patch"]) & set(thu_tu_patch),
            key=_thu_tu_patch,
        )
        tat_ca_tuong = sorted(set(picks[cot_tuong].dropna()) | set(bans[cot_tuong].dropna()))

        # Tien tinh so lieu theo (patch, champion) de tranh loc lai nhieu lan.
        tong_tran_patch = picks.groupby("_patch")[cot_tran].nunique().to_dict()
        tong_slot_pick = picks.groupby("_patch").size().to_dict()
        tong_slot_ban = bans.groupby("_patch").size().to_dict() if not bans.empty else {}

        pick_hop_le = picks.loc[picks["_result"].isin([0, 1])]
        so_pick_tran = picks.groupby(["_patch", cot_tuong])[cot_tran].nunique().to_dict()
        so_pick_slot = picks.groupby(["_patch", cot_tuong]).size().to_dict()
        so_win_tran = pick_hop_le.groupby(["_patch", cot_tuong])[cot_tran].nunique().to_dict()
        tong_win = pick_hop_le.groupby(["_patch", cot_tuong])["_result"].sum().to_dict()
        so_ban_tran = (
            bans.groupby(["_patch", cot_tuong])[cot_tran].nunique().to_dict()
            if not bans.empty
            else {}
        )
        so_ban_slot = (
            bans.groupby(["_patch", cot_tuong]).size().to_dict()
            if not bans.empty
            else {}
        )

        # Voi cua so 1 patch, dem chinh xac; voi nhieu patch, dung tong gameid duy nhat.
        def _dem_cua_so(
            patches: list[str], champion: str, chi_so: str
        ) -> tuple[float | None, int, int, int]:
            if len(patches) == 1:
                p = patches[0]
                tong_tran = int(tong_tran_patch.get(p, 0))
                if chi_so == "win_rate":
                    n_w = int(so_win_tran.get((p, champion), 0))
                    w_sum = float(tong_win.get((p, champion), 0.0))
                    return (w_sum / n_w * 100.0 if n_w > 0 else None), n_w, n_w, tong_tran
                if chi_so == "pick_rate":
                    n_ch = int(so_pick_tran.get((p, champion), 0))
                    if self.mau_so_pick_ban == "games":
                        return (
                            (n_ch / tong_tran * 100.0 if tong_tran > 0 else None),
                            tong_tran,
                            n_ch,
                            tong_tran,
                        )
                    s_ch = int(so_pick_slot.get((p, champion), 0))
                    s_all = int(tong_slot_pick.get(p, 0))
                    return (
                        (s_ch / s_all * 100.0 if s_all > 0 else None),
                        tong_tran,
                        n_ch,
                        tong_tran,
                    )
                n_b = int(so_ban_tran.get((p, champion), 0))
                if self.mau_so_pick_ban == "games":
                    return (
                        (n_b / tong_tran * 100.0 if tong_tran > 0 else None),
                        tong_tran,
                        n_b,
                        tong_tran,
                    )
                s_b = int(so_ban_slot.get((p, champion), 0))
                s_ball = int(tong_slot_ban.get(p, 0))
                return (
                    (s_b / s_ball * 100.0 if s_ball > 0 else None),
                    tong_tran,
                    n_b,
                    tong_tran,
                )
            return self._tinh_metric_cua_so(picks, bans, patches, champion, chi_so)

        dong_ra: list[dict[str, object]] = []
        for ep in cac_patch_sk:
            idx = thu_tu_patch.index(ep)
            cua_so_truoc = thu_tu_patch[max(0, idx - so_patch_truoc):idx]
            cua_so_sau = thu_tu_patch[idx:idx + so_patch_sau]
            if len(cua_so_truoc) != so_patch_truoc or len(cua_so_sau) != so_patch_sau:
                continue
            for champion in tat_ca_tuong:
                if (champion, ep) in cap_co_su_kien:
                    continue
                for chi_so in cac_chi_so:
                    r_tr, n_tr, ch_tr, t_tr = _dem_cua_so(cua_so_truoc, champion, chi_so)
                    r_sau, n_sau, ch_sau, t_sau = _dem_cua_so(cua_so_sau, champion, chi_so)
                    if r_tr is None or r_sau is None:
                        trang_thai = "metric_without_data"
                    elif min(n_tr, n_sau) < nguong:
                        trang_thai = "below_min_games"
                    else:
                        trang_thai = "ok"
                    dong_ra.append({
                        "champion_name": champion,
                        "event_patch": ep,
                        "event_type": "unchanged",
                        "metric": chi_so,
                        "denominator_mode": self.mau_so_pick_ban,
                        "patches_before": ",".join(cua_so_truoc),
                        "patches_after": ",".join(cua_so_sau),
                        "games_before": n_tr,
                        "games_after": n_sau,
                        "champ_games_before": ch_tr,
                        "champ_games_after": ch_sau,
                        "total_games_before": t_tr,
                        "total_games_after": t_sau,
                        "rate_before": r_tr,
                        "rate_after": r_sau,
                        "delta_percentage_points": (
                            r_sau - r_tr if r_tr is not None and r_sau is not None else None
                        ),
                        "status": trang_thai,
                    })
        return pd.DataFrame(dong_ra)

    @staticmethod
    def _khoang_tin_cay_bootstrap(
        gia_tri: np.ndarray,
        seed: int = 420,
        so_mau_lap: int = 2000,
    ) -> tuple[float | None, float | None]:
        """Tinh khoang tin cay 95% bootstrap cho trung binh mau mot cach tat dinh."""
        n = len(gia_tri)
        if n == 0:
            return None, None
        if n == 1:
            v = float(gia_tri[0])
            return v, v
        bo_sinh = np.random.default_rng(seed)
        mau = bo_sinh.choice(gia_tri, size=(so_mau_lap, n), replace=True).mean(axis=1)
        thap, cao = np.quantile(mau, [0.025, 0.975])
        return float(thap), float(cao)

    @classmethod
    def tong_hop_theo_loai_su_kien(
        cls,
        bang_anh_huong: pd.DataFrame,
        bang_doi_chung: pd.DataFrame | None = None,
        seed: int = 420,
        so_mau_lap: int = 2000,
        chi_cung_tap_win_rate: bool = False,
    ) -> pd.DataFrame:
        """Tong hop bien dong va CI 95% theo tung cap `(event_type, metric)` tren dong `ok`.

        Tham so:
            bang_anh_huong: bang ket qua tra ve tu `PhanTichPatch.phan_tich()`.
            bang_doi_chung: bang nhom `unchanged` tuy chon de doi chieu.
            seed: hat giong co dinh cho bootstrap CI 95%.
            so_mau_lap: so lan lay mau lap bootstrap.
            chi_cung_tap_win_rate: neu `True`, chi giu cac su kien co `win_rate` o trang thai `ok`.

        Tra ve:
            Bang tom tat gom so dong, rate truoc/sau trung binh, delta trung binh/trung vi,
            phan vi Q1/Q3, khoang tin cay 95% bootstrap va ty le su kien tang (%).
        """
        cot_can = {"event_type", "metric", "delta_percentage_points", "status"}
        thieu = sorted(cot_can - set(bang_anh_huong.columns))
        if thieu:
            raise ThieuCotError(f"Bang anh huong patch thieu cot: {thieu}")

        cac_bang = [bang_anh_huong]
        if bang_doi_chung is not None and not bang_doi_chung.empty:
            cac_bang.append(bang_doi_chung)
        gop = pd.concat(cac_bang, ignore_index=True)

        cot_ra = [
            "event_type",
            "metric",
            "so_dong_tong",
            "so_dong_ok",
            "so_dong_khong_dat",
            "rate_before_tb",
            "rate_after_tb",
            "delta_trung_binh_pp",
            "delta_trung_vi_pp",
            "iqr_25_pp",
            "iqr_75_pp",
            "ci95_thap_pp",
            "ci95_cao_pp",
            "ty_le_tang_pct",
        ]
        if gop.empty:
            return pd.DataFrame(columns=cot_ra)

        if chi_cung_tap_win_rate and {"champion_name", "event_patch"}.issubset(gop.columns):
            khoa_ok = set(
                gop.loc[
                    gop["metric"].eq("win_rate") & gop["status"].eq("ok"),
                    ["champion_name", "event_patch", "event_type"],
                ].itertuples(index=False, name=None)
            )
            giu = [
                tuple(x) in khoa_ok
                for x in gop[["champion_name", "event_patch", "event_type"]].itertuples(
                    index=False, name=None
                )
            ]
            gop = gop.loc[giu].copy()
            if gop.empty:
                return pd.DataFrame(columns=cot_ra)

        ket_qua: list[dict[str, object]] = []
        for idx, ((loai, chi_so), nhom) in enumerate(
            gop.groupby(["event_type", "metric"], sort=True)
        ):
            hop_le = nhom.loc[
                nhom["status"].eq("ok") & nhom["delta_percentage_points"].notna()
            ]
            delta = pd.to_numeric(hop_le["delta_percentage_points"], errors="coerce").dropna()
            mang = delta.to_numpy(dtype=float)
            so_ok = int(len(mang))
            ci_thap, ci_cao = cls._khoang_tin_cay_bootstrap(
                mang, seed=seed + idx, so_mau_lap=so_mau_lap
            )
            r_tr = (
                pd.to_numeric(hop_le["rate_before"], errors="coerce").mean()
                if "rate_before" in hop_le.columns and so_ok > 0
                else None
            )
            r_sau = (
                pd.to_numeric(hop_le["rate_after"], errors="coerce").mean()
                if "rate_after" in hop_le.columns and so_ok > 0
                else None
            )
            ket_qua.append({
                "event_type": str(loai),
                "metric": str(chi_so),
                "so_dong_tong": int(len(nhom)),
                "so_dong_ok": so_ok,
                "so_dong_khong_dat": int(len(nhom) - so_ok),
                "rate_before_tb": float(r_tr) if r_tr is not None and pd.notna(r_tr) else None,
                "rate_after_tb": float(r_sau) if r_sau is not None and pd.notna(r_sau) else None,
                "delta_trung_binh_pp": float(np.mean(mang)) if so_ok > 0 else None,
                "delta_trung_vi_pp": float(np.median(mang)) if so_ok > 0 else None,
                "iqr_25_pp": float(np.quantile(mang, 0.25)) if so_ok > 0 else None,
                "iqr_75_pp": float(np.quantile(mang, 0.75)) if so_ok > 0 else None,
                "ci95_thap_pp": ci_thap,
                "ci95_cao_pp": ci_cao,
                "ty_le_tang_pct": float(np.mean(mang > 0) * 100.0) if so_ok > 0 else None,
            })

        return pd.DataFrame(ket_qua, columns=cot_ra)

    @staticmethod
    def kiem_tra_hoi_quy_trung_binh(
        bang_anh_huong: pd.DataFrame,
        bang_doi_chung: pd.DataFrame | None = None,
    ) -> pd.DataFrame:
        """Tach cac dong win_rate `ok` theo nguong `rate_before < 50%` va `>= 50%`.

        Tham so:
            bang_anh_huong: bang B5 tu `PhanTichPatch.phan_tich()`.
            bang_doi_chung: bang doi chung `unchanged` tuy chon.

        Tra ve:
            Bang mo ta hien tuong hoi quy ve trung binh cho tung nhom su kien.
        """
        cac_bang = [bang_anh_huong]
        if bang_doi_chung is not None and not bang_doi_chung.empty:
            cac_bang.append(bang_doi_chung)
        gop = pd.concat(cac_bang, ignore_index=True)
        wr = gop.loc[
            gop["metric"].eq("win_rate")
            & gop["status"].eq("ok")
            & gop["rate_before"].notna()
            & gop["delta_percentage_points"].notna()
        ].copy()
        if wr.empty:
            return pd.DataFrame(
                columns=[
                    "event_type",
                    "nhom_win_truoc",
                    "so_dong",
                    "win_truoc_tb",
                    "delta_tb_pp",
                    "delta_trung_vi_pp",
                ]
            )
        wr["nhom_win_truoc"] = np.where(
            pd.to_numeric(wr["rate_before"]) < 50.0,
            "< 50%",
            ">= 50%",
        )
        ket_qua: list[dict[str, object]] = []
        for (loai, nhom_wr), sub in wr.groupby(["event_type", "nhom_win_truoc"], sort=True):
            ket_qua.append({
                "event_type": str(loai),
                "nhom_win_truoc": str(nhom_wr),
                "so_dong": int(len(sub)),
                "win_truoc_tb": float(pd.to_numeric(sub["rate_before"]).mean()),
                "delta_tb_pp": float(pd.to_numeric(sub["delta_percentage_points"]).mean()),
                "delta_trung_vi_pp": float(pd.to_numeric(sub["delta_percentage_points"]).median()),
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
