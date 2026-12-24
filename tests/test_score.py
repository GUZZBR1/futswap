import cv2
import numpy as np

from harness.score import sample_frames


def test_sample_frames_returns_spaced_frames(tmp_path):
    path = tmp_path / "v.avi"
    writer = cv2.VideoWriter(str(path), cv2.VideoWriter_fourcc(*"MJPG"), 10, (64, 64))
    for value in range(0, 200, 20):
        writer.write(np.full((64, 64, 3), value, dtype=np.uint8))
    writer.release()

    first = sample_frames(path, 1)
    assert len(first) == 1 and first[0].mean() < 10
    picked = sample_frames(path, 3)
    assert [round(f.mean() / 20) for f in picked] == [0, 4, 9]
    assert len(sample_frames(path, 99)) == 10
