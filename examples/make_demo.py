"""Draw an original example poster with geometric artwork and no private assets."""

import json
import sys
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont


def make_demo(folder):
    folder.mkdir(parents=True, exist_ok=True)
    base = Image.new("RGB", (480, 680), "#f5e9d6")
    draw = ImageDraw.Draw(base)
    ink = "#173b36"
    orange = "#b14b30"
    draw.text((40, 35), "FIELD NOTES", font=ImageFont.load_default(32), fill=ink)
    draw.text((42, 79), "A SERIES OF SMALL LANDSCAPES", font=ImageFont.load_default(12), fill=ink)
    draw.line((40, 112, 440, 112), fill=ink, width=2)
    draw.rectangle((40, 213, 439, 437), fill="#cfdbbd")
    draw.text((47, 138), "08", font=ImageFont.load_default(45), fill=orange)
    draw.text((309, 148), "DAYS LEFT", font=ImageFont.load_default(21), fill=ink)
    draw.text((345, 479), "2024", font=ImageFont.load_default(27), fill=ink)
    draw.line((40, 554, 440, 554), fill=ink, width=2)
    draw.text((40, 585), "TAKE THE SCENIC ROUTE", font=ImageFont.load_default(21), fill=ink)
    draw.text((40, 625), "FIELD JOURNAL  /  VOL. 02", font=ImageFont.load_default(12), fill=ink)
    base.save(folder / "base.png")

    landscape = Image.new("RGB", (800, 450), "#9ecac3")
    draw = ImageDraw.Draw(landscape)
    draw.ellipse((544, 48, 674, 178), fill="#f0b65f")
    draw.polygon([(0, 400), (220, 93), (375, 320), (512, 168), (800, 417), (800, 450), (0, 450)], fill="#587a5d")
    draw.polygon([(86, 284), (220, 93), (305, 219), (233, 189), (198, 225), (177, 211)], fill="#e9e7ce")
    draw.polygon([(0, 418), (228, 337), (447, 417), (800, 332), (800, 450), (0, 450)], fill=ink)
    landscape.save(folder / "landscape.png")

    countdown = Image.new("RGB", (135, 69), "#f5e9d6")
    ImageDraw.Draw(countdown).text((7, 8), "07", font=ImageFont.load_default(45), fill=orange)
    countdown.save(folder / "countdown.png")
    year = Image.new("RGB", (95, 43), "#f5e9d6")
    ImageDraw.Draw(year).text((0, 3), "2025", font=ImageFont.load_default(27), fill=ink)
    year.save(folder / "year.png")

    allowed = Image.new("L", base.size)
    mask_draw = ImageDraw.Draw(allowed)
    for box in [(40, 213, 439, 437), (40, 130, 174, 198), (345, 476, 439, 518)]:
        mask_draw.rectangle(box, fill=255)
    allowed.save(folder / "editable.png")

    config = {
        "base": "base.png",
        "editable_mask": "editable.png",
        "layers": {
            "landscape": {"source": "landscape.png", "at": [40, 213], "width": 400},
            "countdown": {"source": "countdown.png", "at": [40, 130]},
            "year": {"source": "year.png", "at": [345, 476]},
        },
        "photo_checks": [{"layer": "landscape", "box": [40, 213, 440, 438]}],
    }
    (folder / "poster.json").write_text(json.dumps(config, indent=2) + "\n", encoding="utf-8")


if __name__ == "__main__":
    make_demo(Path(sys.argv[1]))
