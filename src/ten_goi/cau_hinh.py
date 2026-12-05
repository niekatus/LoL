from pathlib import Path
import yaml

class CauHinh:
    """quan ly tep cau_hinh.yaml"""
    KHOA = ("duong_dan", "nguong", "seed", "cot")
    def __init__(self, duong_dan_yaml: str | Path | None = None) -> None: #duong_dan_yaml accepts three possible types
        self.thu_muc_goc = Path(__file__).resolve().parents[2]
        if duong_dan_yaml is None:
            self.duong_dan_yaml = self.thu_muc_goc / "cau_hinh.yaml"
        else:
            self.duong_dan_yaml = Path(duong_dan_yaml)

        du_lieu = self._doc_yaml()
        self._kiem_tra_khoa(du_lieu)

        #chuyển duong_dan thành Path
        self.duong_dan = {}
        for ten, gia_tri in du_lieu["duong_dan"].items():
            duong_dan_du = self.thu_muc_goc / gia_tri
            self.duong_dan[ten] = duong_dan_du

        #ngưỡng lọc dữ liệu
        self.nguong = dict(du_lieu["nguong"])

        #seed tái lập kết quả
        self.seed = int(du_lieu["seed"])

        #Danh sách và quy ước cột
        self.cot = dict(du_lieu["cot"])

    def _doc_yaml(self) -> dict:
        if not self.duong_dan_yaml.exists():
            raise FileNotFoundError(f"Không tìm thấy tệp cấu hình: {self.duong_dan_yaml}")
        with self.duong_dan_yaml.open(encoding="utf-8") as f:
            noi_dung = yaml.safe_load(f)
        if not isinstance(noi_dung, dict):
            raise ValueError("`Nội dung cau_hinh.yaml không hợp lệ.")
        return noi_dung

    def _kiem_tra_khoa(self, du_lieu: dict) -> None:
        thieu = [k for k in self.KHOA if k not in du_lieu]
        if thieu:
            raise KeyError(f"Thiếu các mục bắt buộc trong cau_hinh.yaml: {thieu}")

    def lay_duong_dan(self, ten_khoa: str) -> Path:
        return self.duong_dan[ten_khoa]