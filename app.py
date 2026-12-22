from io import BytesIO
from fastapi import FastAPI, HTTPException, Query
from fastapi.responses import Response
from PIL import Image, ImageDraw, ImageFont, ImageOps
import requests

TEMPLATE_PATH = "image.png"


def fetch_circle_avatar(url: str, size: int) -> Image.Image:
    if not url.startswith(("http://", "https://")):
        raise ValueError("Gecersiz avatar URL")
    resp = requests.get(url, timeout=10)
    resp.raise_for_status()
    img = Image.open(BytesIO(resp.content)).convert("RGBA")
    img = ImageOps.fit(img, (size, size), method=Image.Resampling.LANCZOS, centering=(0.5, 0.5))
    mask = Image.new("L", (size, size), 0)
    ImageDraw.Draw(mask).ellipse((0, 0, size, size), fill=255)
    circle = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    circle.paste(img, (0, 0), mask)
    return circle


def load_font(size: int):
    for path in ("font.ttf", "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"):
        try:
            return ImageFont.truetype(path, size)
        except OSError:
            continue
    return ImageFont.load_default()


app = FastAPI()


@app.get("/ship")
def ship(a: str = Query(...), b: str = Query(...), p: int = Query(0, ge=0, le=100)):
    try:
        base = Image.open(TEMPLATE_PATH).convert("RGBA")
        w, h = base.size
        avatar_size = int(h * 0.58)
        left_xy = (int(w * 0.055), int(h * 0.21))
        right_xy = (w - int(w * 0.055) - avatar_size, int(h * 0.21))
        base.alpha_composite(fetch_circle_avatar(a, avatar_size), left_xy)
        base.alpha_composite(fetch_circle_avatar(b, avatar_size), right_xy)

        draw = ImageDraw.Draw(base)
        label = f"%{max(0, min(100, int(p)))}"
        font = load_font(int(h * 0.16))
        bbox = draw.textbbox((0, 0), label, font=font)
        tw, th = bbox[2] - bbox[0], bbox[3] - bbox[1]
        tx = (w - tw) // 2
        ty = int(h * 0.43) - (th // 6)

        outline_color = (165, 32, 96, 255)
        for dx in (-3, -2, 0, 2, 3):
            for dy in (-3, -2, 0, 2, 3):
                if dx or dy:
                    draw.text((tx + dx, ty + dy), label, font=font, fill=outline_color)
        draw.text((tx, ty), label, font=font, fill=(255, 245, 250, 255))

        buf = BytesIO()
        base.save(buf, format="PNG")
        return Response(content=buf.getvalue(), media_type="image/png")
    except Exception as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
