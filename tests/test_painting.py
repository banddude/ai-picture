"""Offline checks for the television renderer. No home devices required."""

from io import BytesIO
import unittest

from PIL import Image

from frame.painting import Print, inks, render


class PaintingTests(unittest.TestCase):
    def test_uhd_print(self):
        jpeg = render(["#273956", "D5B140"], ["castle", "dog", "sails", "bird", "flowers",
                                             "moon", "trees", "skateboard", "books",
                                             "clouds", "guitar"], 281, 22)
        with Image.open(BytesIO(jpeg)) as im:
            self.assertEqual(im.size, (3840, 2160))
            self.assertEqual(im.format, "JPEG")
            self.assertEqual(im.mode, "RGB")
            self.assertFalse(im.getexif())
            im.load()
            self.assertTrue(all(hi-lo > 100 for lo, hi in im.getextrema()))

    def test_local_color_and_light(self):
        self.assertNotEqual(inks(9, []), inks(9, ["#6bada9"]))
        self.assertEqual(inks(9, []), inks(9, ["bad", "zzzzzz", ""]))
        self.assertNotEqual(inks(12, []), inks(0, []))
        for hour in range(24):
            self.assertTrue(all(0 <= c <= 255 for ink in inks(hour, ["ff00ff"]) for c in ink))

    def test_repeatable_geography_and_motif(self):
        # Only compare the path, independently of JPEG encoding or clock.
        def path(motifs):
            print_scene = Print([], motifs, 991, 17)
            print_scene.props()
            return print_scene.image.crop((1720, 1760, 2020, 1980)).tobytes()

        self.assertNotEqual(path([]), path(["dog"]))
        self.assertEqual(path(["dog"]), path(["dog", "books", "skateboard"]))


if __name__ == "__main__":
    unittest.main()
