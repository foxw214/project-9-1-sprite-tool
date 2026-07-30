from __future__ import annotations

import unittest

from app import BuilderTab, ScrollablePanelMixin, SlicerTab


class BuilderLayoutTests(unittest.TestCase):
    def test_builder_and_slicer_use_scrollable_system(self) -> None:
        self.assertTrue(issubclass(BuilderTab, ScrollablePanelMixin))
        self.assertTrue(issubclass(SlicerTab, ScrollablePanelMixin))
        self.assertTrue(hasattr(ScrollablePanelMixin, "_build_scrollable_container"))


if __name__ == "__main__":
    unittest.main()
