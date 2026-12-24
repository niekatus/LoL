"""Kiem thu module lam sach (V2): chuan hoa, ep kieu, trung lap, bat bien va thong ke."""
from __future__ import annotations

import sys
from pathlib import Path

import pandas as pd
import pytest

THU_MUC_SRC = Path(__file__).resolve().parents[1] / "src"
if str(THU_MUC_SRC) not in sys.path:
    sys.path.insert(0, str(THU_MUC_SRC))

from oracles_elixir.lam_sach import (
    COT_BAT_BUOC,
    bao_cao_lam_sach,
    lam_sach,
    tach_dong_team,
    thong_ke_lam_sach,
)
from oracles_elixir.lop_co_so import BangRongError, CotToanThieuError, ThieuCotError
from oracles_elixir.nap import nap_du_lieu


def _bang_mau() -> pd.DataFrame:
    return pd.DataFrame(
        {
            "gameid": ["g1", "g2"],
            "league": ["LCK", "LPL"],
            "patch": ["16.1", "16.2"],
            "position": ["top", "mid"],
            "champion": ["Aatrox", "Ahri"],
            "result": [1, 0],
        }
    )


def test_lam_sach_chuan_hoa_ten_cot_va_chuoi_khong_sua_input() -> None:
    df_goc = pd.DataFrame(
        {
            " GameID ": [" g1 ", "g2"],
            "League": ["  LCK", "   "],
            "PATCH": ["16.1 ", "16.2"],
            "position": [" Jungle ", "ADC"],
            "champion": [" Aatrox ", "Ahri"],
            "result": [1, 0],
            "ghi_chu": [10, "  ok  "],
        }
    )
    ban_sao = df_goc.copy(deep=True)

    df_sach = lam_sach(df_goc)

    pd.testing.assert_frame_equal(df_goc, ban_sao)
    assert list(df_sach.columns) == [
        "gameid",
        "league",
        "patch",
        "position",
        "champion",
        "result",
        "ghi_chu",
    ]
    assert df_sach.loc[0, "gameid"] == "g1"
    assert df_sach.loc[0, "league"] == "LCK"
    assert pd.isna(df_sach.loc[1, "league"])
    assert df_sach.loc[0, "position"] == "jng"
    assert df_sach.loc[1, "position"] == "bot"
    assert df_sach.loc[0, "ghi_chu"] == 10
    assert df_sach.loc[1, "ghi_chu"] == "ok"


def test_lam_sach_goi_hai_lan_ket_qua_bang_nhau() -> None:
    df_goc = pd.DataFrame(
        {
            "gameid": ["g1", "g1", "g2"],
            "side": ["Blue", "Blue", "Red"],
            "league": [" LCK ", " LCK ", "LPL"],
            "patch": ["16.1", "16.1", "16.2"],
            "date": ["2026-01-10 12:00:00", "2026-01-10 12:00:00", "2026-01-11 13:00:00"],
            "position": ["Support", "Support", "MIDDLE"],
            "champion": ["Nautilus", "Nautilus", "Ahri"],
            "result": ["1", "1", 0],
        }
    )

    lan_1 = lam_sach(df_goc)
    lan_2 = lam_sach(lan_1)

    pd.testing.assert_frame_equal(lan_1, lan_2)


def test_lam_sach_ep_kieu_date_result_va_loai_trung() -> None:
    df_goc = pd.DataFrame(
        {
            "gameid": ["g1", "g1", "g2"],
            "side": ["Blue", "Blue", "Red"],
            "league": ["LCK", "LCK", "LPL"],
            "patch": ["16.1", "16.1", "16.2"],
            "date": ["2026-01-10 12:00:00", "2026-01-10 12:00:00", "ngay_loi"],
            "position": ["top", "top", "mid"],
            "champion": ["Aatrox", "Aatrox", "Ahri"],
            "result": ["1", "1", 9],
        }
    )

    df_sach = lam_sach(df_goc)

    assert len(df_sach) == 2
    assert pd.api.types.is_datetime64_any_dtype(df_sach["date"])
    assert pd.notna(df_sach.iloc[0]["date"])
    assert pd.isna(df_sach.iloc[1]["date"])
    assert str(df_sach["result"].dtype) == "Int64"
    assert df_sach.iloc[0]["result"] == 1
    assert pd.isna(df_sach.iloc[1]["result"])


def test_tach_dong_team() -> None:
    df = pd.DataFrame(
        {
            "gameid": ["g1", "g1"],
            "league": ["LCK", "LCK"],
            "patch": ["16.1", "16.1"],
            "position": ["top", "Team"],
            "champion": ["Aatrox", pd.NA],
            "result": [1, 1],
        }
    )
    df_sach = lam_sach(df)
    df_nguoi_choi, df_team = tach_dong_team(df_sach)

    assert len(df_nguoi_choi) == 1
    assert len(df_team) == 1
    assert df_nguoi_choi.iloc[0]["position"] == "top"
    assert df_team.iloc[0]["position"] == "team"


def test_lam_sach_bao_loi_bang_rong() -> None:
    df_rong = pd.DataFrame(columns=COT_BAT_BUOC)
    with pytest.raises(BangRongError):
        lam_sach(df_rong)


def test_lam_sach_bao_loi_thieu_cot() -> None:
    df_thieu = _bang_mau().drop(columns=["patch"])
    with pytest.raises(ThieuCotError):
        lam_sach(df_thieu)


def test_lam_sach_bao_loi_cot_toan_thieu() -> None:
    df_na = _bang_mau()
    df_na["champion"] = [None, pd.NA]
    with pytest.raises(CotToanThieuError):
        lam_sach(df_na)

    df_khoang_trang = _bang_mau()
    df_khoang_trang["league"] = ["   ", ""]
    with pytest.raises(CotToanThieuError):
        lam_sach(df_khoang_trang)


def test_thong_ke_lam_sach_tra_ve_du_bon_khoa() -> None:
    truoc = pd.DataFrame(
        {
            " GameID ": [" g1 ", " g1 ", "g2"],
            "side": ["Blue", "Blue", "Red"],
            "league": ["LCK", "LCK", "   "],
            "patch": ["16.1", "16.1", "16.2"],
            "date": ["2026-01-10", "2026-01-10", "sai_ngay"],
            "position": ["top", "top", "mid"],
            "champion": ["Aatrox", "Aatrox", "Ahri"],
            "result": [1, 1, 9],
        }
    )
    sau = lam_sach(truoc)

    thong_ke = thong_ke_lam_sach(truoc, sau)

    assert set(thong_ke.keys()) == {
        "gia_tri_thieu",
        "ban_ghi_trung",
        "kieu_sai",
        "danh_muc_chuan_hoa",
    }
    assert all(isinstance(v, int) for v in thong_ke.values())
    assert thong_ke["ban_ghi_trung"] == 1
    assert thong_ke["kieu_sai"] == 2
    assert thong_ke["gia_tri_thieu"] == 3
    assert thong_ke["danh_muc_chuan_hoa"] == 1


def test_thong_ke_lam_sach_bao_loi_khi_lech_cot() -> None:
    truoc = _bang_mau()
    sau = _bang_mau().drop(columns=["result"])

    with pytest.raises(ThieuCotError):
        thong_ke_lam_sach(truoc, sau)


def test_bao_cao_lam_sach_chi_tiet_loi() -> None:
    truoc = pd.DataFrame(
        {
            "gameid": ["g1", "g1", "g2"],
            "side": ["Blue", "Blue", "Red"],
            "league": ["LCK", "LCK", "LPL"],
            "patch": ["16.1", "16.1", "16.2"],
            "date": ["2026-01-10", "2026-01-10", "sai_ngay"],
            "position": ["top", "top", "coach"],
            "champion": ["Aatrox", "Aatrox", "Ahri"],
            "result": [1, 1, 9],
        }
    )
    sau = lam_sach(truoc)

    bao_cao = bao_cao_lam_sach(truoc, sau)

    assert bao_cao["so_dong_truoc"] == 3
    assert bao_cao["so_dong_sau"] == 2
    assert bao_cao["so_dong_loai_bo"] == 1
    assert bao_cao["chi_tiet_loi"] == {
        "date_khong_hop_le": 1,
        "result_khong_hop_le": 1,
        "vi_tri_khong_hop_le": 1,
        "ban_ghi_trung": 1,
    }
    assert bao_cao["thieu_theo_cot"] == {"date": 1, "result": 1}


def test_tich_hop_nap_va_lam_sach_tren_du_lieu_mau(tmp_path: Path) -> None:
    thu_muc_raw = tmp_path / "raw"
    thu_muc_dd = tmp_path / "external" / "datadragon" / "champion"
    thu_muc_raw.mkdir(parents=True)
    thu_muc_dd.mkdir(parents=True)
    (thu_muc_raw / "tran_mau.csv").write_text(
        "gameid,league,patch,date,position,champion,result\n"
        "g1,L1,16.10,2026-01-10, Jungle ,Aatrox,loi\n"
        "g1,L1,16.10,2026-01-10, Jungle ,Aatrox,loi\n"
        "g1,L1,16.10,2026-99-99,mid,Ahri,0\n"
        "g1,L1,16.10,2026-01-10,team,,1\n",
        encoding="utf-8",
    )
    tep_dd_mau = (
        Path(__file__).resolve().parent
        / "du_lieu_mau"
        / "external"
        / "datadragon"
        / "champion"
        / "16.10.1.json"
    )
    (thu_muc_dd / "16.10.1.json").write_text(
        tep_dd_mau.read_text(encoding="utf-8"), encoding="utf-8"
    )

    truoc = nap_du_lieu(thu_muc_raw / "tran_mau.csv")
    sau = lam_sach(truoc)
    thong_ke = thong_ke_lam_sach(truoc, sau)
    bao_cao = bao_cao_lam_sach(truoc, sau)
    df_nguoi_choi, df_team = tach_dong_team(sau)

    assert bao_cao["so_dong_truoc"] == 4
    assert bao_cao["so_dong_sau"] == 3
    assert thong_ke["ban_ghi_trung"] == 1
    assert thong_ke["kieu_sai"] == 2
    assert thong_ke["danh_muc_chuan_hoa"] == 1
    assert len(df_nguoi_choi) == 2
    assert len(df_team) == 1
    assert df_nguoi_choi.iloc[0]["position"] == "jng"
    assert df_nguoi_choi.iloc[0]["tag_1"] == "Fighter"


def test_lam_sach_loc_datacompleteness_va_thong_ke() -> None:
    truoc = pd.DataFrame(
        {
            "gameid": ["g1", "g2", "g2"],
            "datacompleteness": ["complete", "partial", "partial"],
            "side": ["Blue", "Blue", "Red"],
            "league": ["LCK", "LPL", "LPL"],
            "patch": ["16.1", "16.1", "16.1"],
            "position": ["top", "top", "mid"],
            "champion": ["Aatrox", "Garen", "Ahri"],
            "result": [1, 0, 1],
        }
    )

    sau = lam_sach(truoc)
    thong_ke = thong_ke_lam_sach(truoc, sau)

    assert sau["gameid"].tolist() == ["g1"]
    assert thong_ke["ban_ghi_trung"] == 0
    assert thong_ke["gia_tri_thieu"] == 2
    assert thong_ke["kieu_sai"] == 0
    assert thong_ke["danh_muc_chuan_hoa"] == 0


def test_thong_ke_lam_sach_bat_bien_tinh_tay(tmp_path: Path) -> None:
    """Kiem thu bat bien doi chieu thong_ke_lam_sach voi dap so tinh tay tren du lieu mau."""
    thu_muc_raw = tmp_path / "raw"
    thu_muc_dd = tmp_path / "external" / "datadragon" / "champion"
    thu_muc_raw.mkdir(parents=True)
    thu_muc_dd.mkdir(parents=True)
    (thu_muc_raw / "tran_mau.csv").write_text(
        "gameid,league,patch,date,position,champion,result\n"
        "g1,L1,16.10,2026-01-10, Jungle ,Aatrox,loi\n"
        "g1,L1,16.10,2026-01-10, Jungle ,Aatrox,loi\n"
        "g1,L1,16.10,2026-99-99,mid,Ahri,0\n"
        "g1,L1,16.10,2026-01-10,team,,1\n",
        encoding="utf-8",
    )
    tep_dd_mau = (
        Path(__file__).resolve().parent
        / "du_lieu_mau"
        / "external"
        / "datadragon"
        / "champion"
        / "16.10.1.json"
    )
    (thu_muc_dd / "16.10.1.json").write_text(
        tep_dd_mau.read_text(encoding="utf-8"), encoding="utf-8"
    )
    truoc = nap_du_lieu(thu_muc_raw / "tran_mau.csv")
    sau = lam_sach(truoc)

    thong_ke = thong_ke_lam_sach(truoc, sau)

    assert thong_ke == {
        "gia_tri_thieu": 2,
        "ban_ghi_trung": 1,
        "kieu_sai": 2,
        "danh_muc_chuan_hoa": 1,
    }


