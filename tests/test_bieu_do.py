"""Kiem thu module bieu do: VeBieuDo va ve_bieu_do."""
from __future__ import annotations

import sys
from pathlib import Path

import pandas as pd
import pytest
from PIL import Image

THU_MUC_SRC = Path(__file__).resolve().parents[1] / "src"
if str(THU_MUC_SRC) not in sys.path:
    sys.path.insert(0, str(THU_MUC_SRC))

from ten_goi.bieu_do import VeBieuDo, ve_bieu_do
from ten_goi.lop_co_so import BangRongError, CotToanThieuError, ThieuCotError


def _du_lieu_mau_ve() -> pd.DataFrame:
    return pd.DataFrame(
        {
            "gameid": ["g1", "g1", "g2", "g2", "g3", "g3"],
            "league": ["LCK", "LCK", "LPL", "LPL", "LEC", "LEC"],
            "patch": ["16.1"] * 6,
            "position": ["top", "mid", "top", "bot", "jng", "sup"],
            "champion": ["Aatrox", "Ahri", "Garen", "Jinx", "Lee Sin", "Braum"],
            "result": [1, 0, 0, 1, 1, 0],
            "tag_1": ["Fighter", "Mage", "Fighter", "Marksman", "Fighter", "Support"],
            "tag_2": ["Tank", "Assassin", None, None, "Assassin", "Tank"],
            "ban1": ["Ahri", "Aatrox", "Ahri", "Aatrox", "Jinx", "Braum"],
        }
    )


def test_ve_bieu_do_xuat_bon_png_va_kiem_tra_dpi(tmp_path: Path) -> None:
    df = _du_lieu_mau_ve()

    tep_anh = ve_bieu_do(df, tmp_path)

    assert len(tep_anh) == 4
    ten_tep = [p.name for p in tep_anh]
    assert ten_tep == [
        "b1_ty_le_chon_cam_theo_lop.png",
        "b2_ty_le_thang_theo_lop_vi_tri.png",
        "b3_phan_bo_do_lech_co_cau_tran.png",
        "b4_do_lech_co_cau_giai.png",
    ]
    for tep in tep_anh:
        assert tep.is_file()
        assert tep.stat().st_size > 0
        with Image.open(tep) as anh:
            assert anh.format == "PNG"
            dpi_x, dpi_y = anh.info.get("dpi", (0, 0))
            assert dpi_x >= 150 and dpi_y >= 150


def test_ve_bieu_do_khong_sua_bang_dau_vao(tmp_path: Path) -> None:
    df = _du_lieu_mau_ve()
    ban_goc = df.copy(deep=True)

    ve_bieu_do(df, tmp_path)

    pd.testing.assert_frame_equal(df, ban_goc)


def test_ve_bieu_do_dong_nhat_khong_chia_cho_khong(tmp_path: Path) -> None:
    df = pd.DataFrame(
        {
            "gameid": ["g1", "g2"],
            "league": ["LCK", "LCK"],
            "patch": ["16.1", "16.1"],
            "position": ["top", "top"],
            "champion": ["Garen", "Garen"],
            "result": [1, 0],
            "tag_1": ["Fighter", "Fighter"],
            "tag_2": [None, None],
            "ban1": ["Ahri", "Ahri"],
            "ban2": ["Garen", "Garen"],
        }
    )
    # Bo sung tag cho Ahri thong qua dong pick hoac dung bang_tuong trong VeBieuDo
    df_day_du = pd.concat(
        [
            df,
            pd.DataFrame(
                {
                    "gameid": ["g1", "g2"],
                    "league": ["LCK", "LCK"],
                    "patch": ["16.1", "16.1"],
                    "position": ["mid", "mid"],
                    "champion": ["Ahri", "Ahri"],
                    "result": [1, 0],
                    "tag_1": ["Mage", "Mage"],
                    "tag_2": ["Assassin", "Assassin"],
                    "ban1": ["Ahri", "Ahri"],
                    "ban2": ["Garen", "Garen"],
                }
            ),
        ],
        ignore_index=True,
    )

    bo_ve = VeBieuDo(df_day_du)
    assert "so_van=2" in repr(bo_ve)
    tep_anh = bo_ve.ve_tat_ca(tmp_path)
    assert len(tep_anh) == 4


def test_ve_bieu_do_bang_rong(tmp_path: Path) -> None:
    with pytest.raises(BangRongError):
        ve_bieu_do(pd.DataFrame(), tmp_path)


def test_ve_bieu_do_thieu_cot(tmp_path: Path) -> None:
    df = _du_lieu_mau_ve().drop(columns=["ban1"])
    with pytest.raises(ThieuCotError):
        ve_bieu_do(df, tmp_path)


def test_ve_bieu_do_cot_toan_thieu(tmp_path: Path) -> None:
    df = _du_lieu_mau_ve()
    df["champion"] = None
    with pytest.raises(CotToanThieuError):
        ve_bieu_do(df, tmp_path)


def test_ve_bieu_do_kem_bang_anh_huong_xuat_nam_png(tmp_path: Path) -> None:
    df = _du_lieu_mau_ve()
    bang_b5 = pd.DataFrame(
        {
            "event_type": ["buff", "buff", "nerf", "nerf"],
            "metric": ["win_rate", "pick_rate", "win_rate", "pick_rate"],
            "delta_percentage_points": [2.5, 4.0, -1.8, -3.2],
            "status": ["ok", "ok", "ok", "ok"],
        }
    )

    tep_anh = VeBieuDo(df, bang_anh_huong=bang_b5).ve_tat_ca(tmp_path)

    assert len(tep_anh) == 5
    assert tep_anh[-1].name == "b5_anh_huong_buff_nerf.png"
    assert tep_anh[-1].is_file() and tep_anh[-1].stat().st_size > 0

