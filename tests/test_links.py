# SPDX-License-Identifier: MIT
# Copyright (c) 2026 Mario Carabotta

"""Every relative link in the handbook's pages leads to a file that exists,
and every "#section" link to a heading on that page.

Run: python3 -m unittest tests.test_links
"""

import os
import re
import unittest

from tests.harness import ROOT

PAGES = ["README.md", "CHANGELOG.md"] + [
    os.path.relpath(os.path.join(folder, name), ROOT)
    for base in ("docs", "skills")
    for folder, _, names in os.walk(os.path.join(ROOT, base))
    for name in names if name.endswith(".md")
]
LINK = re.compile(r"\[[^\]]*\]\(([^)\s]+)\)")


def anchors(path):
    with open(path, encoding="utf-8") as f:
        headings = re.findall(r"^#+\s+(.*)$", f.read(), re.M)
    return {re.sub(r"[^a-z0-9 -]", "", h.lower()).replace(" ", "-") for h in headings}


class Links(unittest.TestCase):
    def test_relative_links_lead_somewhere(self):
        checked = 0
        for page in PAGES:
            with open(os.path.join(ROOT, page), encoding="utf-8") as f:
                text = f.read()
            for target in LINK.findall(text):
                if re.match(r"[a-z]+:", target):
                    continue  # an outside link: not checked here
                path, _, anchor = target.partition("#")
                full = os.path.normpath(os.path.join(ROOT, os.path.dirname(page), path)) if path else os.path.join(ROOT, page)
                with self.subTest(page=page, link=target):
                    self.assertTrue(os.path.exists(full), full)
                    self.assertTrue(full.startswith(ROOT), "links stay inside the handbook")
                    if anchor and full.endswith(".md"):
                        self.assertIn(anchor, anchors(full))
                checked += 1
        self.assertGreater(checked, 20)


if __name__ == "__main__":
    unittest.main()
