from pathlib import Path
import yaml

class CauHinh:
    """quan ly tep cau_hinh.yaml"""
    KHOA = ("duong_dan", "nguong", "seed", "cot")
    def __init__(self, duong_dan_yaml: str | Path | None = None) -> None:
        