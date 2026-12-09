import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest

from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
CLI = ROOT / "skills/pixel-locked-poster/scripts/poster.py"


class PosterTest(unittest.TestCase):
    def setUp(self):
        temp = TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.folder = Path(temp.name)
        subprocess.run([sys.executable, ROOT / "examples/make_demo.py", self.folder], check=True)
        self.manifest = self.folder / "poster.json"
        self.poster = self.folder / "poster.png"
        report = self.command("compose", 0)
        self.assertTrue(report["ok"])
        self.assertGreater(report["changed_pixels"], 0)

    def command(self, action, code, poster=None):
        process = subprocess.run(
            [sys.executable, CLI, action, self.manifest, poster or self.poster],
            capture_output=True, text=True
        )
        self.assertEqual(process.returncode, code, process.stderr or process.stdout)
        return json.loads(process.stdout) if process.stdout else None

    def change_one_pixel(self, at):
        with Image.open(self.poster) as current:
            image = current.convert("RGBA")
        r, g, b, a = image.getpixel(at)
        image.putpixel(at, (r ^ 1, g, b, a))
        image.save(self.poster)

    def test_matching_output_and_repeatability(self):
        report = self.command("verify", 0)
        self.assertEqual(report["outside_mask_changed_pixels"], 0)
        self.assertEqual(report["photo_checks"][0]["changed_pixels"], 0)
        second = self.folder / "second.png"
        self.assertEqual(report, self.command("compose", 0, second))
        self.assertEqual(self.poster.read_bytes(), second.read_bytes())

    def test_single_pixel_outside_editable_mask(self):
        self.change_one_pixel((10, 10))
        report = self.command("verify", 1)
        self.assertEqual(report["outside_mask_changed_pixels"], 1)
        self.assertEqual(report["outside_mask_bbox"], [10, 10, 11, 11])

    def test_single_pixel_in_protected_source_image(self):
        self.change_one_pixel((100, 300))
        report = self.command("verify", 1)
        self.assertEqual(report["outside_mask_changed_pixels"], 0)
        self.assertEqual(report["photo_checks"][0]["changed_pixels"], 1)

    def test_composition_clips_layer_to_editable_mask(self):
        config = json.loads(self.manifest.read_text())
        config["layers"]["countdown"]["at"] = [0, 130]
        self.manifest.write_text(json.dumps(config))
        self.assertEqual(self.command("compose", 0)["outside_mask_changed_pixels"], 0)

    def test_failed_photo_check_does_not_replace_output(self):
        config = json.loads(self.manifest.read_text())
        config["layers"]["landscape"]["alpha_mask"] = "transparent.png"
        Image.new("L", (400, 225), 0).save(self.folder / "transparent.png")
        self.manifest.write_text(json.dumps(config))
        before = self.poster.read_bytes()
        report = self.command("compose", 1)
        self.assertGreater(report["photo_checks"][0]["changed_pixels"], 0)
        self.assertEqual(self.poster.read_bytes(), before)

    def test_preserves_input_file(self):
        original = self.folder / "base.png"
        before = original.read_bytes()
        self.command("compose", 2, original)
        self.assertEqual(original.read_bytes(), before)

    def test_rejects_jpeg_as_audited_output(self):
        candidate = self.folder / "candidate.jpg"
        with Image.open(self.poster) as image:
            image.convert("RGB").save(candidate)
        self.command("verify", 2, candidate)


if __name__ == "__main__":
    unittest.main()
