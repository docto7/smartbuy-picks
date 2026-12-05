"""Create vertical 2:3 (1000x1500) Pinterest Pin images and optional vertical videos."""

from pathlib import Path
import shutil
import subprocess
from typing import Optional
from PIL import Image, ImageDraw, ImageFont
import requests

PIN_WIDTH = 1000
PIN_HEIGHT = 1500


def _load_font(size: int, bold: bool = False) -> ImageFont.FreeTypeFont | ImageFont.ImageFont:
    candidates = [
        "/System/Library/Fonts/Supplemental/Arial Bold.ttf" if bold else "/System/Library/Fonts/Supplemental/Arial.ttf",
        "/System/Library/Fonts/Helvetica.ttc",
    ]
    for path in candidates:
        if Path(path).exists():
            try:
                return ImageFont.truetype(path, size=size)
            except OSError:
                continue
    return ImageFont.load_default()


def download_or_convert_image(image_source: str, dest_jpg: Path) -> Optional[Path]:
    """Download a remote image URL or convert a local image (.avif/.webp/.png) to JPG."""
    dest_jpg.parent.mkdir(parents=True, exist_ok=True)
    tmp_path = dest_jpg.with_suffix(".tmp_src")

    if image_source.startswith(("http://", "https://")):
        try:
            r = requests.get(image_source, timeout=15)
            if r.status_code != 200:
                return None
            tmp_path.write_bytes(r.content)
        except requests.RequestException:
            return None
    else:
        src = Path(image_source)
        if not src.exists():
            return None
        shutil.copy2(src, tmp_path)

    try:
        with Image.open(tmp_path) as im:
            im.convert("RGB").save(dest_jpg, "JPEG", quality=92)
        tmp_path.unlink(missing_ok=True)
        return dest_jpg
    except Exception:
        # Fallback to ffmpeg (handles .avif cleanly on macOS)
        if shutil.which("ffmpeg"):
            res = subprocess.run(
                ["ffmpeg", "-y", "-i", str(tmp_path), "-q:v", "2", str(dest_jpg)],
                capture_output=True,
                text=True,
            )
            tmp_path.unlink(missing_ok=True)
            if res.returncode == 0 and dest_jpg.exists():
                return dest_jpg
        tmp_path.unlink(missing_ok=True)
        return None


def _wrap_text(draw: ImageDraw.ImageDraw, text: str, font, max_width: int) -> list[str]:
    words = text.split()
    lines, current = [], []
    for word in words:
        test = " ".join(current + [word])
        bbox = draw.textbbox((0, 0), test, font=font)
        if bbox[2] - bbox[0] <= max_width or not current:
            current.append(word)
        else:
            lines.append(" ".join(current))
            current = [word]
    if current:
        lines.append(" ".join(current))
    return lines[:3]


def create_vertical_pin_card(
    product_jpg: Path,
    out_pin_jpg: Path,
    headline: str,
    rating: float = 4.5,
    price: str = "",
    brand: str = "SMARTBUY PICKS",
) -> Path:
    """Compose a clean 1000x1500 (2:3) Pinterest Pin card from a product photo."""
    out_pin_jpg.parent.mkdir(parents=True, exist_ok=True)
    canvas = Image.new("RGB", (PIN_WIDTH, PIN_HEIGHT), "#FAF8F5")
    draw = ImageDraw.Draw(canvas)

    # Top header banner
    draw.rectangle([(0, 0), (PIN_WIDTH, 320)], fill="#18222F")
    brand_font = _load_font(28, bold=True)
    head_font = _load_font(52, bold=True)
    badge_font = _load_font(30, bold=True)

    draw.text((60, 46), brand.upper(), fill="#F6C453", font=brand_font)

    lines = _wrap_text(draw, headline, head_font, PIN_WIDTH - 120)
    y = 104
    for line in lines:
        draw.text((60, y), line, fill="#FFFFFF", font=head_font)
        y += 62

    # Product image area (centered on clean white card)
    card_margin = 55
    card_top = 360
    card_bottom = 1320
    draw.rounded_rectangle(
        [(card_margin, card_top), (PIN_WIDTH - card_margin, card_bottom)],
        radius=28,
        fill="#FFFFFF",
        outline="#E5E0D8",
        width=3,
    )

    with Image.open(product_jpg) as prod:
        prod = prod.convert("RGB")
        max_w = PIN_WIDTH - 2 * card_margin - 60
        max_h = (card_bottom - card_top) - 60
        prod.thumbnail((max_w, max_h), Image.Resampling.LANCZOS)
        px = (PIN_WIDTH - prod.width) // 2
        py = card_top + ((card_bottom - card_top) - prod.height) // 2
        canvas.paste(prod, (px, py))

    # Bottom CTA pill
    badge_text = f"★ {rating:.1f} TOP PICK"
    if price:
        badge_text += f"  •  {price}"
    badge_text += "  •  US & UK"

    draw.rounded_rectangle([(80, 1360), (PIN_WIDTH - 80, 1445)], radius=42, fill="#18222F")
    bbox = draw.textbbox((0, 0), badge_text, font=badge_font)
    tw = bbox[2] - bbox[0]
    th = bbox[3] - bbox[1]
    draw.text(((PIN_WIDTH - tw) // 2, 1360 + (85 - th) // 2 - 4), badge_text, fill="#F6C453", font=badge_font)

    canvas.save(out_pin_jpg, "JPEG", quality=92)
    return out_pin_jpg


def convert_video_to_vertical(input_mp4: Path, output_mp4: Path) -> Optional[Path]:
    """Pad a 16:9 video into a 1080x1920 (9:16) vertical Pinterest video Pin."""
    if not shutil.which("ffmpeg") or not input_mp4.exists():
        return None
    output_mp4.parent.mkdir(parents=True, exist_ok=True)
    vf = "scale=1080:-2,pad=1080:1920:(ow-iw)/2:(oh-ih)/2:color=#18222F"
    res = subprocess.run(
        ["ffmpeg", "-y", "-i", str(input_mp4), "-vf", vf, "-c:a", "copy", str(output_mp4)],
        capture_output=True,
        text=True,
    )
    return output_mp4 if res.returncode == 0 and output_mp4.exists() else None
