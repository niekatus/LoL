"""Kiem thu module lam sach (V1): lam_sach va thong_ke_lam_sach."""
from __future__ import annotations

import sys
from pathlib import Path

import pandas as pd
import pytest

THU_MUC_SRC = Path(__file__).resolve().parents[1] / "src"
if str(THU_MUC_SRC) not in sys.path:
    sys.path.insert(0, str(THU_MUC_SRC))

from ten_goi.lam_sach import COT_BAT_BUOC, lam_sach, thong_ke_lam_sach
from ten_goi.lop_co_so import BangRongError, CotToanThieuError, ThieuCotError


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
            "position": [" top ", "mid"],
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
    assert df_sach.loc[0, "ghi_chu"] == 10
    assert df_sach.loc[1, "ghi_chu"] == "ok"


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
            " GameID ": [" g1 ", "g2"],
            "league": ["LCK", "   "],
            "patch": ["16.1", "16.2"],
            "position": ["top", "mid"],
            "champion": ["Aatrox", "Ahri"],
            "result": [1, 0],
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
    assert thong_ke["gia_tri_thieu"] == 1
    assert thong_ke["ban_ghi_trung"] == 0
    assert thong_ke["danh_muc_chuan_hoa"] == 2


def test_thong_ke_lam_sach_bao_loi_khi_lech_cot() -> None:
    truoc = _bang_mau()
    sau = _bang_mau().drop(columns=["result"])

    with pytest.raises(ThieuCotError):
        thong_ke_lam_sach(truoc, sau)
