import numpy as np
import pytest

from src.safesight.data.label_fixes import iou, match, relabel


def test_match_and_relabel():
    heads = [(0, (10, 10, 50, 50), "no_helmet"), (0, (100, 10, 140, 50), "helmet"), (1, (10, 10, 50, 50), "no_helmet")]
    names = ["a.jpg", "b.jpg"]
    fixes = [{"image": "b.jpg", "box": (10.5, 10, 50, 50.2), "old": "no_helmet"}]
    flip = match(heads, names, fixes)
    assert flip.tolist() == [2] and iou((0, 0, 10, 10), (0, 0, 10, 10)) == 1.0

    rec = {"no_helmet": np.array([True, False, True]), "img": np.array([0, 0, 1])}
    new = relabel(rec, flip)
    assert new["no_helmet"].tolist() == [True, False, False] and rec["no_helmet"][2]  # bản gốc không đổi


def test_match_rejects_unknown_or_wrong_label():
    heads = [(0, (10, 10, 50, 50), "helmet")]
    with pytest.raises(ValueError):
        match(heads, ["a.jpg"], [{"image": "a.jpg", "box": (10, 10, 50, 50), "old": "no_helmet"}])
    with pytest.raises(ValueError):
        match(heads, ["a.jpg"], [{"image": "x.jpg", "box": (10, 10, 50, 50), "old": "helmet"}])

