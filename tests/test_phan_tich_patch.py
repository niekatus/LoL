"""Kiem thu module phan_tich_patch va lop NapSuKienPatch."""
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

from ten_goi.cau_hinh import QuanLyCauHinh
from ten_goi.lop_co_so import (
    BangRongError,
    CauHinhError,
    DuLieuKhongHopLeError,
    KhongTimThayNguonError,
    ThieuCotError,
)
from ten_goi.nap import NapSuKienPatch
from ten_goi.phan_tich_patch import (
    PhanTichPatch,
    doc_su_kien_patch_kem_nguon,
    phan_tich_anh_huong_patch,
    su_kien_tu_datadragon,
)


def _du_lieu_hai_patch() -> pd.DataFrame:
    rows = []
    for patch in ("16.01", "16.02"):
        for i in range(20):
            game = f"{patch}-{i}"
            ahri_win = int(i < (10 if patch == "16.01" else 15))
            bans = "Ahri" if i < (5 if patch == "16.01" else 10) else "Lux"
            rows.append({
                "gameid": game,
                "patch": patch,
                "position": "mid",
                "champion": "Ahri",
                "result": ahri_win,
                "ban1": bans,
            })
            rows.append({
                "gameid": game,
                "patch": patch,
                "position": "top",
                "champion": "Lux",
                "result": 1 - ahri_win,
                "ban1": pd.NA,
            })
    return pd.DataFrame(rows)


def _tao_cau_hinh_tam(
    thu_muc: Path,
    mau_so_pick_ban: str = "games",
    min_games: int = 20,
    event_path: str = "external/patch_events.csv",
) -> QuanLyCauHinh:
    thu_muc.mkdir(parents=True, exist_ok=True)
    nd = yaml.safe_load((THU_MUC_GOC / "cau_hinh.yaml").read_text(encoding="utf-8"))
    nd["paths"]["external_data"] = "external/datadragon/"
    nd["data_sources"]["data_dragon"]["directory"] = "external/datadragon/"
    nd["adjust_impact"]["event_source"]["path"] = event_path
    nd["adjust_impact"]["comparison"]["pick_ban_denominator"] = mau_so_pick_ban
    nd["adjust_impact"]["comparison"]["min_games"] = min_games
    tep = thu_muc / "cau_hinh.yaml"
    tep.write_text(yaml.safe_dump(nd, sort_keys=False), encoding="utf-8")
    return QuanLyCauHinh(tep)


def test_phan_tich_anh_huong_patch_tinh_delta_theo_games() -> None:
    cfg = QuanLyCauHinh(THU_MUC_GOC / "cau_hinh.yaml")
    df = _du_lieu_hai_patch()
    ban_goc = df.copy(deep=True)
    events = pd.DataFrame({
        "champion_name": ["Ahri"],
        "event_patch": ["16.02"],
        "event_type": ["buff"],
    })

    bo_pt = PhanTichPatch(df, events, cau_hinh=cfg)
    assert len(bo_pt) == 1
    assert "mau_so=games" in repr(bo_pt)

    ket_qua = bo_pt.phan_tich()
    pd.testing.assert_frame_equal(df, ban_goc)
    theo_cs = ket_qua.set_index("metric")

    assert set(theo_cs.index) == {"win_rate", "pick_rate", "ban_rate"}
    assert theo_cs.loc["win_rate", "rate_before"] == pytest.approx(50.0)
    assert theo_cs.loc["win_rate", "rate_after"] == pytest.approx(75.0)
    assert theo_cs.loc["win_rate", "delta_percentage_points"] == pytest.approx(25.0)
    assert theo_cs.loc["pick_rate", "rate_before"] == pytest.approx(100.0)
    assert theo_cs.loc["pick_rate", "rate_after"] == pytest.approx(100.0)
    assert theo_cs.loc["ban_rate", "rate_before"] == pytest.approx(25.0)
    assert theo_cs.loc["ban_rate", "rate_after"] == pytest.approx(50.0)
    assert set(ket_qua["denominator_mode"]) == {"games"}
    assert set(ket_qua["status"]) == {"ok"}


def test_phan_tich_anh_huong_patch_che_do_slots_va_chong_trung_ban(tmp_path: Path) -> None:
    cfg_games = _tao_cau_hinh_tam(tmp_path / "g", mau_so_pick_ban="games", min_games=1)
    cfg_slots = _tao_cau_hinh_tam(tmp_path / "s", mau_so_pick_ban="slots", min_games=1)
    df = pd.DataFrame({
        "gameid": ["g1", "g1", "g1", "g2", "g2", "g2"],
        "patch": ["16.01"] * 3 + ["16.02"] * 3,
        "side": ["Blue", "Red", "Blue", "Blue", "Red", "Blue"],
        "position": ["mid", "top", "team", "mid", "top", "team"],
        "champion": ["Ahri", "Lux", None, "Ahri", "Lux", None],
        "result": [1, 0, 1, 0, 1, 0],
        "ban1": [None, None, "Ahri", None, None, "Ahri"],
        "ban2": [None, None, "Ahri", None, None, "Lux"],
    })
    events = pd.DataFrame({
        "champion_name": ["Ahri"],
        "event_patch": ["16.02"],
        "event_type": ["nerf"],
    })

    kq_games = phan_tich_anh_huong_patch(df, events, cfg_games).set_index("metric")
    assert kq_games.loc["ban_rate", "rate_before"] == pytest.approx(100.0)
    assert kq_games.loc["ban_rate", "rate_after"] == pytest.approx(100.0)
    assert kq_games.loc["pick_rate", "rate_before"] == pytest.approx(100.0)

    kq_slots = phan_tich_anh_huong_patch(df, events, cfg_slots).set_index("metric")
    assert kq_slots.loc["pick_rate", "rate_before"] == pytest.approx(50.0)
    assert kq_slots.loc["ban_rate", "rate_before"] == pytest.approx(100.0)
    assert kq_slots.loc["ban_rate", "rate_after"] == pytest.approx(50.0)


def test_phan_tich_patch_trang_thai_bien_va_tong_hop(tmp_path: Path) -> None:
    cfg = _tao_cau_hinh_tam(tmp_path, min_games=20)
    df = _du_lieu_hai_patch()
    events = pd.DataFrame({
        "champion_name": ["Ahri", "Lux", "Zed", "Garen"],
        "event_patch": ["16.02", "16.01", "16.05", "16.02"],
        "event_type": ["buff", "nerf", "buff", "buff"],
    })

    kq = PhanTichPatch(df, events, cau_hinh=cfg).phan_tich()

    ahri_win = kq.loc[(kq["champion_name"] == "Ahri") & (kq["metric"] == "win_rate")].iloc[0]
    assert ahri_win["status"] == "ok"

    lux = kq.loc[kq["champion_name"] == "Lux"]
    assert set(lux["status"]) == {"insufficient_patch_window"}

    zed = kq.loc[kq["champion_name"] == "Zed"]
    assert set(zed["status"]) == {"event_patch_not_in_matches"}

    garen_win = kq.loc[(kq["champion_name"] == "Garen") & (kq["metric"] == "win_rate")].iloc[0]
    assert garen_win["status"] == "metric_without_data"

    tom_tat = PhanTichPatch.tong_hop_theo_loai_su_kien(kq)
    buff_win = tom_tat.loc[
        (tom_tat["event_type"] == "buff") & (tom_tat["metric"] == "win_rate")
    ].iloc[0]
    assert buff_win["so_dong_ok"] == 1
    assert buff_win["so_dong_khong_dat"] == 2
    assert buff_win["delta_trung_binh_pp"] == pytest.approx(25.0)
    assert buff_win["ty_le_tang_pct"] == pytest.approx(100.0)


def test_nap_su_kien_patch_va_loi_dau_vao(tmp_path: Path) -> None:
    tep_ok = tmp_path / "events.csv"
    tep_ok.write_text(
        "champion,patch,label\n"
        " Ahri ,16.02,adjust\n"
        "Ahri,16.2,adjustment\n"
        "Lux,16.03,buff\n",
        encoding="utf-8",
    )
    bang = NapSuKienPatch(tep_ok).doc()
    assert len(bang) == 2
    assert set(bang["event_type"]) == {"adjustment", "buff"}
    assert set(bang["event_patch"]) == {"16.2", "16.3"}

    tep_sai_loai = tmp_path / "sai_loai.csv"
    tep_sai_loai.write_text("champion_name,event_patch,event_type\nAhri,16.2,rework\n")
    with pytest.raises(DuLieuKhongHopLeError):
        NapSuKienPatch(tep_sai_loai).doc()

    tep_thieu_cot = tmp_path / "thieu_cot.csv"
    tep_thieu_cot.write_text("champion_name,event_patch\nAhri,16.2\n")
    with pytest.raises(ThieuCotError):
        NapSuKienPatch(tep_thieu_cot).doc()

    tep_rong = tmp_path / "rong.csv"
    tep_rong.write_text("champion_name,event_patch,event_type\n")
    with pytest.raises(BangRongError):
        NapSuKienPatch(tep_rong).doc()


def test_doc_su_kien_patch_uu_tien_csv_va_du_phong_datadragon(tmp_path: Path) -> None:
    thu_muc_dd = tmp_path / "external" / "datadragon" / "champion"
    thu_muc_dd.mkdir(parents=True)
    for ver, hp_a in (("16.1.1", 500), ("16.2.1", 520)):
        (thu_muc_dd / f"{ver}.json").write_text(
            json.dumps({
                "version": ver,
                "data": {"Aatrox": {"id": "Aatrox", "name": "Aatrox", "stats": {"hp": hp_a}}},
            }),
            encoding="utf-8",
        )
    cfg = _tao_cau_hinh_tam(tmp_path, event_path="external/patch_events.csv")

    bang_du_phong, nguon_dp = doc_su_kien_patch_kem_nguon(cfg)
    assert nguon_dp == "datadragon_fallback"
    assert bang_du_phong.loc[0, "champion_name"] == "Aatrox"
    assert bang_du_phong.loc[0, "event_type"] == "buff"

    tep_csv = tmp_path / "external" / "patch_events.csv"
    tep_csv.write_text("champion_name,event_patch,event_type\nAhri,16.2,nerf\n", encoding="utf-8")
    bang_csv, nguon_csv = doc_su_kien_patch_kem_nguon(cfg)
    assert nguon_csv == "csv"
    assert bang_csv.loc[0, "champion_name"] == "Ahri"


def test_su_kien_tu_datadragon_nhan_dien_buff_nerf_adjustment(tmp_path: Path) -> None:
    champions = {
        "A": ("Aatrox", {"hp": 500, "attackdamage": 60}),
        "B": ("Ahri", {"hp": 500, "attackdamage": 60}),
        "C": ("Akali", {"hp": 500, "attackdamage": 60}),
    }
    for patch, values in (
        ("16.1.1", {cid: stats for cid, (_, stats) in champions.items()}),
        ("16.2.1", {
            "A": {"hp": 510, "attackdamage": 60},
            "B": {"hp": 490, "attackdamage": 60},
            "C": {"hp": 510, "attackdamage": 59},
        }),
    ):
        data = {
            cid: {"id": cid, "name": name, "stats": values[cid]}
            for cid, (name, _) in champions.items()
        }
        (tmp_path / f"{patch}.json").write_text(
            json.dumps({"version": patch, "data": data}), encoding="utf-8"
        )

    events = su_kien_tu_datadragon(tmp_path).set_index("champion_name")
    assert events.loc["Aatrox", "event_type"] == "buff"
    assert events.loc["Ahri", "event_type"] == "nerf"
    assert events.loc["Akali", "event_type"] == "adjustment"


def test_phan_tich_patch_ca_bien_va_cau_hinh_mau_so(tmp_path: Path) -> None:
    cfg = _tao_cau_hinh_tam(tmp_path)
    df = _du_lieu_hai_patch()
    events = pd.DataFrame({
        "champion_name": ["Ahri"],
        "event_patch": ["16.02"],
        "event_type": ["buff"],
    })

    with pytest.raises(BangRongError):
        phan_tich_anh_huong_patch(df.iloc[0:0], events, cfg)

    with pytest.raises(BangRongError):
        phan_tich_anh_huong_patch(df, events.iloc[0:0], cfg)

    with pytest.raises(ThieuCotError):
        phan_tich_anh_huong_patch(df.drop(columns=["result"]), events, cfg)

    with pytest.raises(KhongTimThayNguonError):
        su_kien_tu_datadragon(tmp_path / "thieu")

    with pytest.raises(CauHinhError):
        _tao_cau_hinh_tam(tmp_path / "bad_cfg", mau_so_pick_ban="invalid")
