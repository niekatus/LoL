"""Nap du lieu: lop truu tuong NguonDuLieu, cac lop con va bo nap ghep hai nguon."""
from __future__ import annotations

import json
import logging
from abc import ABC, abstractmethod
from pathlib import Path

import pandas as pd

from .cau_hinh import CauHinhError, QuanLyCauHinh
from .lop_co_so import (
    BangRongError,
    DuLieuKhongHopLeError,
    KhongTimThayNguonError,
    KhoaTrungError,
    ThieuCotError,
)

nhat_ky = logging.getLogger(__name__)

COT_BAT_BUOC_CSV = ["gameid", "league", "patch", "position", "champion", "result"]
COT_BAT_BUOC_JSON = ["id", "name", "tags", "patch"]


def chuan_hoa_patch(chuoi: object) -> str | None:
    """Chuan hoa chuoi patch ve dang 'major.minor' (vi du '16.1.1' -> '16.1').

    Tham so:
        chuoi: gia tri patch tho tu CSV hoac JSON.

    Tra ve:
        Chuoi 'major.minor' hoac None neu khong doc duoc hai so dau.
    """
    if chuoi is None or (isinstance(chuoi, float) and pd.isna(chuoi)):
        return None
    phan = str(chuoi).strip().split(".")
    if len(phan) < 2 or not (phan[0].isdigit() and phan[1].isdigit()):
        return None
    return f"{int(phan[0])}.{int(phan[1])}"


class NguonDuLieu(ABC):
    """Giao dien chung cua moi nguon du lieu: doc ra mot bang, khong ghi tep."""

    def __init__(self, duong_dan: str | Path, cot_bat_buoc: list[str]) -> None:
        """Khoi tao nguon du lieu.

        Tham so:
            duong_dan: tep hoac thu muc chua du lieu cua nguon.
            cot_bat_buoc: danh sach ten cot bang doc ra phai co.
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
            ThieuCotError: khi thieu cot, thong bao neu ro ten nguon va cot thieu.
        """
        thieu = [c for c in self.cot_bat_buoc if c not in bang.columns]
        if thieu:
            raise ThieuCotError(f"{self.ten}: thieu cot {thieu}")

    def __repr__(self) -> str:
        """Tra ve bieu dien van ban cua nguon du lieu."""
        return f"{type(self).__name__}({str(self.duong_dan)!r})"


class NapCsv(NguonDuLieu):
    """Nap mot tep CSV, hoac moi tep .csv trong mot thu muc roi noi doc lai."""

    def __init__(
        self,
        duong_dan: str | Path,
        cot_bat_buoc: list[str],
        cot_chuoi: list[str] | None = None,
    ) -> None:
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
        """Khoi tao nguon JSON Data Dragon.

        Tham so:
            duong_dan: mot tep .json hoac thu muc chua cac tep champion JSON.
            cot_bat_buoc: cac cot bat buoc phai co trong bang tuong doc ra.
            bo_qua_bien_the: bo qua cac khoa co dau `_` (bien the tuong trong Data Dragon).
        """
        super().__init__(
            duong_dan,
            cot_bat_buoc if cot_bat_buoc is not None else COT_BAT_BUOC_JSON,
        )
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
        """Doc cac tep champion JSON cua Data Dragon thanh bang thong tin tuong.

        Tra ve:
            Bang gom `id`, `key`, `name`, `version`, `patch`, `tags`, `tag_1`, `tag_2`
            va cac chi so co ban cua tuong theo tung ban cap nhat.

        Ngoai le:
            KhongTimThayNguonError: khi khong tim thay tep JSON nao.
            BangRongError: khi khong co ban ghi tuong nao trong cac tep JSON.
            ThieuCotError: khi bang doc ra thieu cot bat buoc.
        """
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


class NapSuKienPatch(NapCsv):
    """Nap tep CSV su kien buff/nerf/adjustment theo tuong va phien ban patch."""

    COT_CHUAN = ["champion_name", "event_patch", "event_type"]
    ANH_XA_COT = {
        "champion": "champion_name",
        "champion_name": "champion_name",
        "patch": "event_patch",
        "event_patch": "event_patch",
        "label": "event_type",
        "event_type": "event_type",
    }
    LOAI_HOP_LE = {"buff", "nerf", "adjustment"}

    def __init__(self, duong_dan: str | Path) -> None:
        """Khoi tao nguon su kien patch tu tep CSV.

        Tham so:
            duong_dan: duong dan toi tep CSV su kien patch.
        """
        super().__init__(
            duong_dan,
            cot_bat_buoc=[],
            cot_chuoi=["patch", "event_patch"],
        )

    def doc(self) -> pd.DataFrame:
        """Doc va chuan hoa bang su kien patch gom champion_name, event_patch, event_type.

        Tra ve:
            Bang su kien da chuan hoa ten cot, dinh dang patch va loai su kien.

        Ngoai le:
            KhongTimThayNguonError: khi khong tim thay tep CSV su kien.
            BangRongError: khi tep rong hoac khong con su kien hop le.
            ThieuCotError: khi thieu cot bat buoc sau anh xa ten cot.
            DuLieuKhongHopLeError: khi `event_type` chua gia tri ngoai tap hop le.
        """
        bang = super().doc()
        bang = bang.rename(
            columns={c: self.ANH_XA_COT[c] for c in bang.columns if c in self.ANH_XA_COT}
        ).copy()
        thieu = [c for c in self.COT_CHUAN if c not in bang.columns]
        if thieu:
            raise ThieuCotError(f"{self.ten}: thieu cot {thieu}")

        ket_qua = bang[self.COT_CHUAN].copy()
        ket_qua["champion_name"] = ket_qua["champion_name"].astype("string").str.strip()
        ket_qua["event_patch"] = ket_qua["event_patch"].map(chuan_hoa_patch)
        ket_qua["event_type"] = (
            ket_qua["event_type"]
            .astype("string")
            .str.strip()
            .str.lower()
            .replace({"adjust": "adjustment"})
        )
        ket_qua = ket_qua.dropna(subset=self.COT_CHUAN)
        ket_qua = ket_qua.loc[ket_qua["champion_name"].ne("")].copy()
        if ket_qua.empty:
            raise BangRongError(f"{self.ten}: khong co su kien patch hop le")

        sai = sorted(set(ket_qua["event_type"]) - self.LOAI_HOP_LE)
        if sai:
            raise DuLieuKhongHopLeError(f"{self.ten}: loai su kien khong hop le {sai}")

        return ket_qua.drop_duplicates(self.COT_CHUAN).reset_index(drop=True)


class BoNapDuLieu:
    """Dieu phoi nap va hop nhat hai nguon du lieu tran dau CSV va tuong JSON."""

    def __init__(self, nguon_tran: NguonDuLieu, nguon_tuong: NguonDuLieu) -> None:
        """Khoi tao bo nap hop nhat voi hai doi tuong nguon du lieu.

        Tham so:
            nguon_tran: nguon du lieu lich su tran dau (vi du NapCsv).
            nguon_tuong: nguon danh muc tuong (vi du NapJson).
        """
        self._nguon_tran = nguon_tran
        self._nguon_tuong = nguon_tuong

    def __repr__(self) -> str:
        """Tra ve bieu dien gom ca hai nguon du lieu dang chua."""
        return f"BoNapDuLieu(tran={self._nguon_tran!r}, tuong={self._nguon_tuong!r})"

    @staticmethod
    def _xac_dinh_thu_muc_nguon(duong_dan: Path) -> tuple[Path, Path]:
        """Xac dinh duong dan nguon CSV va thu muc champion JSON tu duong dan truyen vao."""
        if duong_dan.is_file() and duong_dan.suffix.lower() == ".csv":
            ung_vien = [
                duong_dan.parent.parent / "external" / "datadragon" / "champion",
                duong_dan.parent / "external" / "datadragon" / "champion",
            ]
            for thu_muc in ung_vien:
                if thu_muc.exists():
                    return duong_dan, thu_muc
            try:
                cau_hinh = QuanLyCauHinh.mac_dinh()
                thu_muc_cfg = cau_hinh.duong_dan_du_an.du_lieu_ngoai / "champion"
                if thu_muc_cfg.exists():
                    return duong_dan, thu_muc_cfg
            except CauHinhError:
                pass
            raise KhongTimThayNguonError(
                f"Khong tim thay thu muc Data Dragon tuong ung voi {duong_dan}"
            )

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

    @classmethod
    def tu_duong_dan(cls, duong_dan: str | Path) -> BoNapDuLieu:
        """Tao BoNapDuLieu tu thu muc goc du lieu hoac tep CSV.

        Tham so:
            duong_dan: thu muc `data/`, thu muc goc du an hoac tep `.csv`.

        Tra ve:
            Doi tuong BoNapDuLieu da gan nguon CSV va JSON tuong ung.

        Ngoai le:
            KhongTimThayNguonError: khi khong tim thay nguon hop le.
        """
        nguon_raw, thu_muc_dd = cls._xac_dinh_thu_muc_nguon(Path(duong_dan))
        return cls(
            nguon_tran=NapCsv(nguon_raw, cot_bat_buoc=COT_BAT_BUOC_CSV, cot_chuoi=["patch"]),
            nguon_tuong=NapJson(thu_muc_dd, cot_bat_buoc=COT_BAT_BUOC_JSON),
        )

    @staticmethod
    def _anh_xa_ten_tuong(bang_tuong: pd.DataFrame) -> dict[str, str]:
        """Tao tu dien chuan hoa ten tuong (ho tro ca id va chu thuong/hoa)."""
        anh_xa: dict[str, str] = {}
        for _, dong in bang_tuong.iterrows():
            ten_chuan = dong.get("name")
            ma_id = dong.get("id")
            if not isinstance(ten_chuan, str) or not ten_chuan.strip():
                continue
            ten_sach = ten_chuan.strip()
            anh_xa[ten_sach] = ten_sach
            anh_xa[ten_sach.casefold()] = ten_sach
            if isinstance(ma_id, str) and ma_id.strip():
                id_sach = ma_id.strip()
                anh_xa[id_sach] = ten_sach
                anh_xa[id_sach.casefold()] = ten_sach
        return anh_xa

    def ghep(self) -> pd.DataFrame:
        """Doc hai nguon va ghep trai bang tran dau voi danh muc tuong theo (champion, patch).

        Tra ve:
            Bang du lieu tho da bo sung cac cot `champion_id`, `tags`, `tag_1`, `tag_2`.

        Ngoai le:
            KhongTimThayNguonError: khi thieu tep hoac thu muc nguon.
            BangRongError: khi mot nguon khong co dong nao.
            ThieuCotError: khi mot nguon thieu cot bat buoc.
            KhoaTrungError: khi khoa ghep (name, patch) trong Data Dragon bi trung.
        """
        nhat_ky.info("Nap va ghep du lieu voi %r", self)
        bang_tran = self._nguon_tran.doc()
        bang_tuong = self._nguon_tuong.doc()

        if bang_tuong.duplicated(subset=["name", "patch"]).any():
            raise KhoaTrungError("Khoa ghep (name, patch) trong Data Dragon khong duy nhat")

        anh_xa_ten = self._anh_xa_ten_tuong(bang_tuong)
        ten_goc = bang_tran["champion"].astype("string").str.strip()
        ten_doi_chieu = ten_goc.map(
            lambda v: anh_xa_ten.get(v, anh_xa_ten.get(v.casefold(), v))
            if isinstance(v, str)
            else v
        )

        patch_chuan = {
            p: chuan_hoa_patch(p)
            for p in bang_tran["patch"].dropna().unique()
        }
        khoa_tran = pd.DataFrame(
            {
                "_ten_chuan": ten_doi_chieu,
                "_patch_chuan": bang_tran["patch"].map(patch_chuan),
            },
            index=bang_tran.index,
        )

        bang_tuong_ghep = bang_tuong[["name", "patch", "id", "tags", "tag_1", "tag_2"]].rename(
            columns={"name": "_ten_chuan", "patch": "_patch_chuan", "id": "champion_id"}
        )

        bang_ghep = pd.concat([bang_tran, khoa_tran], axis=1).merge(
            bang_tuong_ghep,
            how="left",
            on=["_ten_chuan", "_patch_chuan"],
            validate="many_to_one",
        )

        # Du phong cho dong tuyen thu co ten tuong khop theo danh muc nhung khac patch.
        la_dong_tuong = bang_ghep["_ten_chuan"].notna() & bang_ghep["_ten_chuan"].ne("")
        chua_khop = la_dong_tuong & bang_ghep["tag_1"].isna()
        if chua_khop.any():
            du_phong_tuong = (
                bang_tuong_ghep.dropna(subset=["_ten_chuan"])
                .drop_duplicates(subset=["_ten_chuan"], keep="last")
                .drop(columns=["_patch_chuan"])
            )
            bo_sung = bang_ghep.loc[chua_khop, ["_ten_chuan"]].merge(
                du_phong_tuong,
                on="_ten_chuan",
                how="left",
            )
            bo_sung.index = bang_ghep.index[chua_khop]
            for cot in ("champion_id", "tags", "tag_1", "tag_2"):
                bang_ghep.loc[chua_khop, cot] = bang_ghep.loc[chua_khop, cot].fillna(bo_sung[cot])

        so_doi_ten = int((ten_goc.notna() & ten_doi_chieu.ne(ten_goc)).sum())
        so_chua_khop_sau = int((la_dong_tuong & bang_ghep["tag_1"].isna()).sum())
        nhat_ky.info(
            "Ghep nguon xong: %d dong, doi chieu ten/id=%d, chua khop lop=%d",
            len(bang_ghep),
            so_doi_ten,
            so_chua_khop_sau,
        )

        if so_doi_ten > 0:
            bang_ghep["champion"] = ten_doi_chieu.where(
                ten_doi_chieu.notna(), bang_ghep["champion"]
            )

        return bang_ghep.drop(columns=["_ten_chuan", "_patch_chuan"])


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
    return BoNapDuLieu.tu_duong_dan(duong_dan).ghep()
