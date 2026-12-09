"""브리지 (정적 타입 ↔ 동적 구현)
    if 독립시행         ← 여기: `시행` 타입은 그대로, 분포 구현을 갈아 끼운다
    for / try / except  ← 상속
"""
import math

import numpy as np

from 핵심 import 분포_점화식, 판정틀


def 순수파이썬_분포(n, p):
    로그 = n * math.log1p(-p)
    d = [math.exp(로그)]
    for k in range(n):
        로그 += math.log(n - k) - math.log(k + 1) + math.log(p / (1 - p))
        d.append(math.exp(로그))
    return np.array(d)


def 시연():
    a = 판정틀(분포전략=분포_점화식).판정(2j, 2000, 0.3, 6)
    b = 판정틀(분포전략=순수파이썬_분포).판정(2j, 2000, 0.3, 6)
    assert abs(a - b) < 1e-10
    return {"numpy구현": a, "순수구현": b}
