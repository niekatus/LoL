"""Nap du lieu: lop truu tuong NguonDuLieu, cac lop con va ham nap."""
from __future__ import annotations

import json
import logging
from abc import ABC, abstractmethod
from pathlib import Path

import pandas as pd

from .lop_co_so import (
    BangRongError,
    KhongTimThayNguonError,
    KhoaTrungError,
    ThieuCotError,
)

nhat_ky = logging.getLogger(__name__)

COT_BAT_BUOC_CSV = ["gameid", "league", "patch", "position", "champion", "result"]
COT_BAT_BUOC_JSON = ["id", "name", "tags", "patch"]


def chuan_hoa_patch(chuoi: object) -> str | None:
    """Chuan hoa chuoi patch ve dang 'major.minor' (vi du '16.1.1' -> '16.1')."""
    if chuoi is None or (isinstance(chuoi, float) and pd.isna(chuoi)):
        return None
    phan = str(chuoi).strip().split(".")
    if len(phan) < 2 or not (phan[0].isdigit() and phan[1].isdigit()):
        return None
    return f"{int(phan[0])}.{int(phan[1])}"


class NguonDuLieu(ABC):
    """Giao dien chung cua moi nguon du lieu: doc ra mot bang, khong ghi tep."""

    def __init__(self, duong_dan: str | Path, cot_bat_buoc: list[str]) -> None:
        """Khoi tao nguon.

        Tham so:
            duong_dan: tep hoac thu muc chua du lieu cua nguon.
            cot_bat_buoc: cac cot bang doc ra phai co.
        """
        self.duong_dan = Path(duong_dan)
        self.cot_bat_buoc = list(cot_bat_buoc)

    @property
    def ten(self) -> str:
        """Ten ngan cua nguon, lay tu duong dan."""
        return self.duong_dan.name

    @abstractmethod
    def doc(self) -> pd.DataFrame:
        """Doc toan bo nguon thanh mot bang.

        Tra ve:
            Bang du lieu tho cua nguon nay.

        Ngoai le:
            KhongTimThayNguonError: khi khong co du lieu tai duong dan.
            BangRongError: khi doc ra bang khong co dong nao.
            ThieuCotError: khi bang thieu mot cot bat buoc.
        """

    def kiem_tra_cot(self, bang: pd.DataFrame) -> None:
        """Kiem tra bang co du cac cot bat buoc.

        Tham so:
            bang: bang vua doc.

        Ngoai le:
            ThieuCotError: khi thieu cot, thong bao nem ten tep va cot.
        """
        thieu = [c for c in self.cot_bat_buoc if c not in bang.columns]
        if thieu:
            raise ThieuCotError(f"{self.ten}: thieu cot {thieu}")

    def __repr__(self) -> str:
        return f"{type(self).__name__}({str(self.duong_dan)!r})"


class NapCsv(NguonDuLieu):
    """Nap mot tep CSV, hoac moi tep .csv trong mot thu muc roi noi doc lai."""

    def __init__(self, duong_dan: str | Path, cot_bat_buoc: list[str],
                 cot_chuoi: list[str] | None = None) -> None:
        """Khoi tao nguon CSV.

        Tham so:
            duong_dan: mot tep .csv hoac thu muc chua cac tep .csv.
            cot_bat_buoc: cac cot bang doc ra phai co.
            cot_chuoi: cac cot phai doc o dang chuoi (vi du patch).
        """
        super().__init__(duong_dan, cot_bat_buoc)
        self.cot_chuoi = list(cot_chuoi or [])

    def doc(self) -> pd.DataFrame:
        """Doc cac tep CSV, giu cot_chuoi o dang chuoi, noi doc theo thu tu ten.

        Tra ve:
            Bang noi tu moi tep CSV cua nguon.

        Ngoai le:
            KhongTimThayNguonError: khi khong co tep .csv nao.
            BangRongError: khi tong so dong bang khong.
            ThieuCotError: khi bang thieu mot cot bat buoc.
        """
        cac_tep = self._liet_ke_tep()
        dtype = {c: str for c in self.cot_chuoi}
        cac_bang = []
        for tep in cac_tep:
            try:
                bang_tep = pd.read_csv(tep, dtype=dtype, low_memory=False)
            except pd.errors.EmptyDataError as exc:
                raise BangRongError(f"{tep.name}: tep rong") from exc
            nhat_ky.info("doc %s: %d dong", tep.name, len(bang_tep))
            cac_bang.append(bang_tep)
        bang = pd.concat(cac_bang, ignore_index=True)
        if bang.empty:
            raise BangRongError(f"{self.ten}: khong co dong nao")
        self.kiem_tra_cot(bang)
        return bang

    def _liet_ke_tep(self) -> list[Path]:
        """Liet ke cac tep .csv cua nguon, sap theo ten."""
        if self.duong_dan.is_file():
            return [self.duong_dan]
        if not self.duong_dan.is_dir():
            raise KhongTimThayNguonError(f"Khong thay tep .csv tai {self.duong_dan}")
        cac_tep = sorted(self.duong_dan.glob("*.csv"))
        if not cac_tep:
            raise KhongTimThayNguonError(f"Khong thay tep .csv tai {self.duong_dan}")
        return cac_tep


class NapJson(NguonDuLieu):
    """Doc du lieu tuong tu mot tep JSON hoac thu muc cac tep JSON cua Data Dragon."""

    def __init__(
        self,
        duong_dan: str | Path,
        cot_bat_buoc: list[str] | None = None,
        bo_qua_bien_the: bool = True,
    ) -> None:
        super().__init__(duong_dan, cot_bat_buoc if cot_bat_buoc is not None else COT_BAT_BUOC_JSON)
        self.bo_qua_bien_the = bo_qua_bien_the

    def _liet_ke_tep(self) -> list[Path]:
        """Liet ke cac tep .json cua nguon, sap theo ten."""
        if self.duong_dan.is_file():
            return [self.duong_dan]
        if not self.duong_dan.is_dir():
            raise KhongTimThayNguonError(f"Khong thay tep .json tai {self.duong_dan}")
        cac_tep = sorted(self.duong_dan.glob("*.json"))
        if not cac_tep:
            raise KhongTimThayNguonError(f"Khong thay tep .json tai {self.duong_dan}")
        return cac_tep

    def doc(self) -> pd.DataFrame:
        """Tra ve bang cac tuong trong mot hoac nhieu tep JSON Data Dragon."""
        cac_tep = self._liet_ke_tep()
        ds = []
        for tep in cac_tep:
            with tep.open(encoding="utf-8") as f:
                du_lieu = json.load(f)

            tuong = du_lieu.get("data", {})
            if not tuong:
                continue

            version = str(du_lieu.get("version", tep.stem))
            patch = chuan_hoa_patch(version)

            for t in tuong.values():
                champ_id = str(t.get("id", ""))
                if self.bo_qua_bien_the and "_" in champ_id:
                    continue
                info = t.get("info", {})
                tags = list(t.get("tags", []))
                ds.append({
                    "id": champ_id,
                    "key": t.get("key"),
                    "name": t.get("name"),
                    "version": version,
                    "patch": patch,
                    "tags": " | ".join(tags),
                    "tag_1": tags[0] if len(tags) > 0 else None,
                    "tag_2": tags[1] if len(tags) > 1 else None,
                    "attack": info.get("attack"),
                    "defense": info.get("defense"),
                    "magic": info.get("magic"),
                    "difficulty": info.get("difficulty"),
                })

        if not ds:
            raise BangRongError(f"{self.ten}: khong co du lieu")

        bang = pd.DataFrame(ds)
        self.kiem_tra_cot(bang)
        return bang


def _xac_dinh_thu_muc_nguon(duong_dan: Path) -> tuple[Path, Path]:
    """Xac dinh thu muc raw CSV va thu muc champion JSON tu thu muc goc du lieu."""
    if (duong_dan / "raw").exists():
        thu_muc_raw = duong_dan / "raw"
        thu_muc_dd = duong_dan / "external" / "datadragon" / "champion"
    elif (duong_dan / "data" / "raw").exists():
        thu_muc_raw = duong_dan / "data" / "raw"
        thu_muc_dd = duong_dan / "data" / "external" / "datadragon" / "champion"
    else:
        raise KhongTimThayNguonError(f"Khong tim thay thu muc du lieu tai {duong_dan}")

    if not thu_muc_dd.exists():
        raise KhongTimThayNguonError(f"Khong tim thay thu muc Data Dragon tai {thu_muc_dd}")
    return thu_muc_raw, thu_muc_dd


def nap_du_lieu(duong_dan: str | Path) -> pd.DataFrame:
    """Nap cac nguon du lieu tho va ghep thanh mot bang.

    Tham so:
        duong_dan: thu muc goc chua du lieu (thu muc `data/` hoac thu muc goc du an).

    Tra ve:
        Bang du lieu tho da ghep cac nguon.

    Ngoai le:
        KhongTimThayNguonError: khi khong tim thay thu muc hoac tep nguon.
        BangRongError: khi mot nguon khong co dong nao.
        ThieuCotError: khi mot nguon thieu cot bat buoc.
        KhoaTrungError: khi khoa ghep khong duy nhat.
    """
    goc = Path(duong_dan)
    thu_muc_raw, thu_muc_dd = _xac_dinh_thu_muc_nguon(goc)

    bang_tran = NapCsv(
        thu_muc_raw,
        cot_bat_buoc=COT_BAT_BUOC_CSV,
        cot_chuoi=["patch"],
    ).doc()
    bang_tuong = NapJson(
        thu_muc_dd,
        cot_bat_buoc=COT_BAT_BUOC_JSON,
    ).doc()

    if bang_tuong.duplicated(subset=["name", "patch"]).any():
        raise KhoaTrungError("Khoa ghep (name, patch) trong Data Dragon khong duy nhat")

    cot_patch = bang_tran["patch"]
    patch_da_chuan_hoa = {
        patch: chuan_hoa_patch(patch)
        for patch in cot_patch.dropna().unique()
    }
    bang_tran["_patch_chuan"] = cot_patch.map(patch_da_chuan_hoa)

    bang_tuong_ghep = bang_tuong[["name", "patch", "id", "tags", "tag_1", "tag_2"]].rename(
        columns={"patch": "_patch_chuan", "id": "champion_id"}
    )

    bang_ghep = bang_tran.merge(
        bang_tuong_ghep,
        how="left",
        left_on=["champion", "_patch_chuan"],
        right_on=["name", "_patch_chuan"],
        validate="many_to_one",
    )
    return bang_ghep.drop(columns=["_patch_chuan", "name"])
