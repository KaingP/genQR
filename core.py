"""genQR core: parsing, QR rendering with labels, and ZIP export (no GUI)."""
import io
import os
import re
import zipfile
from functools import lru_cache

from PIL import Image, ImageDraw, ImageFont

FONT_CANDIDATES = [
    r"C:\Windows\Fonts\arial.ttf",
    r"C:\Windows\Fonts\segoeui.ttf",
    r"C:\Windows\Fonts\tahoma.ttf",
    "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
    "/Library/Fonts/Arial.ttf",
    "DejaVuSans.ttf",
]

_INVALID = re.compile(r'[\\/:*?"<>|\x00-\x1f]+')
MAX_NAME = 80


def parse_lines(text: str) -> list:
    """One code per line; strip whitespace, drop blank lines, keep duplicates."""
    return [ln.strip() for ln in re.split(r"\r\n|\r|\n", text) if ln.strip()]


def decode_bytes(raw: bytes) -> str:
    """Decode a text file: UTF-16 (BOM), UTF-8 (with/without BOM), else Windows Vietnamese."""
    if raw[:2] in (b"\xff\xfe", b"\xfe\xff"):
        return raw.decode("utf-16")
    for enc in ("utf-8-sig", "cp1258"):
        try:
            return raw.decode(enc)
        except UnicodeDecodeError:
            continue
    return raw.decode("latin-1")


# Max bytes (byte mode, version 40) per error-correction level
CAPACITY = {"L": 2953, "M": 2331, "Q": 1663, "H": 1273}


def too_long(code: str, ec: str = "M") -> bool:
    return len(code.encode("utf-8")) > CAPACITY.get(ec, CAPACITY["M"])


def safe_filename(index: int, code: str, total: int) -> str:
    width = max(4, len(str(total)))
    num = str(index).zfill(width)
    clean = _INVALID.sub("_", code)
    clean = re.sub(r"_+", "_", clean).strip(" ._")
    clean = clean[:MAX_NAME].rstrip(" .")
    return f"{num}_{clean}.png" if clean else f"{num}.png"


def qr_matrix(text: str, ec: str = "M") -> list:
    import qrcode  # imported lazily so the rest of core works without it
    levels = {
        "L": qrcode.constants.ERROR_CORRECT_L,
        "M": qrcode.constants.ERROR_CORRECT_M,
        "Q": qrcode.constants.ERROR_CORRECT_Q,
        "H": qrcode.constants.ERROR_CORRECT_H,
    }
    qr = qrcode.QRCode(error_correction=levels.get(ec, levels["M"]), border=4)
    qr.add_data(text.encode("utf-8"))
    qr.make(fit=True)
    return qr.get_matrix()


@lru_cache(maxsize=16)
def load_font(size: int):
    for path in FONT_CANDIDATES:
        try:
            return ImageFont.truetype(path, size)
        except OSError:
            continue
    try:
        return ImageFont.load_default(size)
    except TypeError:  # very old Pillow
        return ImageFont.load_default()


def _wrap(text: str, font, max_w: int, max_lines=None) -> list:
    lines, cur = [], ""
    for ch in text:
        trial = cur + ch
        if font.getlength(trial) <= max_w or not cur:
            cur = trial
            continue
        # break at the last space if there is one in the current line
        cut = cur.rfind(" ")
        if cut > 0:
            lines.append(cur[:cut])
            cur = cur[cut + 1:] + ch
        else:
            lines.append(cur)
            cur = ch
    if cur:
        lines.append(cur)
    if max_lines and len(lines) > max_lines:
        lines = lines[:max_lines]
        last = lines[-1]
        while last and font.getlength(last + "…") > max_w:
            last = last[:-1]
        lines[-1] = last + "…"
    return lines


def render_qr(text: str, module_px: int = 8, label: bool = True,
              matrix_fn=qr_matrix, ec: str = "M", max_lines=None,
              target_width=None) -> Image.Image:
    """target_width: if set, choose module size so the image is at most that wide."""
    m = matrix_fn(text, ec)
    n = len(m)
    if target_width:
        module_px = max(1, target_width // n)
    small = Image.new("1", (n, n), 1)
    px = small.load()
    for y, row in enumerate(m):
        for x, dark in enumerate(row):
            if dark:
                px[x, y] = 0
    qr = small.resize((n * module_px, n * module_px), Image.NEAREST).convert("RGB")
    if target_width and qr.width > target_width:
        qr = qr.resize((target_width, target_width), Image.LANCZOS)
    if not label:
        return qr

    w = qr.width
    size = max(11, min(28, module_px * 3))
    font = load_font(size)
    pad = max(4, module_px)
    lines = _wrap(text, font, w - 2 * pad, max_lines)
    line_h = int(size * 1.3)
    out = Image.new("RGB", (w, qr.height + line_h * len(lines) + pad), "white")
    out.paste(qr, (0, 0))
    d = ImageDraw.Draw(out)
    y = qr.height - pad // 2
    for ln in lines:
        lw = font.getlength(ln)
        d.text(((w - lw) / 2, y), ln, fill="black", font=font)
        y += line_h
    return out


def export_zip(codes: list, path: str, progress=None, cancel=None,
               matrix_fn=qr_matrix, module_px: int = 10, ec: str = "M") -> int:
    """Write one labelled PNG per code into a ZIP. Returns the number written.
    If cancelled, the partial file is removed and 0 is returned."""
    total = len(codes)
    done = 0
    tmp = path + ".part"
    try:
        with zipfile.ZipFile(tmp, "w", zipfile.ZIP_STORED) as z:
            for i, code in enumerate(codes, 1):
                if cancel and cancel():
                    break
                buf = io.BytesIO()
                render_qr(code, module_px, True, matrix_fn, ec).save(buf, "PNG", optimize=False)
                z.writestr(safe_filename(i, code, total), buf.getvalue())
                done = i
                if progress:
                    progress(done, total)
        if done < total:
            os.remove(tmp)
            return 0
        os.replace(tmp, path)
        return done
    except BaseException:
        if os.path.exists(tmp):
            os.remove(tmp)
        raise
