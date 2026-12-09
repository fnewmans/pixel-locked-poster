"""Composite a fixed PNG template and audit the decoded output pixels."""

import argparse
import json
import os
import sys
from pathlib import Path
from tempfile import TemporaryDirectory

from PIL import Image, ImageChops, ImageOps


def load_image(path, mode, *, png=False, orient=False):
    with Image.open(path) as image:
        if png and image.format != "PNG":
            raise ValueError(f"Expected PNG: {path}")
        if getattr(image, "is_animated", False):
            raise ValueError(f"Expected one frame: {path}")
        if mode == "L" and image.mode not in ("1", "L"):
            raise ValueError(f"Expected a grayscale mask: {path}")
        return (ImageOps.exif_transpose(image) if orient else image).convert(mode)


def coordinates(value, count, field):
    if not isinstance(value, list) or len(value) != count or any(type(n) is not int for n in value):
        raise ValueError(f"{field} must contain {count} integers.")
    return tuple(value)


def load_layer(folder, spec):
    image = load_image(folder / spec["source"], "RGBA", orient=True)
    if "width" in spec:
        width = spec["width"]
        if type(width) is not int or width < 1:
            raise ValueError("Layer width must be a positive integer.")
        height = max(1, round(image.height * width / image.width))
        image = image.resize((width, height), Image.Resampling.LANCZOS)
    at = coordinates(spec.get("at", [0, 0]), 2, "Layer origin")
    return image, at


def load_manifest(path):
    data = json.loads(path.read_text(encoding="utf-8-sig"))
    if not isinstance(data, dict):
        raise ValueError("Expected a JSON object.")
    return data


def load_template(folder, config):
    base = load_image(folder / config["base"], "RGBA", png=True)
    allowed = load_image(folder / config["editable_mask"], "L", png=True)
    if allowed.size != base.size or any(allowed.histogram()[1:255]):
        raise ValueError("Editable mask must match the canvas and contain only black and white.")
    return base, allowed


def changed_mask(first, second):
    difference = ImageChops.difference(first, second)
    red, green, blue, alpha = difference.split()
    maximum = ImageChops.lighter(ImageChops.lighter(red, green), ImageChops.lighter(blue, alpha))
    return maximum.point([0] + [255] * 255)


def audit(folder, config, base, allowed, result):
    if result.size != base.size:
        raise ValueError(f"Expected {base.width} × {base.height}; found {result.width} × {result.height}.")
    changed = changed_mask(base, result)
    spill = ImageChops.multiply(changed, ImageChops.invert(allowed))
    checks = []
    layers = config.get("layers", {})
    for check in config.get("photo_checks", []):
        layer = check["layer"]
        source, (x, y) = load_layer(folder, layers[layer])
        left, top, right, bottom = coordinates(check["box"], 4, "Photo check box")
        if not (max(0, x) <= left < right <= min(base.width, x + source.width)
                and max(0, y) <= top < bottom <= min(base.height, y + source.height)):
            raise ValueError(f"Photo check for {layer} must fit within the canvas and the source.")
        reference = source.crop((left - x, top - y, right - x, bottom - y))
        if reference.getchannel("A").getextrema() != (255, 255):
            raise ValueError(f"Photo check for {layer} requires an opaque source region.")
        actual = result.crop((left, top, right, bottom))
        different = changed_mask(reference, actual).histogram()[255]
        checks.append({"layer": layer, "box": check["box"], "changed_pixels": different})
    return {
        "ok": spill.getbbox() is None and all(item["changed_pixels"] == 0 for item in checks),
        "size": list(result.size),
        "changed_pixels": changed.histogram()[255],
        "outside_mask_changed_pixels": spill.histogram()[255],
        "outside_mask_bbox": spill.getbbox(),
        "photo_checks": checks,
    }


def compose(folder, config, base, allowed):
    overlay = base.copy()
    for spec in config.get("layers", {}).values():
        image, at = load_layer(folder, spec)
        if "alpha_mask" in spec:
            mask = load_image(folder / spec["alpha_mask"], "L", png=True)
            if mask.size != image.size:
                raise ValueError("A layer alpha mask must match the resized layer.")
            image.putalpha(ImageChops.multiply(image.getchannel("A"), mask))
        overlay.alpha_composite(image, dest=at)
    return Image.composite(overlay, base, allowed)


def save_and_audit(folder, config, base, allowed, output, manifest):
    inputs = [manifest, folder / config["base"], folder / config["editable_mask"]]
    for spec in config.get("layers", {}).values():
        inputs.append(folder / spec["source"])
        if "alpha_mask" in spec:
            inputs.append(folder / spec["alpha_mask"])
    if output.resolve() in {path.resolve() for path in inputs}:
        raise ValueError("Output must have a different path from every input.")
    if output.suffix.lower() != ".png":
        raise ValueError("Compose output must use the .png extension.")
    with TemporaryDirectory(dir=output.parent) as temp:
        staging = Path(temp) / "result.png"
        image = compose(folder, config, base, allowed)
        image.save(staging, icc_profile=base.info.get("icc_profile"))
        report = audit(folder, config, base, allowed, load_image(staging, "RGBA", png=True))
        if report["ok"]:
            os.replace(staging, output)
    return report


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=("compose", "verify"))
    parser.add_argument("manifest", type=Path)
    parser.add_argument("poster", type=Path)
    args = parser.parse_args()
    try:
        config = load_manifest(args.manifest)
        folder = args.manifest.parent
        base, allowed = load_template(folder, config)
        if args.action == "compose":
            report = save_and_audit(folder, config, base, allowed, args.poster, args.manifest)
        else:
            result = load_image(args.poster, "RGBA", png=True)
            report = audit(folder, config, base, allowed, result)
    except (OSError, ValueError, KeyError, TypeError, AttributeError) as error:
        print(f"Invalid input or file error: {error}", file=sys.stderr)
        return 2
    print(json.dumps(report, indent=2))
    return 0 if report["ok"] else 1


if __name__ == "__main__":
    sys.exit(main())
