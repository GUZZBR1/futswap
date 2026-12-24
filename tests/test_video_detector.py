"""Decodificação da saída do YOLOX, com tensor sintético no lugar do modelo."""

import numpy as np

from workers.video.app import YoloXPerson


class Session:
    def __init__(self, boxes):
        self.raw = np.zeros((1, 8400, 85), dtype=np.float32)
        for index, values in boxes.items():
            self.raw[0, index, :6] = values

    def run(self, _outputs, _feed):
        return [self.raw]


def detect(boxes):
    detector = YoloXPerson.__new__(YoloXPerson)
    detector.session, detector.input_name = Session(boxes), "images"
    return detector(None, [(1280, 1280, 0.5)])[0][0]["bbox"]


def test_picks_the_largest_person_in_original_pixels():
    # célula 0 do stride 8 e célula 0 do stride 32 (índice 6400 + 1600)
    small = [1, 1, 0, 0, 0.9, 0.9]
    large = [5, 5, np.log(4), np.log(6), 0.8, 0.9]
    x1, y1, x2, y2, score = detect({0: small, 8000: large})
    assert (round(x1), round(y1), round(x2), round(y2)) == (192, 128, 448, 512)
    assert round(float(score), 2) == 0.72


def test_no_person():
    assert detect({})[4] == -1
