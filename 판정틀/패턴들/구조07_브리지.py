"""브리지
    if 독립시행         ← 여기: 분포 칸(추상)은 그대로, 시행마다 다른 확률의 분포를 계산하는 구현을 갈아 끼운다
    for / try / except  ← 틀
    구현: '점화식'(시행을 하나씩 더함, n², 정확) / '푸리에'(특성함수의 DFT)
"""
import numpy as np

import 계산
from 틀 import 조합, 판정틀, 패턴


class 푸리에분포(패턴):
    구현 = "푸리에"

    def 분포(나, n, p):
        if not isinstance(p, tuple):
            return 계산.이항(n, p)
        return 계산.포아송이항_푸리에(p) if 나.구현 == "푸리에" else 계산.포아송이항(p)

    def 명세_같은분포(나):
        """구현을 바꿔도 같은 분포 (반올림 안에서), 확률이 하나면 이항"""
        p = tuple(np.linspace(0.1, 0.9, 60))
        return float(np.max(np.abs(나.분포(60, p) - 계산.포아송이항(p)))) < 1e-12 \
            and np.array_equal(나.분포(30, 0.4), 계산.이항(30, 0.4))


class 점화식분포(푸리에분포):
    구현 = "점화식"


def 시연():
    p = tuple(np.random.default_rng(1).uniform(0.1, 0.9, 400))
    기본 = 판정틀().판정(2j, 400, p, 7)
    푸 = 조합(푸리에분포)().판정(2j, 400, p, 7)
    점 = 조합(점화식분포)().판정(2j, 400, p, 7)
    assert 점 == 기본 and abs(푸 - 기본) < 1e-12
    return {"점화식": 점, "푸리에": 푸}
