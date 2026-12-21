"""Lop dung chung: he thong ngoai le rieng cua chuong trinh."""
from __future__ import annotations


class LoiDuAn(Exception):
    """Lop goc cua moi ngoai le do chuong trinh chu dong phat ra."""


class ThieuCotError(LoiDuAn):
    """Bang du lieu thieu mot hoac nhieu cot bat buoc."""


class KhongTimThayNguonError(LoiDuAn):
    """Khong tim thay tep hoac thu muc du lieu nguon."""


class KhoaTrungError(LoiDuAn):
    """Khoa ghep o bang ben phai khong duy nhat, phep ghep se nhan dong."""


class BangRongError(LoiDuAn):
    """Bang du lieu khong co dong nao."""


class CotToanThieuError(LoiDuAn):
    """Mot cot bat buoc chi toan gia tri thieu."""


class CauHinhError(LoiDuAn):
    """Tep cau hinh cau_hinh.yaml bi thieu, khong doc duoc hoac khong hop le."""


class DuLieuKhongHopLeError(LoiDuAn):
    """Gia tri hoac trang thai du lieu khong hop le theo quy tac nghiep vu."""

