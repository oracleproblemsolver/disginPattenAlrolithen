"""프로토타입
    구독자·전략을 갖춘 판정틀을 원형으로 두고 복제 후 필드만 바꾼다.
    for / if / try / except ← 모두 상속
"""
import copy

from 핵심 import 판정틀


def 복제(원형, **바꿀것):
    사본 = copy.copy(원형)
    사본.구독자들 = list(원형.구독자들)
    for k, v in 바꿀것.items():
        setattr(사본, k, v)
    return 사본


def 시연():
    기록 = []
    원형 = 판정틀(구독자들=[기록.append])
    거친 = 복제(원형, h=2e-3)
    a = 원형.판정(2j, 1000, 0.5, 7)
    b = 거친.판정(2j, 500, 0.5, 7)                      # h 두 배, 스텝 절반 → 같은 시각
    assert 원형.h == 1e-3 and len(기록) == 2 and abs(a - b) < 1e-2
    return {"원형": a, "복제": b}
