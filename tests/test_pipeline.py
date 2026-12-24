import pytest

from harness.pipeline import best_take, crop_box


def test_crop_box_keeps_face_inside_requested_aspect():
    left, top, width, height = crop_box(1200, 1600, 9 / 16, (700, 400, 200, 260))
    assert (width, height) == (900, 1600)
    assert left <= 700 and left + width >= 900
    assert top == 0


def test_crop_box_refuses_to_cut_the_face():
    with pytest.raises(ValueError):
        crop_box(1600, 900, 9 / 16, (100, 100, 700, 700))


def test_best_take_ignores_takes_without_face():
    takes = [
        {"identity": {"median": 0.4}},
        {"identity": {"median": None}},
        {"status": "error"},
        {"identity": {"median": 0.6}},
    ]
    assert best_take(takes) is takes[3]
    assert best_take([{"status": "error"}]) is None
