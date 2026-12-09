"""전략
    try: 종속변수       ← 여기: 집계 방법(기댓값 / 최빈 / 최악)을 함수로 갈아 끼운다
    for / if / except   ← 상속
"""
import numpy as np

from 핵심 import 판정틀


def 기댓값(가중, 해):
    return float(가중 @ 해)


def 최빈(가중, 해):
    return float(해[np.argmax(가중)])


def 최악(가중, 해):
    return float(np.min(np.where(가중 > 1e-12, 해, np.inf)))


class 전략판정기(판정틀):
    def __init__(self, 집계전략, **kw):
        super().__init__(**kw)
        self.집계 = 집계전략


def 시연():
    r = {f.__name__: 전략판정기(f).판정(2j, 2000, 0.3, 6) for f in (기댓값, 최빈, 최악)}
    assert r["최악"] <= r["기댓값"] and r["최악"] <= r["최빈"]
    return r
