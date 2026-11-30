"""Nap du lieu: doc cac nguon tho va ghep thanh mot bang."""
from __future__ import annotations

from pathlib import Path

import pandas as pd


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
