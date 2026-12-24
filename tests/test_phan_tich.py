"""Kiem thu module phan tich: PhanTichDuLieu, tong_hop va tra_loi_cau_hoi."""
from __future__ import annotations

import json
import sys
from pathlib import Path

import pandas as pd
import pytest
import yaml

THU_MUC_GOC = Path(__file__).resolve().parents[1]
THU_MUC_SRC = THU_MUC_GOC / "src"
if str(THU_MUC_SRC) not in sys.path:
    sys.path.insert(0, str(THU_MUC_SRC))

from oracles_elixir.cau_hinh import QuanLyCauHinh
from oracles_elixir.lam_sach import lam_sach
from oracles_elixir.lop_co_so import (
    BangRongError,
    CauHinhError,
    CotToanThieuError,
    ThieuCotError,
)
from oracles_elixir.phan_tich import PhanTichDuLieu, tong_hop, tra_loi_cau_hoi

TEP_MAU = Path(__file__).resolve().parent / "du_lieu_mau" / "raw" / "tran_mau.csv"


def _doc_du_lieu_mau() -> pd.DataFrame:
    return pd.read_csv(TEP_MAU, dtype={"patch": str})


def _tao_cau_hinh_tam(
    thu_muc: Path,
    nguong_van_lech: int = 1,
    nguong_van_vi_tri: int = 1,
) -> QuanLyCauHinh:
    thu_muc.mkdir(parents=True, exist_ok=True)
    noi_dung = yaml.safe_load((THU_MUC_GOC / "cau_hinh.yaml").read_text(encoding="utf-8"))
    noi_dung["paths"]["external_data"] = "external/datadragon/"
    noi_dung["data_sources"]["data_dragon"]["directory"] = "external/datadragon/"
    noi_dung["analysis"]["pick_composition_deviation"]["min_games"] = nguong_van_lech
    noi_dung["analysis"]["win_rate_by_position"]["min_games"] = nguong_van_vi_tri
    tep = thu_muc / "cau_hinh.yaml"
    tep.write_text(yaml.safe_dump(noi_dung, sort_keys=False), encoding="utf-8")
    return QuanLyCauHinh(tep)


def test_tong_hop_ty_le_chon_cam_theo_lop(tmp_path: Path) -> None:
    df = _doc_du_lieu_mau()
    cau_hinh = _tao_cau_hinh_tam(tmp_path)
    phan_tich = PhanTichDuLieu(df, cau_hinh=cau_hinh)

    ket_qua = phan_tich.tong_hop(["champion_class"]).set_index("champion_class")

    assert ket_qua.loc["Fighter", "so_luot_chon"] == 3
    assert ket_qua.loc["Fighter", "ty_le_chon"] == pytest.approx(37.5)
    assert ket_qua.loc["Fighter", "so_luot_cam"] == 3
    assert ket_qua.loc["Fighter", "ty_le_cam"] == pytest.approx(3 / 9 * 100)

    assert ket_qua.loc["Mage", "so_luot_chon"] == 3
    assert ket_qua.loc["Assassin", "so_luot_chon"] == 3
    assert ket_qua.loc["Support", "so_luot_chon"] == 1
    assert ket_qua.loc["Support", "ty_le_chon"] == pytest.approx(12.5)
    assert ket_qua.loc["Support", "so_luot_cam"] == 2
    assert ket_qua.loc["Support", "ty_le_cam"] == pytest.approx(2 / 9 * 100)


def test_tong_hop_ty_le_thang_theo_lop_va_vi_tri(tmp_path: Path) -> None:
    df = _doc_du_lieu_mau()
    cau_hinh = _tao_cau_hinh_tam(tmp_path, nguong_van_vi_tri=2)
    ket_qua = PhanTichDuLieu(df, cau_hinh=cau_hinh).tong_hop(
        ["champion_class", "position"]
    )
    chi_so = ket_qua.set_index(["champion_class", "position"])

    assert chi_so.loc[("Fighter", "top"), "so_van"] == 3
    assert chi_so.loc[("Fighter", "top"), "so_tran_thang"] == 2
    assert chi_so.loc[("Fighter", "top"), "ty_le_thang"] == pytest.approx(2 / 3 * 100)
    assert bool(chi_so.loc[("Fighter", "top"), "dat_nguong"]) is True

    assert chi_so.loc[("Support", "sup"), "so_van"] == 1
    assert chi_so.loc[("Support", "sup"), "ty_le_thang"] == pytest.approx(0.0)
    assert bool(chi_so.loc[("Support", "sup"), "dat_nguong"]) is False


def test_tong_hop_do_lech_theo_giai_va_nhom_tuy_chon(tmp_path: Path) -> None:
    df = _doc_du_lieu_mau()
    cau_hinh = _tao_cau_hinh_tam(tmp_path, nguong_van_lech=2)
    phan_tich = PhanTichDuLieu(df, cau_hinh=cau_hinh)

    theo_giai = phan_tich.tong_hop(["league"]).set_index("league")
    assert theo_giai.loc["L1", "so_van"] == 3
    assert theo_giai.loc["L1", "do_lech_phan_bo"] == pytest.approx(0.25)
    assert bool(theo_giai.loc["L1", "dat_nguong"]) is True
    assert theo_giai.loc["L2", "so_van"] == 1
    assert theo_giai.loc["L2", "do_lech_phan_bo"] == pytest.approx(0.75)
    assert bool(theo_giai.loc["L2", "dat_nguong"]) is False

    theo_vi_tri = tong_hop(df, ["position"]).set_index("position")
    assert theo_vi_tri.loc["top", "so_luot_chon"] == 4
    assert theo_vi_tri.loc["top", "ty_le_thang"] == pytest.approx(75.0)


def test_tong_hop_thieu_cot_va_bang_rong() -> None:
    df = _doc_du_lieu_mau()

    with pytest.raises(ThieuCotError):
        tong_hop(df, ["cot_khong_ton_tai"])

    with pytest.raises(ThieuCotError):
        tong_hop(df, [])

    with pytest.raises(BangRongError):
        tong_hop(df.iloc[0:0], ["position"])


def test_tra_loi_cau_hoi_du_lieu_mau_va_nguong_van(tmp_path: Path) -> None:
    df = _doc_du_lieu_mau()

    cau_hinh_1 = _tao_cau_hinh_tam(tmp_path / "c1", nguong_van_lech=1, nguong_van_vi_tri=1)
    dap_an_1 = PhanTichDuLieu(df, cau_hinh=cau_hinh_1).tra_loi_cau_hoi()

    assert dap_an_1["tong_luot_chon"] == 8
    assert dap_an_1["tong_luot_cam"] == 9
    assert dap_an_1["lop_chon_nhieu_nhat"] == "Assassin"
    assert dap_an_1["lop_cam_it_nhat"] == "Marksman"
    assert dap_an_1["lop_thang_cao_nhat_top"] == "Marksman"
    assert dap_an_1["ty_le_thang_cao_nhat_top"] == pytest.approx(100.0)
    assert dap_an_1["giai_lech_xa_nhat"] == "L2"
    assert dap_an_1["do_lech_xa_nhat"] == pytest.approx(0.75)
    assert dap_an_1["so_tran_tinh_do_lech"] == 4
    assert dap_an_1["tran_lech_xa_nhat"] == "g4"
    assert dap_an_1["do_lech_tran_cao_nhat"] == pytest.approx(0.75)
    assert dap_an_1["do_lech_tran_trung_binh"] == pytest.approx(0.375)
    assert dap_an_1["do_lech_tran_mad_trung_binh"] == pytest.approx(18.75)

    cau_hinh_2 = _tao_cau_hinh_tam(tmp_path / "c2", nguong_van_lech=2, nguong_van_vi_tri=2)
    dap_an_2 = PhanTichDuLieu(df, cau_hinh=cau_hinh_2).tra_loi_cau_hoi()

    assert dap_an_2["nguong_van_toi_thieu"] == 2
    assert dap_an_2["so_giai_dat_nguong"] == 1
    assert dap_an_2["giai_lech_xa_nhat"] == "L1"
    assert dap_an_2["do_lech_xa_nhat"] == pytest.approx(0.25)
    assert dap_an_2["lop_thang_cao_nhat_top"] == "Fighter"


def test_tra_loi_cau_hoi_ba_ca_bien() -> None:
    df = _doc_du_lieu_mau()

    with pytest.raises(BangRongError):
        tra_loi_cau_hoi(pd.DataFrame(columns=df.columns))

    with pytest.raises(ThieuCotError):
        tra_loi_cau_hoi(df.drop(columns=["result"]))

    df_toan_thieu = df.copy()
    df_toan_thieu["champion"] = None
    with pytest.raises(CotToanThieuError):
        tra_loi_cau_hoi(df_toan_thieu)


def test_tra_loi_cau_hoi_khong_sua_df_va_lap_lai_giong_nhau() -> None:
    df = _doc_du_lieu_mau()
    ban_goc = df.copy(deep=True)

    ket_qua_1 = tra_loi_cau_hoi(df)
    ket_qua_2 = tra_loi_cau_hoi(df)

    pd.testing.assert_frame_equal(df, ban_goc)
    assert ket_qua_1 == ket_qua_2


def test_phan_tich_du_lieu_phuong_thuc_dac_biet_va_ban_tuong_json(tmp_path: Path) -> None:
    df = _doc_du_lieu_mau()
    dong_cam_la = df.iloc[0:4].copy()
    dong_cam_la.loc[dong_cam_la.index[2], "ban2"] = "Evelynn"

    thu_muc_dd = tmp_path / "external" / "datadragon" / "champion"
    thu_muc_dd.mkdir(parents=True)
    (thu_muc_dd / "16.1.1.json").write_text(
        json.dumps(
            {
                "version": "16.1.1",
                "data": {
                    "Evelynn": {
                        "id": "Evelynn",
                        "key": "28",
                        "name": "Evelynn",
                        "info": {"attack": 4, "defense": 2, "magic": 7, "difficulty": 10},
                        "tags": ["Assassin", "Mage"],
                    }
                },
            }
        ),
        encoding="utf-8",
    )

    cau_hinh = _tao_cau_hinh_tam(tmp_path)
    phan_tich = PhanTichDuLieu(dong_cam_la, cau_hinh=cau_hinh)

    assert len(phan_tich) == 1
    assert "so_van=1" in repr(phan_tich)
    chon_cam = phan_tich.ty_le_chon_cam_theo_lop().set_index("champion_class")
    assert chon_cam.loc["Assassin", "so_luot_cam"] == 2
    assert chon_cam.loc["Mage", "so_luot_cam"] == 2


def test_tra_loi_cau_hoi_nguong_qua_cao_van_tra_ket_qua(tmp_path: Path) -> None:
    df = _doc_du_lieu_mau()
    cau_hinh = _tao_cau_hinh_tam(tmp_path, nguong_van_lech=999, nguong_van_vi_tri=999)
    dap_an = PhanTichDuLieu(df, cau_hinh=cau_hinh).tra_loi_cau_hoi()

    assert dap_an["nguong_van_toi_thieu"] == 999
    assert dap_an["so_giai_dat_nguong"] == 0
    assert dap_an["giai_lech_xa_nhat"] == "L2"
    assert dap_an["cap_lop_vi_tri_thang_cao_nhat"] == "Marksman - top"


def test_phan_tich_du_lieu_loi_cot_cam_va_result_khong_hop_le() -> None:
    df = _doc_du_lieu_mau()

    df_khong_ban = df.drop(columns=["ban1", "ban2", "ban3", "ban4", "ban5"])
    with pytest.raises(ThieuCotError):
        PhanTichDuLieu(df_khong_ban).ty_le_chon_cam_theo_lop()

    df_ban_rong = df.copy()
    for cot in ("ban1", "ban2", "ban3", "ban4", "ban5"):
        df_ban_rong[cot] = None
    with pytest.raises(CotToanThieuError):
        PhanTichDuLieu(df_ban_rong).ty_le_chon_cam_theo_lop()

    df_ket_qua_sai = df.copy()
    df_ket_qua_sai["result"] = 9
    with pytest.raises(BangRongError):
        PhanTichDuLieu(df_ket_qua_sai).ty_le_thang_theo_lop_vi_tri()

    df_nhom_rong = df.copy()
    df_nhom_rong["league"] = None
    with pytest.raises(CotToanThieuError):
        tong_hop(df_nhom_rong, ["league"])


def test_cau_hinh_kiem_tra_nguong_van_hop_le_va_bat_hop_le(tmp_path: Path) -> None:
    cau_hinh_goc = QuanLyCauHinh(THU_MUC_GOC / "cau_hinh.yaml")
    assert cau_hinh_goc.nguong_van_vi_tri >= 1
    assert cau_hinh_goc.nguong_van_lech >= 1

    for gia_tri_sai in (0, -5, "50", True):
        noi_dung = yaml.safe_load((THU_MUC_GOC / "cau_hinh.yaml").read_text(encoding="utf-8"))
        noi_dung["analysis"]["pick_composition_deviation"]["min_games"] = gia_tri_sai
        tep = tmp_path / "cau_hinh_loi.yaml"
        tep.write_text(yaml.safe_dump(noi_dung, sort_keys=False), encoding="utf-8")
        with pytest.raises(CauHinhError):
            QuanLyCauHinh(tep)


def test_tich_hop_lam_sach_va_tra_loi_cau_hoi(tmp_path: Path) -> None:
    df_sach = lam_sach(_doc_du_lieu_mau())
    cau_hinh = _tao_cau_hinh_tam(tmp_path, nguong_van_lech=1, nguong_van_vi_tri=1)
    dap_an = PhanTichDuLieu(df_sach, cau_hinh=cau_hinh).tra_loi_cau_hoi()

    assert dap_an["tong_luot_chon"] == 8
    assert dap_an["tong_luot_cam"] == 9
    assert dap_an["giai_lech_xa_nhat"] == "L2"


def test_tong_hop_do_lech_co_cau_tran(tmp_path: Path) -> None:
    df = _doc_du_lieu_mau()
    cau_hinh = _tao_cau_hinh_tam(tmp_path)
    lech_tran = PhanTichDuLieu(df, cau_hinh=cau_hinh).tong_hop(["gameid"]).set_index("gameid")

    assert len(lech_tran) == 4
    assert lech_tran.loc["g4", "so_luot_chon"] == 2
    assert lech_tran.loc["g4", "league"] == "L2"
    assert lech_tran.loc["g4", "do_lech_phan_bo"] == pytest.approx(0.75)
    assert lech_tran.loc["g4", "do_lech_diem_phan_tram"] == pytest.approx(37.5)
    assert lech_tran.loc["g1", "do_lech_phan_bo"] == pytest.approx(0.25)
    assert lech_tran.loc["g1", "do_lech_diem_phan_tram"] == pytest.approx(12.5)

