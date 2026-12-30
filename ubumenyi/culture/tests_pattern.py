"""The crossed imigongo pattern from the first design, behind the green and gold one."""
import re

from django.conf import settings
from django.test import TestCase
from django.urls import reverse

from learn.views import SHELL
from security.testing import as_member

PATTERNS = ["img/imigongo.svg", "img/lattice.svg", "img/lattice-gold.svg"]


def rule(css, selector):
    return re.search(rf"^{re.escape(selector)} \{{([^}}]*)\}}", css, re.M).group(1)


class PatternTests(TestCase):
    def test_a_visitor_sees_the_band_at_the_top_and_at_the_bottom(self):
        html = self.client.get(reverse("home")).content.decode()
        self.assertEqual(html.count('<div class="band" aria-hidden="true"></div>'), 2)

    def test_a_member_sees_it_too(self):
        as_member(self.client)
        html = self.client.get(reverse("learn_home")).content.decode()
        self.assertEqual(html.count('<div class="band" aria-hidden="true"></div>'), 2)

    def test_the_crossed_background_is_behind_the_page_and_its_big_sections(self):
        css = (settings.BASE_DIR / "static/css/site.css").read_text()
        self.assertIn("imigongo.svg", rule(css, ".band"))
        for selector, picture in [("body", "lattice.svg"), (".hero", "lattice.svg"),
                                  (".page-hero", "lattice.svg"), (".proverb", "lattice-gold.svg"),
                                  (".cta-band", "lattice-gold.svg"),
                                  (".site-foot", "lattice-gold.svg")]:
            with self.subTest(selector=selector):
                self.assertIn(picture, rule(css, selector))

    def test_the_patterns_are_there_and_kept_for_offline_use(self):
        for name in PATTERNS:
            with self.subTest(picture=name):
                self.assertTrue((settings.BASE_DIR / "static" / name).is_file())
                self.assertIn(name, SHELL)
