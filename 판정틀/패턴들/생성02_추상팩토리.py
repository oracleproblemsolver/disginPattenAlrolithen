"""추상 팩토리
    for 미분연산자      ← 여기: 군이 차수를 정한다
    if 독립시행         ← 여기: 군이 분포 계산법을 짝 맞춰 정한다
    try / except        ← 틀
    한 패턴이 차수·분포 두 칸을 함께 채워 '맞는 짝'을 강제한다. 다른 군이나 차수 패턴과 섞으면
    하나 칸이 겹쳐 조합이 거부된다 (짝이 어긋난 조합이 생길 수 없다).
"""
import numpy as np

import 계산
from 틀 import 조합, 판정틀, 패턴


class 정밀군(패턴):
    """파데(6,6) + 정확한 이항(포아송이항) 분포"""
    def 차수(나):
        return 6

    def 분포(나, n, p):
        return 계산.포아송이항(p) if isinstance(p, tuple) else 계산.이항(n, p)

    def 명세_짝(나):
        """차수 6 과 정확한 분포가 짝"""
        p = (0.2, 0.5, 0.9)
        return 나.차수() == 6 and np.array_equal(나.분포(50, 0.3), 계산.이항(50, 0.3)) \
            and np.array_equal(나.분포(3, p), 계산.포아송이항(p))


class 빠른군(패턴):
    """파데(1,1) + 정규 근사 분포 (평균 Σp, 분산 Σp(1−p))"""
    def 차수(나):
        return 1

    def 분포(나, n, p):
        평균 = sum(p) if isinstance(p, tuple) else n * p
        분산 = sum(q * (1 - q) for q in p) if isinstance(p, tuple) else n * p * (1 - p)
        N = np.arange(n + 1)
        return np.exp(-(N - 평균) ** 2 / (2 * max(분산, 1e-12)))

    def 명세_짝(나):
        """차수 1 과 정규 근사가 짝 (봉우리는 평균에)"""
        return 나.차수() == 1 and int(np.argmax(나.분포(100, 0.3))) == 30 and int(np.argmax(나.분포(4, (1.0, 1.0, 0.0, 1.0)))) == 3


def 시연():
    일 = (2j, 2000, 0.3, 7)
    정, 빠, 기본 = 조합(정밀군)().판정(*일), 조합(빠른군)().판정(*일), 판정틀().판정(*일)
    assert abs(정 - 기본) < 1e-6 and abs(빠 - 기본) < 1e-3
    from 패턴들.행동20_상태 import 적응차수
    assert type(조합(정밀군, 적응차수)().판정(*일)).__name__ == "조합거부"      # 차수 칸이 겹침
    assert type(조합(정밀군, 빠른군)().판정(*일)).__name__ == "조합거부"        # 두 군을 섞을 수 없음
    return {"정밀군": 정, "빠른군": 빠, "기본": 기본}
