import io, base64
from typing import Optional

def capture_active_window() -> Optional[bytes]:
    try:
        import mss
        with mss.mss() as sct:
            mon = sct.monitors[1] if len(sct.monitors) > 1 else sct.monitors[0]
            img = sct.grab(mon)
            from PIL import Image
            pil = Image.frombytes("RGB", img.size, img.bgra, "raw", "BGRX")
            buf = io.BytesIO()
            pil.save(buf, format="PNG")
            return buf.getvalue()
    except Exception:
        return None

def capture_to_base64() -> Optional[str]:
    b = capture_active_window()
    if not b:
        return None
    return base64.b64encode(b).decode()

def ocr_image_bytes(data: bytes) -> str:
    try:
        import pytesseract
        from PIL import Image
        import io
        img = Image.open(io.BytesIO(data))
        return pytesseract.image_to_string(img)
    except Exception as e:
        return f"[ocr unavailable: {e}]"
