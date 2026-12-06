"""Lop dung chung: he thong ngoai le rieng cua chuong trinh."""
from __future__ import annotations


class LoiDuAn(Exception):
    """Lop goc cua moi ngoai le do chuong trinh chu dong phat ra."""


class ThieuCotError(LoiDuAn):
    """Bang du lieu thieu mot hoac nhieu cot bat buoc."""

class KhongTimThayNguonError(LoiDuAn):
    """Không tìm thấy tệp hoặc thư mục dữ liệu nguồn."""

class KhoaTrungError(LoiDuAn):
    """Khoa ghep o bang ben phai khong duy nhat, phep ghep se nhan dong."""


class BangRongError(LoiDuAn):
    """Bang du lieu khong co dong nao."""


class CotToanThieuError(LoiDuAn):
    """Mot cot bat buoc chi toan gia tri thieu."""

class CauHinhError(LoiDuAn):
    """cau_hinh.yaml is missing, unreadable or lacks a required key."""