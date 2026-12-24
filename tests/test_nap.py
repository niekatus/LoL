"""Kiem thu module nap du lieu: NapCsv, NapJson va nap_du_lieu."""
from __future__ import annotations

import json
import sys
from pathlib import Path

import pandas as pd
import pytest

THU_MUC_SRC = Path(__file__).resolve().parents[1] / "src"
if str(THU_MUC_SRC) not in sys.path:
    sys.path.insert(0, str(THU_MUC_SRC))

from oracles_elixir.lop_co_so import (
    BangRongError,
    KhongTimThayNguonError,
    KhoaTrungError,
    ThieuCotError,
)
from oracles_elixir.nap import NapCsv, NapJson, chuan_hoa_patch, nap_du_lieu


def _tao_json_tuong(version: str, champions: dict[str, dict]) -> dict:
    return {
        "type": "champion",
        "format": "standAloneComplex",
        "version": version,
        "data": champions,
    }


def _mau_tuong(champ_id: str, name: str, tags: list[str], defense: int = 5) -> dict:
    return {
        "id": champ_id,
        "key": "266",
        "name": name,
        "info": {"attack": 8, "defense": defense, "magic": 3, "difficulty": 4},
        "tags": tags,
    }


def test_chuan_hoa_patch() -> None:
    assert chuan_hoa_patch("16.1.1") == "16.1"
    assert chuan_hoa_patch("16.01") == "16.1"
    assert chuan_hoa_patch("15.24") == "15.24"
    assert chuan_hoa_patch(None) is None
    assert chuan_hoa_patch("khong_hop_le") is None


def test_nap_csv_doc_mot_tep_va_giu_chuoi_patch(tmp_path: Path) -> None:
    tep = tmp_path / "tran.csv"
    tep.write_text(
        "gameid,league,patch,position,champion,result\n"
        "g1,LCK,16.10,top,Aatrox,1\n",
        encoding="utf-8",
    )

    df = NapCsv(tep, cot_bat_buoc=["gameid", "patch", "champion"], cot_chuoi=["patch"]).doc()

    assert len(df) == 1
    assert df.loc[0, "patch"] == "16.10"


def test_nap_csv_doc_nhieu_tep_trong_thu_muc(tmp_path: Path) -> None:
    (tmp_path / "a.csv").write_text("gameid,patch\ng1,16.1\n", encoding="utf-8")
    (tmp_path / "b.csv").write_text("gameid,patch\ng2,16.2\n", encoding="utf-8")

    df = NapCsv(tmp_path, cot_bat_buoc=["gameid", "patch"], cot_chuoi=["patch"]).doc()

    assert list(df["gameid"]) == ["g1", "g2"]


def test_nap_csv_loi_khi_khong_tim_thay_hoac_rong_hoac_thieu_cot(tmp_path: Path) -> None:
    with pytest.raises(KhongTimThayNguonError):
        NapCsv(tmp_path / "khong_ton_tai.csv", cot_bat_buoc=["gameid"]).doc()

    with pytest.raises(KhongTimThayNguonError):
        NapCsv(tmp_path, cot_bat_buoc=["gameid"]).doc()

    tep_rong = tmp_path / "rong.csv"
    tep_rong.write_text("gameid,patch\n", encoding="utf-8")
    with pytest.raises(BangRongError):
        NapCsv(tep_rong, cot_bat_buoc=["gameid"]).doc()

    tep_thieu = tmp_path / "thieu.csv"
    tep_thieu.write_text("gameid\ng1\n", encoding="utf-8")
    with pytest.raises(ThieuCotError):
        NapCsv(tep_thieu, cot_bat_buoc=["gameid", "patch"]).doc()


def test_nap_json_mot_tep_va_thu_muc_bo_qua_bien_the(tmp_path: Path) -> None:
    tep_1 = tmp_path / "16.1.1.json"
    tep_1.write_text(
        json.dumps(
            _tao_json_tuong(
                "16.1.1",
                {
                    "Aatrox": _mau_tuong("Aatrox", "Aatrox", ["Fighter"], defense=4),
                    "Ahri": _mau_tuong("Ahri", "Ahri", ["Mage", "Assassin"], defense=3),
                    "Jade_Ahri": _mau_tuong("Jade_Ahri", "Ahri", ["Mage", "Assassin"], defense=9),
                },
            )
        ),
        encoding="utf-8",
    )

    df = NapJson(tmp_path).doc()

    assert len(df) == 2
    aatrox = df.loc[df["id"] == "Aatrox"].iloc[0]
    assert aatrox["defense"] == 4
    assert aatrox["patch"] == "16.1"
    assert aatrox["tag_1"] == "Fighter"
    assert pd.isna(aatrox["tag_2"])

    ahri = df.loc[df["id"] == "Ahri"].iloc[0]
    assert ahri["tags"] == "Mage | Assassin"
    assert ahri["tag_1"] == "Mage"
    assert ahri["tag_2"] == "Assassin"


def test_nap_json_loi_khi_khong_tim_thay_hoac_rong(tmp_path: Path) -> None:
    with pytest.raises(KhongTimThayNguonError):
        NapJson(tmp_path / "khong_ton_tai.json").doc()

    tep_rong = tmp_path / "rong.json"
    tep_rong.write_text(json.dumps({"version": "16.1.1", "data": {}}), encoding="utf-8")
    with pytest.raises(BangRongError):
        NapJson(tep_rong).doc()


def test_nap_du_lieu_ghep_csv_va_json(tmp_path: Path) -> None:
    thu_muc_raw = tmp_path / "raw"
    thu_muc_dd = tmp_path / "external" / "datadragon" / "champion"
    thu_muc_raw.mkdir(parents=True)
    thu_muc_dd.mkdir(parents=True)

    (thu_muc_raw / "matches.csv").write_text(
        "gameid,league,patch,position,champion,result\n"
        "g1,LCK,16.10,top,Aatrox,1\n"
        "g1,LCK,16.10,team,,1\n",
        encoding="utf-8",
    )
    (thu_muc_dd / "16.10.1.json").write_text(
        json.dumps(
            _tao_json_tuong(
                "16.10.1",
                {"Aatrox": _mau_tuong("Aatrox", "Aatrox", ["Fighter", "Tank"])},
            )
        ),
        encoding="utf-8",
    )

    df = nap_du_lieu(tmp_path)

    assert len(df) == 2
    dong_tuong = df.loc[df["position"] == "top"].iloc[0]
    assert dong_tuong["champion_id"] == "Aatrox"
    assert dong_tuong["tag_1"] == "Fighter"
    assert dong_tuong["tag_2"] == "Tank"

    dong_team = df.loc[df["position"] == "team"].iloc[0]
    assert pd.isna(dong_team["tag_1"])


def test_nap_du_lieu_doi_chieu_champion_id_va_giu_dong_partial(tmp_path: Path) -> None:
    thu_muc_raw = tmp_path / "raw"
    thu_muc_dd = tmp_path / "external" / "datadragon" / "champion"
    thu_muc_raw.mkdir(parents=True)
    thu_muc_dd.mkdir(parents=True)

    (thu_muc_raw / "matches.csv").write_text(
        "gameid,datacompleteness,league,patch,position,champion,result\n"
        "g1,complete,LCK,16.10,bot,Kaisa,1\n"
        "g2,partial,LCK,16.10,jng,MonkeyKing,0\n",
        encoding="utf-8",
    )
    (thu_muc_dd / "16.10.1.json").write_text(
        json.dumps(
            _tao_json_tuong(
                "16.10.1",
                {
                    "Kaisa": _mau_tuong("Kaisa", "Kai'Sa", ["Marksman"]),
                    "MonkeyKing": _mau_tuong("MonkeyKing", "Wukong", ["Fighter", "Tank"]),
                },
            )
        ),
        encoding="utf-8",
    )

    df = nap_du_lieu(tmp_path)

    assert len(df) == 2
    assert df["champion"].tolist() == ["Kai'Sa", "Wukong"]
    assert df["champion_id"].tolist() == ["Kaisa", "MonkeyKing"]
    assert df.loc[1, "tag_1"] == "Fighter"


def test_nap_du_lieu_khong_tim_thay_nguon(tmp_path: Path) -> None:
    with pytest.raises(KhongTimThayNguonError):
        nap_du_lieu(tmp_path / "khong_ton_tai")


def test_nap_du_lieu_bang_rong_va_thieu_cot(tmp_path: Path) -> None:
    thu_muc_raw = tmp_path / "raw"
    thu_muc_dd = tmp_path / "external" / "datadragon" / "champion"
    thu_muc_raw.mkdir(parents=True)
    thu_muc_dd.mkdir(parents=True)
    (thu_muc_dd / "16.1.1.json").write_text(
        json.dumps(_tao_json_tuong("16.1.1", {"Ahri": _mau_tuong("Ahri", "Ahri", ["Mage"])})),
        encoding="utf-8",
    )

    tep_csv = thu_muc_raw / "matches.csv"
    tep_csv.write_text("gameid,league,patch,position,champion,result\n", encoding="utf-8")
    with pytest.raises(BangRongError):
        nap_du_lieu(tmp_path)

    tep_csv.write_text("gameid,league\ng1,LCK\n", encoding="utf-8")
    with pytest.raises(ThieuCotError):
        nap_du_lieu(tmp_path)


def test_nap_du_lieu_bao_loi_khoa_trung(tmp_path: Path) -> None:
    thu_muc_raw = tmp_path / "raw"
    thu_muc_dd = tmp_path / "external" / "datadragon" / "champion"
    thu_muc_raw.mkdir(parents=True)
    thu_muc_dd.mkdir(parents=True)

    (thu_muc_raw / "matches.csv").write_text(
        "gameid,league,patch,position,champion,result\n"
        "g1,LCK,16.1,mid,Ahri,1\n",
        encoding="utf-8",
    )
    (thu_muc_dd / "16.1.1.json").write_text(
        json.dumps(
            _tao_json_tuong(
                "16.1.1",
                {
                    "Ahri": _mau_tuong("Ahri", "Ahri", ["Mage"]),
                    "AhriAlt": _mau_tuong("AhriAlt", "Ahri", ["Assassin"]),
                },
            )
        ),
        encoding="utf-8",
    )

    with pytest.raises(KhoaTrungError):
        nap_du_lieu(tmp_path)
