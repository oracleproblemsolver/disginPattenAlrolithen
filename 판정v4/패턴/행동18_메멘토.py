"""메멘토
    for 미분연산자      ← 상속 (차수·h 가 스냅샷 대상)
    if 독립시행         ← 상속 (분포전략이 스냅샷 대상)
    try: 종속변수       ← 상속 (구독자 수가 스냅샷 대상)
    except: 예외처리    ← 상속
    판정틀 구조체의 설정을 스냅샷으로 떠 두고 되돌린다. 네 칸은 상속.
"""
from typing import NamedTuple

from 핵심 import 분포_푸리에, 판정틀


class 스냅샷(NamedTuple):
    h: float
    차수: int
    분포전략: object
    구독자수: int


def 저장(d):
    return 스냅샷(d.h, d.차수, d.분포전략, len(d.구독자들))


def 복원(d, s):
    d.h, d.차수, d.분포전략 = s.h, s.차수, s.분포전략
    del d.구독자들[s.구독자수:]


def 시연():
    d = 판정틀()
    전, s = d.판정(2j, 300, 0.3, 6), None
    s = 저장(d)
    d.h, d.차수, d.분포전략 = 5e-3, 1, 분포_푸리에
    d.구독자들.append(lambda 값: None)
    실험 = d.판정(2j, 300, (0.3,) * 300, 6)
    복원(d, s)
    후 = d.판정(2j, 300, 0.3, 6)
    assert 전 == 후 and 실험 != 전 and not d.구독자들
    return {"전": 전, "실험": 실험, "복원후": 후}
