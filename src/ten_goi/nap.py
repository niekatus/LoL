"""Nap du lieu: lop truu tuong NguonDuLieu, cac lop con va ham nap."""
from __future__ import annotations

import logging
from abc import ABC, abstractmethod
from pathlib import Path

import pandas as pd

from .lop_co_so import BangRongError, KhongTimThayNguonError, ThieuCotError

nhat_ky = logging.getLogger(__name__)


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
            bang_tep = pd.read_csv(tep, dtype=dtype, low_memory=False)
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
        cac_tep = sorted(self.duong_dan.glob("*.csv"))
        if not cac_tep:
            raise KhongTimThayNguonError(f"Khong thay tep .csv tai {self.duong_dan}")
        return cac_tep


def nap_du_lieu(duong_dan: str | Path) -> pd.DataFrame:
    """Nap cac nguon du lieu tho va ghep thanh mot bang.

    Tham so:
        duong_dan: thu muc goc chua du lieu.

    Tra ve:
        Bang du lieu tho da ghep cac nguon.

    Ngoai le:
        ThieuCotError: khi mot nguon thieu cot bat buoc.
        KhoaTrungError: khi khoa ghep khong duy nhat.
    """
    raise NotImplementedError

import json

class NapJson(NguonDuLieu): 
    """đọc dữ liệu tướng từ json của data dragon"""
    def doc(self) -> pd.DataFrame:
        """trả về bảng các tướng trong tệp"""
        if not self.duong_dan.is_file():
            raise KhongTimThayNguonError(f"khong tim thay tep")

        with self.duong_dan.open(encoding="utf-8") as f:
            du_lieu = json.load(f)

        tuong = du_lieu["data"]
        if not tuong:
            raise BangRongError(f"{self.ten} khong co du lieu")

        ds = []
        for t in tuong.values():
            info = t['info']
            ds.append({
                'id': t['id'],
                'key': t['key'],
                'name': t['name'],
                'tags': " | ".join(t['tags']),
                'attack': info['attack'],
                'defense': info['attack'],
                'magic': info['magic'],
                'difficulty': info['difficulty']})
        bang = pd.DataFrame(ds)
        self.kiem_tra_cot(bang)
        return bang