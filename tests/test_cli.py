import sys

import pytest
from PIL import Image

from gif2fetch.cli import load, main


@pytest.fixture
def gif(tmp_path):
    path = tmp_path / "t.gif"
    a, b = (Image.new("RGB", (20, 20), c) for c in ("red", "blue"))
    a.save(path, save_all=True, append_images=[b], duration=50)
    return path


def test_loads_all_frames(gif):
    assert len(load(gif)) == 2


@pytest.mark.parametrize("extra", [[], ["-b"], ["-c", "256"], ["-c", "none"]])
def test_saves_logo(gif, tmp_path, monkeypatch, extra):
    out = tmp_path / "logo.txt"
    monkeypatch.setattr(sys, "argv", ["gif2fetch", str(gif), "-w", "10", "-o", str(out), *extra])
    main()
    assert len(out.read_text(encoding="utf-8").splitlines()) == 5
