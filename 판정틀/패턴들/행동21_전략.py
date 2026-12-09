"""전략
    try: 종속변수       ← 여기 (집계 칸, 하나): 집계 방법(가중 평균 / 최빈 / 중앙값 / 최악)을 갈아 끼운다
    if 독립시행         ← 여기 (분포 칸, 하나): 균등분포 전략
    for / except        ← 틀
    길이 하나를 고르는 집계(최빈·중앙값)는 인증집계(인증구간)를 함께 둔다. 가속은 집계 칸을 행마다 그대로 부른다.
"""
import numpy as np

from 틀 import 조합, 패턴


class 최빈(패턴):
    def 집계(나, 가중, 해):
        return float(해[나.인증집계(가중)])


    def 인증집계(나, 가중):
        return int(np.argmax(가중))

    def 명세_가중최대(나):
        """가중이 가장 큰 길이의 해"""
        g = np.random.default_rng(0)
        return all(나.집계(w, h) == h[np.argmax(w)] for w, h in zip(g.random((20, 30)), g.random((20, 30))))


class 중앙값(패턴):
    def 집계(나, 가중, 해):
        return float(해[나.인증집계(가중)])


    def 인증집계(나, 가중):
        누적 = np.cumsum(가중)
        return int(np.argmax(누적 >= 누적[-1] / 2))

    def 명세_절반(나):
        """누적 가중이 절반에 처음 닿는 길이의 해"""
        g = np.random.default_rng(1)
        for w, h in zip(g.random((20, 30)), g.random((20, 30))):
            i, 누적 = 나.인증집계(w), np.cumsum(w)
            if not (나.집계(w, h) == h[i] and 누적[i] >= 누적[-1] / 2 and (i == 0 or 누적[i - 1] < 누적[-1] / 2)):
                return False
        return True


class 최악(패턴):
    """가중이 있는 길이 가운데 해가 가장 작은 것 (고르는 기준이 해에 달려 있어 인증집계는 두지 않는다)"""
    def 집계(나, 가중, 해):
        return float(np.min(해[가중 > 0]))


    def 명세_최소(나):
        """가중이 있는 길이 가운데 가장 작은 해"""
        return 나.집계(np.array([0.0, 0.5, 0.5, 0.0]), np.array([-9.0, 0.3, 0.1, -5.0])) == 0.1


class 균등분포(패턴):
    def 분포(나, n, p):
        return np.ones(n + 1)

    def 명세_균등(나):
        """모든 길이에 같은 확률"""
        a = np.asarray(나.분포(10, 0.3), dtype=float)
        return a.shape == (11,) and bool(np.all(a == a[0]))


def 시연():
    일 = (2j, 2000, 0.3, 7)
    값 = {P.이름: 조합(P)().판정(*일) for P in (최빈, 중앙값, 최악, 균등분포)}
    assert all(isinstance(v, float) for v in 값.values())
    assert type(조합(최빈, 중앙값)().판정(*일)).__name__ == "조합거부"
    return 값
