"""Diem vao duy nhat cua chuong trinh phan tich du lieu LoL Esports."""
from __future__ import annotations

import argparse
import json
import logging
import platform
import random
import sys
import time
from datetime import datetime
from pathlib import Path

import numpy as np
import pandas as pd

THU_MUC_GOC = Path(__file__).resolve().parent
THU_MUC_SRC = THU_MUC_GOC / "src"
if str(THU_MUC_SRC) not in sys.path:
    sys.path.insert(0, str(THU_MUC_SRC))

from oracles_elixir.bieu_do import VeBieuDo
from oracles_elixir.cau_hinh import QuanLyCauHinh
from oracles_elixir.lam_sach import LamSachDuLieu
from oracles_elixir.lop_co_so import KhongTimThayNguonError, LoiDuAn
from oracles_elixir.nap import BoNapDuLieu
from oracles_elixir.phan_tich import PhanTichDuLieu
from oracles_elixir.phan_tich_patch import PhanTichPatch, doc_su_kien_patch_kem_nguon

CAC_GIAI_DOAN = ("nap", "lam-sach", "phan-tich", "bieu-do", "tat-ca")
TEP_TRUNG_GIAN = "du_lieu_hop_nhat.csv"
TEP_DA_XU_LY = "du_lieu_sach.csv"
TEP_THONG_KE_LAM_SACH = "thong_ke_lam_sach.json"

nhat_ky = logging.getLogger("chay")


def tao_bo_phan_tich_tham_so() -> argparse.ArgumentParser:
    """Khoi tao bo phan tich tham so dong lenh cho chuong trinh.

    Tra ve:
        Doi tuong ArgumentParser voi hai tham so `--giai-doan` va `--cau-hinh`.
    """
    bo_doc = argparse.ArgumentParser(
        description="Chuong trinh phan tich du lieu thi dau LoL Esports 2026."
    )
    bo_doc.add_argument(
        "--giai-doan",
        choices=CAC_GIAI_DOAN,
        default="tat-ca",
        help="Giai doan can chay (nap, lam-sach, phan-tich, bieu-do, tat-ca).",
    )
    bo_doc.add_argument(
        "--cau-hinh",
        default="cau_hinh.yaml",
        help="Duong dan toi tep cau hinh YAML (mac dinh: cau_hinh.yaml).",
    )
    return bo_doc


def thiet_lap_nhat_ky(cau_hinh: QuanLyCauHinh, giai_doan: str) -> None:
    """Cau hinh ghi nhat ky vao tep theo thiet lap trong `cau_hinh.yaml`.

    Tham so:
        cau_hinh: doi tuong cau hinh da kiem tra hop le.
        giai_doan: ten giai doan duoc yeu cau chay.
    """
    tep_log = cau_hinh.duong_dan_du_an.nhat_ky
    tep_log.parent.mkdir(parents=True, exist_ok=True)
    che_do = "w" if giai_doan in ("tat-ca", "nap") else "a"

    muc_chu = str(cau_hinh.lay("logging", "level", "INFO")).upper()
    muc = getattr(logging, muc_chu, logging.INFO)

    goc_log = logging.getLogger()
    for bo_xu_ly in list(goc_log.handlers):
        goc_log.removeHandler(bo_xu_ly)
        bo_xu_ly.close()

    goc_log.setLevel(muc)
    bo_ghi_tep = logging.FileHandler(tep_log, mode=che_do, encoding="utf-8")
    bo_ghi_tep.setLevel(muc)
    bo_ghi_tep.setFormatter(
        logging.Formatter("%(asctime)s | %(levelname)s | %(name)s | %(message)s")
    )
    goc_log.addHandler(bo_ghi_tep)


def _duong_dan_tuong_doi(duong_dan: Path, goc: Path) -> str:
    """Chuyen duong dan ve dang tuong doi theo thu muc goc du an."""
    try:
        return duong_dan.resolve().relative_to(goc.resolve()).as_posix()
    except ValueError:
        return duong_dan.as_posix()


def _ghi_nhat_ky_giai_doan(
    ten_giai_doan: str,
    thoi_diem_bat_dau: str,
    so_dong_vao: int,
    so_dong_ra: int,
    so_dong_bi_loai: int,
    ly_do: str,
) -> None:
    """Ghi thong tin chuan cua mot giai doan vao nhat ky."""
    nhat_ky.info(
        "[%s] bat_dau=%s | so_dong_vao=%d | so_dong_ra=%d | so_dong_bi_loai=%d | ly_do=%s",
        ten_giai_doan,
        thoi_diem_bat_dau,
        so_dong_vao,
        so_dong_ra,
        so_dong_bi_loai,
        ly_do,
    )


def _doc_csv_trung_gian(tep: Path, cot_patch: str, giai_doan_truoc: str) -> pd.DataFrame:
    """Doc tep du lieu trung gian hoac da xu ly, bao loi ro ten tep neu chua ton tai."""
    if not tep.is_file():
        raise KhongTimThayNguonError(
            f"Khong tim thay tep {tep}; hay chay --giai-doan {giai_doan_truoc} truoc"
        )
    return pd.read_csv(tep, dtype={cot_patch: str}, low_memory=False)


def _thong_tin_nguon(cau_hinh: QuanLyCauHinh) -> list[dict[str, str]]:
    """Trich xuat danh sach nguon du lieu cho `tom_tat.json`."""
    nguon_raw = cau_hinh.lay("data_sources")
    danh_sach: list[dict[str, str]] = []
    if isinstance(nguon_raw, dict):
        for ten, mo_ta in nguon_raw.items():
            if not isinstance(mo_ta, dict):
                continue
            duong_dan = mo_ta.get("path") or mo_ta.get("directory") or ""
            danh_sach.append(
                {
                    "ten": str(ten),
                    "loai": str(mo_ta.get("format", "")),
                    "duong_dan": str(duong_dan),
                }
            )
    return danh_sach


def chay_nap(cau_hinh: QuanLyCauHinh) -> pd.DataFrame:
    """Thuc hien giai doan nap du lieu tho va ghi ra thu muc trung gian.

    Tham so:
        cau_hinh: doi tuong cau hinh du an.

    Tra ve:
        Bang du lieu sau khi nap va ghep cac nguon.

    Ngoai le:
        KhongTimThayNguonError: khi thieu tep hoac thu muc du lieu nguon.
    """
    thoi_diem = datetime.now().isoformat(timespec="seconds")
    dd = cau_hinh.duong_dan_du_an
    if not dd.du_lieu_tho.is_file():
        raise KhongTimThayNguonError(f"Khong tim thay tep du lieu tho: {dd.du_lieu_tho}")
    thu_muc_dd = dd.du_lieu_ngoai / "champion"
    if not thu_muc_dd.is_dir():
        raise KhongTimThayNguonError(f"Khong tim thay thu muc du lieu ngoai: {thu_muc_dd}")

    df_tho = BoNapDuLieu.tu_duong_dan(dd.du_lieu_tho.parent.parent).ghep()
    dd.trung_gian.mkdir(parents=True, exist_ok=True)
    tep_ra = dd.trung_gian / TEP_TRUNG_GIAN
    df_tho.to_csv(tep_ra, index=False, encoding="utf-8")

    so_dong = int(len(df_tho))
    _ghi_nhat_ky_giai_doan(
        "nap",
        thoi_diem,
        so_dong_vao=so_dong,
        so_dong_ra=so_dong,
        so_dong_bi_loai=0,
        ly_do="ghep trai hai nguon, khong loai dong",
    )
    print("[xong] nap")
    return df_tho


def chay_lam_sach(
    cau_hinh: QuanLyCauHinh,
    df_tho: pd.DataFrame | None = None,
) -> tuple[pd.DataFrame, dict[str, int], int]:
    """Thuc hien giai doan lam sach du lieu va ghi ra thu muc da xu ly.

    Tham so:
        cau_hinh: doi tuong cau hinh du an.
        df_tho: bang du lieu tho neu duoc truyen truc tiep tu giai doan truoc.

    Tra ve:
        Bo ba (bang da lam sach, thong ke lam sach, so dong tho ban dau).
    """
    thoi_diem = datetime.now().isoformat(timespec="seconds")
    dd = cau_hinh.duong_dan_du_an
    cot_patch = cau_hinh.cot("patch")

    if df_tho is None:
        df_tho = _doc_csv_trung_gian(dd.trung_gian / TEP_TRUNG_GIAN, cot_patch, "nap")

    bo_lam_sach = LamSachDuLieu(cau_hinh=cau_hinh)
    df_sach = bo_lam_sach.lam_sach(df_tho)
    thong_ke = bo_lam_sach.thong_ke(df_tho, df_sach)
    bao_cao = bo_lam_sach.bao_cao(df_tho, df_sach)

    dd.da_xu_ly.mkdir(parents=True, exist_ok=True)
    df_sach.to_csv(dd.da_xu_ly / TEP_DA_XU_LY, index=False, encoding="utf-8")

    thong_tin_sach = {
        "so_dong_tho": int(len(df_tho)),
        "so_dong_sach": int(len(df_sach)),
        "thong_ke_lam_sach": thong_ke,
        "chi_tiet_loi": bao_cao["chi_tiet_loi"],
    }
    (dd.da_xu_ly / TEP_THONG_KE_LAM_SACH).write_text(
        json.dumps(thong_tin_sach, indent=2, ensure_ascii=False),
        encoding="utf-8",
    )

    so_vao = int(len(df_tho))
    so_ra = int(len(df_sach))
    so_loai = max(0, so_vao - so_ra)
    so_khong_du = int(bao_cao.get("so_dong_khong_du_du_lieu", 0))
    _ghi_nhat_ky_giai_doan(
        "lam-sach",
        thoi_diem,
        so_dong_vao=so_vao,
        so_dong_ra=so_ra,
        so_dong_bi_loai=so_loai,
        ly_do=(
            f"loc partial={so_khong_du}, trung={thong_ke['ban_ghi_trung']}; "
            f"gia_tri_thieu={thong_ke['gia_tri_thieu']}, "
            f"kieu_sai={thong_ke['kieu_sai']}, chuan_hoa={thong_ke['danh_muc_chuan_hoa']}"
        ),
    )
    print("[xong] lam-sach")
    return df_sach, thong_ke, so_vao


def chay_phan_tich(
    cau_hinh: QuanLyCauHinh,
    df_sach: pd.DataFrame | None = None,
    thong_ke: dict[str, int] | None = None,
    so_dong_tho: int | None = None,
    bat_dau_chuong_trinh: float | None = None,
) -> dict[str, object]:
    """Thuc hien giai doan phan tich, xuat bang ket qua va ghi `tom_tat.json`.

    Tham so:
        cau_hinh: doi tuong cau hinh du an.
        df_sach: bang du lieu da lam sach neu duoc truyen truc tiep.
        thong_ke: tu dien thong ke lam sach neu da tinh truoc.
        so_dong_tho: so dong tho ban dau truoc khi lam sach.
        bat_dau_chuong_trinh: moc thoi gian perf_counter khi bat dau chay.

    Tra ve:
        Tu dien ket qua tra loi cau hoi phan tich.
    """
    thoi_diem = datetime.now().isoformat(timespec="seconds")
    dd = cau_hinh.duong_dan_du_an
    cot_patch = cau_hinh.cot("patch")

    if df_sach is None:
        df_sach = _doc_csv_trung_gian(dd.da_xu_ly / TEP_DA_XU_LY, cot_patch, "lam-sach")

    tep_thong_ke = dd.da_xu_ly / TEP_THONG_KE_LAM_SACH
    if (thong_ke is None or so_dong_tho is None) and tep_thong_ke.is_file():
        du_lieu_tk = json.loads(tep_thong_ke.read_text(encoding="utf-8"))
        if thong_ke is None:
            thong_ke = du_lieu_tk.get("thong_ke_lam_sach")
        if so_dong_tho is None:
            so_dong_tho = du_lieu_tk.get("so_dong_tho")

    if thong_ke is None:
        thong_ke = {
            "gia_tri_thieu": 0,
            "ban_ghi_trung": 0,
            "kieu_sai": 0,
            "danh_muc_chuan_hoa": 0,
        }
    if so_dong_tho is None:
        so_dong_tho = int(len(df_sach))

    bo_phan_tich = PhanTichDuLieu(df_sach, cau_hinh=cau_hinh)
    bang_chon_cam = bo_phan_tich.tong_hop(["champion_class"])
    bang_thang = bo_phan_tich.tong_hop(["champion_class", cau_hinh.cot("position")])
    bang_lech_giai = bo_phan_tich.tong_hop([cau_hinh.cot("league")])
    bang_lech_tran = bo_phan_tich.tong_hop([cau_hinh.cot("match_id")])
    ket_qua = bo_phan_tich.tra_loi_cau_hoi()
    bang_anh_huong: pd.DataFrame | None = None
    bang_doi_chung: pd.DataFrame | None = None
    nguon_su_kien = ""
    so_su_kien_patch = 0
    if cau_hinh.bat_phan_tich_patch:
        su_kien, nguon_su_kien = doc_su_kien_patch_kem_nguon(cau_hinh)
        bo_patch = PhanTichPatch(df_sach, su_kien, cau_hinh=cau_hinh)
        so_su_kien_patch = len(bo_patch)
        bang_anh_huong = bo_patch.phan_tich()
        bang_doi_chung = bo_patch.phan_tich_doi_chung()

    dd.bang.mkdir(parents=True, exist_ok=True)
    cac_bang = (
        (dd.bang / "b1_ty_le_chon_cam_theo_lop.csv", bang_chon_cam),
        (dd.bang / "b2_ty_le_thang_theo_lop_vi_tri.csv", bang_thang),
        (dd.bang / "b3_do_lech_co_cau_giai.csv", bang_lech_giai),
        (dd.bang / "b4_do_lech_co_cau_tran.csv", bang_lech_tran),
    )
    if bang_anh_huong is not None:
        cac_bang = (*cac_bang, (dd.bang / "b5_anh_huong_buff_nerf.csv", bang_anh_huong))
    if bang_doi_chung is not None and not bang_doi_chung.empty:
        cac_bang = (*cac_bang, (dd.bang / "b6_doi_chung_khong_doi.csv", bang_doi_chung))
    ds_duong_dan_bang: list[str] = []
    for tep_bang, bang in cac_bang:
        bang.to_csv(tep_bang, index=False, encoding="utf-8")
        ds_duong_dan_bang.append(_duong_dan_tuong_doi(tep_bang, cau_hinh.goc_du_an))

    ds_hinh_cu: list[str] = []
    if dd.tom_tat.is_file():
        try:
            tom_tat_cu = json.loads(dd.tom_tat.read_text(encoding="utf-8"))
            if isinstance(tom_tat_cu.get("hinh"), list):
                ds_hinh_cu = [str(p) for p in tom_tat_cu["hinh"]]
        except (OSError, json.JSONDecodeError):
            ds_hinh_cu = []

    thoi_gian_chay = (
        round(time.perf_counter() - bat_dau_chuong_trinh, 2)
        if bat_dau_chuong_trinh is not None
        else 0.0
    )

    tom_tat = {
        "nhom": str(cau_hinh.lay("project", "group", "")),
        "thanh_vien": list(cau_hinh.lay("project", "members", [])),
        "cau_hoi": str(
            cau_hinh.lay("project", "question", cau_hinh.lay("project", "description", ""))
        ),
        "nguon_du_lieu": _thong_tin_nguon(cau_hinh),
        "so_dong_tho": int(so_dong_tho),
        "so_dong_sach": int(len(df_sach)),
        "thong_ke_lam_sach": thong_ke,
        "ket_qua": ket_qua,
        "hinh": ds_hinh_cu,
        "bang": ds_duong_dan_bang,
        "seed": cau_hinh.seed,
        "phien_ban_python": platform.python_version(),
        "thoi_gian_chay_giay": thoi_gian_chay,
    }
    if bang_anh_huong is not None:
        def _dong_tom_tat(bang_tt: pd.DataFrame) -> dict[str, dict[str, object]]:
            ket_qua_tt: dict[str, dict[str, object]] = {}
            for dong in bang_tt.itertuples(index=False):
                khoa = f"{dong.event_type}_{dong.metric}"
                ket_qua_tt[khoa] = {
                    "so_dong_ok": int(dong.so_dong_ok),
                    "so_dong_khong_dat": int(dong.so_dong_khong_dat),
                    "rate_before_tb": (
                        round(float(dong.rate_before_tb), 2)
                        if pd.notna(dong.rate_before_tb)
                        else None
                    ),
                    "rate_after_tb": (
                        round(float(dong.rate_after_tb), 2)
                        if pd.notna(dong.rate_after_tb)
                        else None
                    ),
                    "delta_trung_binh_pp": (
                        round(float(dong.delta_trung_binh_pp), 2)
                        if pd.notna(dong.delta_trung_binh_pp)
                        else None
                    ),
                    "delta_trung_vi_pp": (
                        round(float(dong.delta_trung_vi_pp), 2)
                        if pd.notna(dong.delta_trung_vi_pp)
                        else None
                    ),
                    "ci95_thap_pp": (
                        round(float(dong.ci95_thap_pp), 2)
                        if pd.notna(dong.ci95_thap_pp)
                        else None
                    ),
                    "ci95_cao_pp": (
                        round(float(dong.ci95_cao_pp), 2)
                        if pd.notna(dong.ci95_cao_pp)
                        else None
                    ),
                    "ty_le_tang_pct": (
                        round(float(dong.ty_le_tang_pct), 2)
                        if pd.notna(dong.ty_le_tang_pct)
                        else None
                    ),
                }
            return ket_qua_tt

        trang_thai = bang_anh_huong["status"].value_counts().to_dict()
        bang_tom_tat_loai = PhanTichPatch.tong_hop_theo_loai_su_kien(
            bang_anh_huong,
            bang_doi_chung=bang_doi_chung,
            seed=cau_hinh.seed,
        )
        bang_cung_tap = PhanTichPatch.tong_hop_theo_loai_su_kien(
            bang_anh_huong,
            bang_doi_chung=bang_doi_chung,
            seed=cau_hinh.seed,
            chi_cung_tap_win_rate=True,
        )
        bang_hoi_quy = PhanTichPatch.kiem_tra_hoi_quy_trung_binh(
            bang_anh_huong,
            bang_doi_chung=bang_doi_chung,
        )
        hoi_quy_dict = {
            f"{d.event_type}_{'duoi50' if d.nhom_win_truoc == '< 50%' else 'tren50'}": {
                "so_dong": int(d.so_dong),
                "win_truoc_tb": round(float(d.win_truoc_tb), 2),
                "delta_tb_pp": round(float(d.delta_tb_pp), 2),
                "delta_trung_vi_pp": round(float(d.delta_trung_vi_pp), 2),
            }
            for d in bang_hoi_quy.itertuples(index=False)
        }
        duong_dan_sk = (
            _duong_dan_tuong_doi(cau_hinh.duong_dan_su_kien_patch, cau_hinh.goc_du_an)
            if nguon_su_kien == "csv"
            else _duong_dan_tuong_doi(
                cau_hinh.duong_dan_du_an.du_lieu_ngoai / "champion",
                cau_hinh.goc_du_an,
            )
        )
        dien_giai = (
            "So sanh truoc/sau theo patch mang tinh mo ta, khong khang dinh quan he nhan qua. "
            "Su kien lay tu CSV patch notes chinh thuc Riot Games (bo qua 16.01 do thay doi "
            "he thong toan game); pick/ban rate tinh theo so tran co tuong / tong so tran; "
            "kem nhom doi chung unchanged va khoang tin cay 95% bootstrap."
            if nguon_su_kien == "csv" and cau_hinh.mau_so_pick_ban == "games"
            else "So sanh truoc/sau mang tinh mo ta; du lieu du phong tu Data Dragon chi phan "
            "anh base stats va khong bao phu thay doi ky nang."
        )
        tom_tat["phan_tich_buff_nerf"] = {
            "tep_bang": _duong_dan_tuong_doi(
                dd.bang / "b5_anh_huong_buff_nerf.csv", cau_hinh.goc_du_an
            ),
            "tep_doi_chung": _duong_dan_tuong_doi(
                dd.bang / "b6_doi_chung_khong_doi.csv", cau_hinh.goc_du_an
            ),
            "nguon_su_kien": nguon_su_kien,
            "duong_dan_nguon_su_kien": duong_dan_sk,
            "mau_so_pick_ban": cau_hinh.mau_so_pick_ban,
            "nguong_van": cau_hinh.nguong_van_patch,
            "so_su_kien": int(so_su_kien_patch),
            "so_dong": int(len(bang_anh_huong)),
            "trang_thai": {str(k): int(v) for k, v in trang_thai.items()},
            "tong_hop_theo_loai": _dong_tom_tat(bang_tom_tat_loai),
            "tong_hop_cung_tap_win_rate": _dong_tom_tat(bang_cung_tap),
            "hoi_quy_ve_trung_binh": hoi_quy_dict,
            "dien_giai": dien_giai,
        }
    dd.tom_tat.parent.mkdir(parents=True, exist_ok=True)
    dd.tom_tat.write_text(json.dumps(tom_tat, indent=2, ensure_ascii=False), encoding="utf-8")

    so_dong = int(len(df_sach))
    ly_do_pt = "tong hop chi so theo lop tuong, vi tri, giai dau va tran dau"
    if bang_anh_huong is not None:
        ly_do_pt += f"; buff/nerf nguon={nguon_su_kien}, so_su_kien={so_su_kien_patch}"
    _ghi_nhat_ky_giai_doan(
        "phan-tich",
        thoi_diem,
        so_dong_vao=so_dong,
        so_dong_ra=so_dong,
        so_dong_bi_loai=0,
        ly_do=ly_do_pt,
    )
    print("[xong] phan-tich")
    return ket_qua


def chay_bieu_do(
    cau_hinh: QuanLyCauHinh,
    df_sach: pd.DataFrame | None = None,
    bat_dau_chuong_trinh: float | None = None,
) -> list[Path]:
    """Thuc hien giai doan ve bieu do va cap nhat danh sach hinh trong `tom_tat.json`.

    Tham so:
        cau_hinh: doi tuong cau hinh du an.
        df_sach: bang du lieu da lam sach neu duoc truyen truc tiep.
        bat_dau_chuong_trinh: moc thoi gian perf_counter khi bat dau chay.

    Tra ve:
        Danh sach duong dan cac tep bieu do `.png` da xuat.
    """
    thoi_diem = datetime.now().isoformat(timespec="seconds")
    dd = cau_hinh.duong_dan_du_an
    cot_patch = cau_hinh.cot("patch")

    if df_sach is None:
        df_sach = _doc_csv_trung_gian(dd.da_xu_ly / TEP_DA_XU_LY, cot_patch, "lam-sach")

    bang_anh_huong: pd.DataFrame | None = None
    bang_doi_chung: pd.DataFrame | None = None
    tep_b5 = dd.bang / "b5_anh_huong_buff_nerf.csv"
    tep_b6 = dd.bang / "b6_doi_chung_khong_doi.csv"
    if cau_hinh.bat_phan_tich_patch and tep_b5.is_file():
        bang_anh_huong = pd.read_csv(
            tep_b5,
            dtype={"event_patch": str, "patches_before": str, "patches_after": str},
        )
    if cau_hinh.bat_phan_tich_patch and tep_b6.is_file():
        bang_doi_chung = pd.read_csv(
            tep_b6,
            dtype={"event_patch": str, "patches_before": str, "patches_after": str},
        )

    dd.hinh.mkdir(parents=True, exist_ok=True)
    cac_hinh = VeBieuDo(
        df_sach,
        cau_hinh=cau_hinh,
        bang_anh_huong=bang_anh_huong,
        bang_doi_chung=bang_doi_chung,
    ).ve_tat_ca(dd.hinh)
    ds_hinh = [_duong_dan_tuong_doi(Path(h), cau_hinh.goc_du_an) for h in cac_hinh]

    if dd.tom_tat.is_file():
        tom_tat = json.loads(dd.tom_tat.read_text(encoding="utf-8"))
        tom_tat["hinh"] = ds_hinh
        if bat_dau_chuong_trinh is not None:
            tom_tat["thoi_gian_chay_giay"] = round(
                time.perf_counter() - bat_dau_chuong_trinh, 2
            )
        dd.tom_tat.write_text(
            json.dumps(tom_tat, indent=2, ensure_ascii=False),
            encoding="utf-8",
        )

    _ghi_nhat_ky_giai_doan(
        "bieu-do",
        thoi_diem,
        so_dong_vao=int(len(df_sach)),
        so_dong_ra=len(cac_hinh),
        so_dong_bi_loai=0,
        ly_do="xuat cac tep bieu do png",
    )
    print("[xong] bieu-do")
    return cac_hinh


def thuc_thi(giai_doan: str, duong_dan_cau_hinh: str | Path) -> None:
    """Dieu phoi thuc thi giai doan duoc chi dinh theo cau hinh.

    Tham so:
        giai_doan: mot trong cac gia tri `nap`, `lam-sach`, `phan-tich`, `bieu-do`, `tat-ca`.
        duong_dan_cau_hinh: duong dan toi tep `cau_hinh.yaml`.
    """
    bat_dau = time.perf_counter()
    cau_hinh = QuanLyCauHinh(duong_dan_cau_hinh)
    thiet_lap_nhat_ky(cau_hinh, giai_doan)
    random.seed(cau_hinh.seed)
    np.random.seed(cau_hinh.seed)

    if giai_doan == "nap":
        chay_nap(cau_hinh)
    elif giai_doan == "lam-sach":
        chay_lam_sach(cau_hinh)
    elif giai_doan == "phan-tich":
        chay_phan_tich(cau_hinh, bat_dau_chuong_trinh=bat_dau)
    elif giai_doan == "bieu-do":
        chay_bieu_do(cau_hinh, bat_dau_chuong_trinh=bat_dau)
    elif giai_doan == "tat-ca":
        df_tho = chay_nap(cau_hinh)
        df_sach, thong_ke, so_dong_tho = chay_lam_sach(cau_hinh, df_tho=df_tho)
        chay_phan_tich(
            cau_hinh,
            df_sach=df_sach,
            thong_ke=thong_ke,
            so_dong_tho=so_dong_tho,
            bat_dau_chuong_trinh=bat_dau,
        )
        chay_bieu_do(cau_hinh, df_sach=df_sach, bat_dau_chuong_trinh=bat_dau)


def _xu_ly_loi(giai_doan: str, duong_dan_cau_hinh: str, exc: Exception) -> int:
    """Ghi nhat ky loi va in thong bao gon khong kem truy vet."""
    chi_tiet = str(exc).strip() or type(exc).__name__
    if logging.getLogger().handlers:
        nhat_ky.error("Loi o giai doan '%s' (%s): %s", giai_doan, duong_dan_cau_hinh, chi_tiet)
    print(
        f"[loi] giai doan '{giai_doan}' (cau hinh: {duong_dan_cau_hinh}): {chi_tiet}",
        file=sys.stderr,
    )
    return 1


def main(argv: list[str] | None = None) -> int:
    """Diem vao dong lenh cua chuong trinh.

    Tham so:
        argv: danh sach tham so tuy chon phuc vu kiem thu.

    Tra ve:
        Ma thoat `0` khi thanh cong, khac `0` khi co loi.
    """
    bo_doc = tao_bo_phan_tich_tham_so()
    tham_so = bo_doc.parse_args(argv)
    try:
        thuc_thi(tham_so.giai_doan, tham_so.cau_hinh)
        return 0
    except LoiDuAn as exc:
        return _xu_ly_loi(tham_so.giai_doan, tham_so.cau_hinh, exc)
    except Exception as exc:
        return _xu_ly_loi(tham_so.giai_doan, tham_so.cau_hinh, exc)


if __name__ == "__main__":
    raise SystemExit(main())
