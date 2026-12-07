import os
import sys
import zipfile

import numpy as np
import pytest
from PIL import Image

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import core  # noqa: E402

cv2 = pytest.importorskip("cv2")


def cv2_matrix(text, ec="M"):
    """Fallback matrix generator for environments without the qrcode package."""
    im = cv2.QRCodeEncoder.create().encode(text)
    m = (im == 0)
    m = np.pad(m, 4, constant_values=False)
    return m.tolist()


try:
    import qrcode  # noqa: F401
    MATRIX = core.qr_matrix
except ImportError:
    MATRIX = cv2_matrix


def decode(img):
    arr = np.array(img.convert("L"))
    return cv2.QRCodeDetector().detectAndDecode(arr)[0]


def test_parse_lines():
    assert core.parse_lines(" A \r\n\r\nB\nA\n") == ["A", "B", "A"]
    assert core.parse_lines("") == []
    assert core.parse_lines("\n \n\t\n") == []


def test_safe_filename():
    assert core.safe_filename(1, "a/b:c", 5) == "0001_a_b_c.png"
    assert core.safe_filename(1, '\\/:*?"<>|', 5) == "0001.png"
    assert core.safe_filename(12345, "X", 20000) == "12345_X.png"
    long = core.safe_filename(1, "x" * 500, 5)
    assert len(long) <= 80 + 9
    assert core.safe_filename(3, "Hàng mẫu", 5) == "0003_Hàng mẫu.png"
    # Windows chokes on trailing dots/spaces
    assert core.safe_filename(1, "abc. ", 5) == "0001_abc.png"


def test_render_roundtrip_vietnamese():
    for text in ["ABC123", "Hàng mẫu số 3", "https://example.com/?a=1&b=2"]:
        img = core.render_qr(text, module_px=8, matrix_fn=MATRIX)
        assert decode(img) == text


def test_render_without_label_is_square():
    img = core.render_qr("ABC", module_px=4, label=False, matrix_fn=MATRIX)
    assert img.width == img.height


def test_long_label_wraps():
    text = "Đ" * 120 + " " + "x" * 180
    img = core.render_qr(text, module_px=4, matrix_fn=MATRIX)
    qr_only = core.render_qr(text, module_px=4, label=False, matrix_fn=MATRIX)
    assert img.width == qr_only.width
    assert img.height > qr_only.height + 40  # several wrapped lines


def test_export_zip(tmp_path):
    calls = []
    out = tmp_path / "qr.zip"
    n = core.export_zip(["A1", "B/2", "Hàng"], str(out),
                        progress=lambda d, t: calls.append((d, t)), matrix_fn=MATRIX)
    assert n == 3
    with zipfile.ZipFile(out) as z:
        names = z.namelist()
        assert names == ["0001_A1.png", "0002_B_2.png", "0003_Hàng.png"]
        with z.open(names[2]) as f:
            assert decode(Image.open(f)) == "Hàng"
    assert calls[-1] == (3, 3)


def test_export_zip_duplicates_get_unique_names(tmp_path):
    out = tmp_path / "d.zip"
    core.export_zip(["A", "A"], str(out), matrix_fn=MATRIX)
    with zipfile.ZipFile(out) as z:
        assert len(set(z.namelist())) == 2


def test_export_zip_cancel(tmp_path):
    out = tmp_path / "c.zip"
    n = core.export_zip(["A", "B", "C"], str(out), cancel=lambda: True, matrix_fn=MATRIX)
    assert n == 0


def test_too_long():
    assert not core.too_long("A" * 2331, "M")
    assert core.too_long("A" * 2332, "M")
    assert core.too_long("Đ" * 1200, "M")  # 2 bytes each in UTF-8 -> 2400 bytes
    assert not core.too_long("A" * 2953, "L")


def test_parse_lines_keeps_gs_separator():
    assert core.parse_lines("01\x1d17\r\nB") == ["01\x1d17", "B"]


def test_render_fits_target_width():
    long = "x" * 900
    img = core.render_qr(long, label=True, matrix_fn=MATRIX, target_width=170, max_lines=2)
    assert img.width <= 170
    short = core.render_qr("ABC", label=False, matrix_fn=MATRIX, target_width=170)
    assert 140 <= short.width <= 170
    assert decode(core.render_qr("Hàng", matrix_fn=MATRIX, target_width=170)) == "Hàng"


def test_decode_bytes():
    s = "Hàng mẫu\nABC"
    assert core.decode_bytes(s.encode("utf-16")) == s
    assert core.decode_bytes(s.encode("utf-8-sig")) == s
    assert core.decode_bytes(s.encode("utf-8")) == s
    assert core.decode_bytes("ABC".encode("cp1258")) == "ABC"
