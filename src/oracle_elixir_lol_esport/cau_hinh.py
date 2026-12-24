"""Doc va kiem tra cau_hinh.yaml, sau do cung cap cac gia tri cho phan con lai cua chuong trinh."""
from __future__ import annotations

import re
from dataclasses import dataclass
from pathlib import Path, PureWindowsPath
from typing import Any, Iterable

import yaml

from .lop_co_so import CauHinhError

MUC_BAT_BUOC = {
    "project": ["name", "season"],
    "paths": ["raw_data", "external_data", "interim_data", "processed_data",
              "figures", "tables", "summary", "log_file"],
    "data_sources": ["oracle_elixir", "data_dragon"],
    "column_mapping": ["match_id", "league", "patch", "champion_name", "position",
                       "win_result", "ban_column", "champion_class_1",
                       "champion_class_2", "match_date"],
    "data_join": ["champion_key", "patch_key", "join_type"],
    "analysis": ["random_seed", "pick_rate", "ban_rate", "win_rate_by_position",
                 "pick_composition_deviation", "match_composition_deviation"],
    "adjust_impact": ["enabled", "event_source", "patch_events", "tracked_metrics",
                      "comparison", "grouping"],
    "visualization": ["format", "dpi", "figsize", "charts"],
}
SU_KIEN_HOP_LE = {"buff", "nerf", "adjustment"}
CHI_SO_HOP_LE = {"win_rate", "pick_rate", "ban_rate"}
MAU_SO_PICK_BAN_HOP_LE = {"games", "slots"}
LOAI_BIEU_DO_HOP_LE = {"bar", "barh", "stacked_bar", "line", "heatmap", "hist", "boxplot"}
SO_BIEU_DO_TOI_DA = 12
DPI_TOI_THIEU = 150
VI_TRI_HOP_LE_MAC_DINH = {"top", "jng", "mid", "bot", "sup", "team"}
ANH_XA_VI_TRI_MAC_DINH = {
    "top": "top",
    "jng": "jng",
    "jungle": "jng",
    "jg": "jng",
    "mid": "mid",
    "middle": "mid",
    "bot": "bot",
    "adc": "bot",
    "sup": "sup",
    "support": "sup",
    "team": "team",
}


@dataclass(frozen=True)
class DuongDanDuAn:
    """Tat ca duong dan dau vao va dau ra cua du an, da duoc phan giai theo thu muc goc."""

    du_lieu_tho: Path
    du_lieu_ngoai: Path
    trung_gian: Path
    da_xu_ly: Path
    hinh: Path
    bang: Path
    tom_tat: Path
    nhat_ky: Path


class QuanLyCauHinh:
    """Doc tep cau hinh YAML, kiem tra mot lan va cung cap cac gia tri da dinh kieu."""

    def __init__(self, duong_dan: str | Path) -> None:
        """Doc va kiem tra tep cau hinh.

        Tham so:
            duong_dan: duong dan toi cau_hinh.yaml.

        Ngoai le:
            CauHinhError: khi tep bi thieu, khong doc duoc hoac khong hop le.
        """
        self.duong_dan = Path(duong_dan)
        if not self.duong_dan.is_file():
            raise CauHinhError(f"Khong tim thay tep cau hinh: {self.duong_dan}")
        try:
            noi_dung = yaml.safe_load(self.duong_dan.read_text(encoding="utf-8"))
        except (OSError, yaml.YAMLError) as exc:
            raise CauHinhError(f"Khong doc duoc {self.duong_dan}: {exc}") from exc
        if not isinstance(noi_dung, dict):
            raise CauHinhError(f"{self.duong_dan}: noi dung YAML phai la anh xa (mapping)")
        self._noi_dung: dict[str, Any] = noi_dung
        self._kiem_tra()

    def __repr__(self) -> str:
        """Tra ve chuoi mo ta tep cau hinh dang su dung."""
        return f"QuanLyCauHinh({str(self.duong_dan)!r})"

    @classmethod
    def mac_dinh(cls) -> QuanLyCauHinh:
        """Doc tep cau_hinh.yaml o thu muc hien hanh hoac thu muc goc du an.

        Tra ve:
            Doi tuong QuanLyCauHinh da kiem tra hop le.

        Ngoai le:
            CauHinhError: khi khong tim thay hoac tep cau hinh khong hop le.
        """
        tep_hien_hanh = Path("cau_hinh.yaml")
        if tep_hien_hanh.is_file():
            return cls(tep_hien_hanh)
        return cls(Path(__file__).resolve().parents[2] / "cau_hinh.yaml")

    # ------------------------------------------------------------------ validation
    def _loi(self, thong_bao: str) -> CauHinhError:
        """Tao ngoai le kem theo ten cua tep cau hinh."""
        return CauHinhError(f"{self.duong_dan}: {thong_bao}")

    def _kiem_tra(self) -> None:
        """Kiem tra cac khoa bat buoc, duong dan tuong doi, kieu du lieu va gia tri hop le."""
        for muc, khoa_can in MUC_BAT_BUOC.items():
            noi_dung = self._noi_dung.get(muc)
            if not isinstance(noi_dung, dict):
                raise self._loi(f"missing or invalid section '{muc}'")
            for khoa in khoa_can:
                if khoa not in noi_dung:
                    raise self._loi(f"missing key '{muc}.{khoa}'")
        for ten, gia_tri in self._noi_dung["paths"].items():
            self._kiem_tra_duong_dan(f"paths.{ten}", gia_tri)
        self._kiem_tra_nguon_trung_lap()
        self._kiem_tra_gia_tri()

    def _kiem_tra_duong_dan(self, ten: str, gia_tri: Any) -> None:
        """Duong dan phai la chuoi tuong doi khong chua '..' (khong dung duong dan tuyet doi)."""
        if not isinstance(gia_tri, str) or not gia_tri.strip():
            raise self._loi(f"'{ten}' must be a non-empty string")
        if (Path(gia_tri).is_absolute() or PureWindowsPath(gia_tri).is_absolute()
                or ".." in Path(gia_tri).parts):
            raise self._loi(f"'{ten}' must be a relative path inside the project: {gia_tri}")

    @staticmethod
    def _chuan(duong_dan: str) -> str:
        """Chuan hoa chuoi duong dan de 'a/b/' va 'a/b' duoc xem la giong nhau."""
        return Path(duong_dan).as_posix().rstrip("/")

    def _kiem_tra_nguon_trung_lap(self) -> None:
        """data_sources lap lai hai duong dan; chung phai khop voi muc 'paths'."""
        nguon = self._noi_dung["data_sources"]
        cap = (("oracle_elixir", "path", "raw_data"),
               ("data_dragon", "directory", "external_data"))
        for ten_nguon, khoa, khoa_paths in cap:
            gia_tri = nguon[ten_nguon].get(khoa) if isinstance(nguon[ten_nguon], dict) else None
            if gia_tri is None:
                raise self._loi(f"missing key 'data_sources.{ten_nguon}.{khoa}'")
            self._kiem_tra_duong_dan(f"data_sources.{ten_nguon}.{khoa}", gia_tri)
            if self._chuan(gia_tri) != self._chuan(self._noi_dung["paths"][khoa_paths]):
                raise self._loi(f"data_sources.{ten_nguon}.{khoa} differs from "
                                f"paths.{khoa_paths}; keep one value in both places")

    def _kiem_tra_gia_tri(self) -> None:
        """Kiem tra kieu du lieu, pham vi va gia tri hop le cua cac thiet lap phan tich."""
        nd = self._noi_dung
        for ten, gia_tri in (("project.season", nd["project"]["season"]),
                             ("analysis.random_seed", nd["analysis"]["random_seed"])):
            if not isinstance(gia_tri, int) or isinstance(gia_tri, bool):
                raise self._loi(f"'{ten}' must be an integer")
        if nd["data_join"]["join_type"] != "left":
            raise self._loi("data_join.join_type must be 'left' (an inner join would drop rows)")
        vis = nd["visualization"]
        if vis["format"] != "png":
            raise self._loi("visualization.format must be 'png'")
        if not isinstance(vis["dpi"], int) or vis["dpi"] < DPI_TOI_THIEU:
            raise self._loi(f"visualization.dpi must be an integer >= {DPI_TOI_THIEU}")
        charts = vis["charts"]
        if not isinstance(charts, dict) or not 1 <= len(charts) <= SO_BIEU_DO_TOI_DA:
            raise self._loi(f"visualization.charts needs 1 to {SO_BIEU_DO_TOI_DA} entries")
        for ten, loai in charts.items():
            if loai not in LOAI_BIEU_DO_HOP_LE:
                raise self._loi(f"visualization.charts.{ten}: '{loai}' is not one of "
                                f"{sorted(LOAI_BIEU_DO_HOP_LE)}")
        ap = nd["adjust_impact"]
        if not isinstance(ap["enabled"], bool):
            raise self._loi("adjust_impact.enabled must be boolean")
        nguon_su_kien = ap["event_source"]
        if not isinstance(nguon_su_kien, dict):
            raise self._loi("adjust_impact.event_source must be a mapping")
        self._kiem_tra_duong_dan("adjust_impact.event_source.path", nguon_su_kien.get("path"))
        if nguon_su_kien.get("format") != "csv":
            raise self._loi("adjust_impact.event_source.format must be 'csv'")
        for khoa, hop_le in (("patch_events", SU_KIEN_HOP_LE), ("tracked_metrics", CHI_SO_HOP_LE)):
            gia_tri = ap.get(khoa)
            if not isinstance(gia_tri, list) or not gia_tri or not set(gia_tri) <= hop_le:
                raise self._loi(f"adjust_impact.{khoa} must be a non-empty subset "
                                f"of {sorted(hop_le)}")
        ss = ap["comparison"]
        if not isinstance(ss, dict) or ss.get("method") != "pre_vs_post_patch":
            raise self._loi("adjust_impact.comparison.method must be 'pre_vs_post_patch'")
        for khoa in ("patches_before", "patches_after", "min_games"):
            if not isinstance(ss.get(khoa), int) or isinstance(ss.get(khoa), bool) or ss[khoa] < 1:
                raise self._loi(f"adjust_impact.comparison.{khoa} must be an integer >= 1")
        mau_so = ss.get("pick_ban_denominator", "games")
        if mau_so not in MAU_SO_PICK_BAN_HOP_LE:
            raise self._loi(
                f"adjust_impact.comparison.pick_ban_denominator must be one of "
                f"{sorted(MAU_SO_PICK_BAN_HOP_LE)}"
            )
        if nd["analysis"]["pick_composition_deviation"].get("metric") != "total_variation_distance":
            raise self._loi("analysis.pick_composition_deviation.metric: only "
                            "'total_variation_distance' is supported")
        match_dev = nd["analysis"]["match_composition_deviation"]
        if match_dev.get("metric") != "total_variation_distance":
            raise self._loi("analysis.match_composition_deviation.metric: only "
                            "'total_variation_distance' is supported")
        for khoi in ("win_rate_by_position", "pick_composition_deviation"):
            nguong = nd["analysis"][khoi].get("min_games")
            if not isinstance(nguong, int) or isinstance(nguong, bool) or nguong < 1:
                raise self._loi(f"analysis.{khoi}.min_games must be an integer >= 1")

    # --------------------------------------------------------------------- access
    @property
    def du_lieu(self) -> dict[str, Any]:
        """Tra ve ban sao cua cau hinh de trang thai noi bo khong bi chinh sua."""
        return dict(self._noi_dung)

    @property
    def seed(self) -> int:
        """Hat giong ngau nhien duoc dung bat cu khi nao co yeu to ngau nhien."""
        return int(self._noi_dung["analysis"]["random_seed"])

    @property
    def mua_giai(self) -> int:
        """Mua giai duoc phan tich (vi du 2026)."""
        return int(self._noi_dung["project"]["season"])

    @property
    def goc_du_an(self) -> Path:
        """Thu muc goc cua du an: thu muc chua cau_hinh.yaml."""
        return self.duong_dan.resolve().parent

    @property
    def duong_dan_du_an(self) -> DuongDanDuAn:
        """Moi duong dan cua du an, da duoc phan giai theo thu muc goc."""
        p = self._noi_dung["paths"]
        goc = self.goc_du_an
        return DuongDanDuAn(
            du_lieu_tho=goc / p["raw_data"], du_lieu_ngoai=goc / p["external_data"],
            trung_gian=goc / p["interim_data"], da_xu_ly=goc / p["processed_data"],
            hinh=goc / p["figures"], bang=goc / p["tables"],
            tom_tat=goc / p["summary"], nhat_ky=goc / p["log_file"])

    @property
    def dpi(self) -> int:
        """Do phan giai cua cac bieu do duoc luu."""
        return int(self._noi_dung["visualization"]["dpi"])

    @property
    def kich_thuoc_hinh(self) -> tuple[float, float]:
        """Kich thuoc bieu do tinh bang inch duoi dang (chieu_rong, chieu_cao)."""
        kich_thuoc = self._noi_dung["visualization"]["figsize"]
        return float(kich_thuoc["width"]), float(kich_thuoc["height"])

    @property
    def nguong_van_vi_tri(self) -> int:
        """So van toi thieu cho moi cap (lop tuong, vi tri) khi xet ty le thang."""
        return int(self._noi_dung["analysis"]["win_rate_by_position"]["min_games"])

    @property
    def nguong_van_lech(self) -> int:
        """So van toi thieu cua moi giai dau khi so sanh do lech co cau chon tuong."""
        return int(self._noi_dung["analysis"]["pick_composition_deviation"]["min_games"])

    @property
    def dung_ca_hai_lop(self) -> bool:
        """Co tinh ca lop thu hai (tag_2) cua tuong khi tong hop theo lop hay khong."""
        return bool(self._noi_dung["data_join"].get("use_both_class_tags", True))

    @property
    def chi_giu_complete(self) -> bool:
        """Co loc giu cac ban ghi co trang thai du lieu day du hay khong."""
        lam_sach_cfg = self._noi_dung.get("cleaning", {})
        if isinstance(lam_sach_cfg, dict):
            return bool(lam_sach_cfg.get("only_complete_matches", True))
        return True

    @property
    def gia_tri_complete(self) -> str:
        """Gia tri danh dau ban ghi day du trong cot datacompleteness."""
        lam_sach_cfg = self._noi_dung.get("cleaning", {})
        if isinstance(lam_sach_cfg, dict):
            return str(lam_sach_cfg.get("complete_value", "complete")).strip().lower()
        return "complete"

    @property
    def vi_tri_hop_le(self) -> set[str]:
        """Tap ten vi tri thi dau hop le sau chuan hoa."""
        lam_sach_cfg = self._noi_dung.get("cleaning", {})
        if isinstance(lam_sach_cfg, dict) and isinstance(lam_sach_cfg.get("valid_positions"), list):
            return {str(v).strip().lower() for v in lam_sach_cfg["valid_positions"]}
        return set(VI_TRI_HOP_LE_MAC_DINH)

    @property
    def anh_xa_vi_tri(self) -> dict[str, str]:
        """Bang chuan hoa ten vi tri thi dau tu cau hinh."""
        lam_sach_cfg = self._noi_dung.get("cleaning", {})
        if isinstance(lam_sach_cfg, dict) and isinstance(
            lam_sach_cfg.get("position_aliases"), dict
        ):
            return {
                str(k).strip().lower(): str(v).strip().lower()
                for k, v in lam_sach_cfg["position_aliases"].items()
            }
        return dict(ANH_XA_VI_TRI_MAC_DINH)

    @property
    def so_nhom_hist(self) -> int:
        """So nhom (bins) cho bieu do phan bo do lech tran dau."""
        khoi = self._noi_dung["analysis"].get("match_composition_deviation", {})
        if isinstance(khoi, dict) and "histogram_bins" in khoi:
            return max(1, int(khoi["histogram_bins"]))
        return 20

    @property
    def bat_phan_tich_patch(self) -> bool:
        """Kiem tra xem phan tich tac dong buff/nerf theo patch co duoc bat hay khong."""
        return bool(self._noi_dung["adjust_impact"].get("enabled", False))

    @property
    def duong_dan_su_kien_patch(self) -> Path:
        """Duong dan toi tep CSV su kien buff/nerf da phan giai theo thu muc goc."""
        duong_dan = self._noi_dung["adjust_impact"]["event_source"]["path"]
        return self.goc_du_an / str(duong_dan)

    @property
    def nguong_van_patch(self) -> int:
        """So tran toi thieu trong moi cua so khi so sanh truoc va sau patch."""
        return int(self._noi_dung["adjust_impact"]["comparison"]["min_games"])

    @property
    def mau_so_pick_ban(self) -> str:
        """Cach tinh mau so cho pick_rate va ban_rate theo patch ('games' hoac 'slots')."""
        return str(
            self._noi_dung["adjust_impact"]["comparison"].get("pick_ban_denominator", "games")
        )

    def cot(self, ten: str) -> str:
        """Anh xa ten cot logic (vi du 'league') sang ten cot thuc te trong du lieu.

        Tham so:
            ten: khoa trong column_mapping.

        Tra ve:
            Ten cot trong du lieu.

        Ngoai le:
            CauHinhError: khi khoa khong ton tai trong column_mapping.
        """
        anh_xa = self._noi_dung["column_mapping"]
        if ten not in anh_xa:
            raise self._loi(f"khong co khoa '{ten}' trong column_mapping")
        return str(anh_xa[ten])

    def cot_cam(self, cac_cot: Iterable[str]) -> list[str]:
        """Tim cac cot cam (ban1, ban2, ...) trong so cac cot thuc te cua du lieu.

        Tham so:
            cac_cot: danh sach ten cot cua bang.

        Tra ve:
            Cac cot cam theo thu tu so; so luong lay tu du lieu, khong gan cung.
        """
        mau = re.compile(rf"^{re.escape(self.cot('ban_column'))}(\d+)$")
        khop = [(int(m.group(1)), c) for c in cac_cot if (m := mau.match(c))]
        return [c for _, c in sorted(khop)]

    def bat(self, ten_phan_tich: str) -> bool:
        """Kiem tra xem mot khoi phan tich trong muc 'analysis' co duoc bat hay khong.

        Tham so:
            ten_phan_tich: ten khoi trong muc `analysis`.

        Tra ve:
            `True` neu khoi phan tich duoc bat, nguoc lai `False`.

        Ngoai le:
            CauHinhError: khi khoi phan tich khong ton tai trong cau hinh.
        """
        khoi = self._noi_dung["analysis"].get(ten_phan_tich)
        if not isinstance(khoi, dict):
            raise self._loi(f"khong co khoi phan tich '{ten_phan_tich}'")
        return bool(khoi.get("enabled", True))

    def lay(self, nhom: str, khoa: str | None = None, mac_dinh: Any = None) -> Any:
        """Tra ve mot muc, hoac mot khoa trong muc do.

        Tham so:
            nhom: ten nhom cau hinh cap mot.
            khoa: ten khoa trong nhom (tuy chon).
            mac_dinh: gia tri mac dinh neu khoa khong ton tai.

        Tra ve:
            Gia tri cau hinh tuong ung hoac `mac_dinh`.

        Ngoai le:
            CauHinhError: khi nhom khong phai dang anh xa.
        """
        muc = self._noi_dung.get(nhom, {})
        if not isinstance(muc, dict):
            raise self._loi(f"muc {nhom!r} phai la anh xa (mapping)")
        return muc.get(khoa, mac_dinh) if khoa else muc

    @staticmethod
    def tim_goc(duong_dan: str | Path) -> Path:
        """Tra ve thu muc goc cua du an tu mot duong dan thu muc hoac tep.

        Tham so:
            duong_dan: duong dan thu muc hoac tep.

        Tra ve:
            Thu muc goc tuong ung.
        """
        duong_dan = Path(duong_dan)
        return duong_dan if duong_dan.is_dir() else duong_dan.parent
