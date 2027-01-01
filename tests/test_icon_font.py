"""The icon font holds only the icons the app uses. A missing name would show as a word on the screen."""
from pathlib import Path
import re
from unittest import TestCase

SCREENS = Path(__file__).resolve().parents[1] / "design" / "antive-v2"


class IconFontTests(TestCase):
    def test_every_icon_is_in_the_font_of_every_page(self):
        lists = {}
        for page in SCREENS.glob("*.html"):
            for names in re.findall(r"icon_names=([a-z0-9_,]+)", page.read_text(encoding="utf-8")):
                lists.setdefault(names, []).append(page.name)
        self.assertEqual(len(lists), 1, "Every page needs the same icon list.")
        available = next(iter(lists)).split(",")
        self.assertEqual(available, sorted(available), "Google Fonts needs the names in alphabetical order.")
        used = set()
        for file in [*SCREENS.glob("*.js"), *SCREENS.glob("*.html")]:
            text = file.read_text(encoding="utf-8")
            used |= set(re.findall(r'\bicon\(\s*"([a-z0-9_]+)"', text))
            used |= set(re.findall(r'class="icon[^"]*"[^>]*>([a-z0-9_]+)<', text))
            used |= set(re.findall(r'make\("span",\s*"([a-z0-9_]+)",\s*\{className:"icon', text))
        self.assertGreater(len(used), 25)
        self.assertEqual(used - set(available), set())
