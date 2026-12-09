"""템플릿 메서드
    판정 자체가 템플릿이다 (틀의 4단). 판정기는 판정을 고칠 수 없고, 패턴은 칸(훅)만 채운다.
    if 독립시행         ← 여기 (허용 칸): 소수 길이만
    try: 종속변수       ← 여기 (집계 칸): 가중 분산
    for / except        ← 틀
"""
import numpy as np

from 틀 import 기각, 조합, 판정틀, 패턴


class 소수(패턴):
    def 허용(나, N, 기준):
        체 = np.ones(len(N), dtype=bool)
        체[:2] = False
        for q in range(2, int(len(N) ** 0.5) + 1):
            if 체[q]:
                체[q * q::q] = False
        return 체

    def 명세_소수만(나):
        """소수 길이만"""
        return list(나.허용(np.arange(300), 7)) == [i > 1 and all(i % q for q in range(2, i)) for i in range(300)]


class 분산(패턴):
    def 집계(나, 가중, 해):
        with np.errstate(over="ignore", invalid="ignore"):
            평균 = 가중 @ 해
            값 = float(가중 @ (해 - 평균) ** 2)
        if not np.isfinite(값):                            # 해가 너무 커서 분산이 float 범위를 넘음 → 기각 (값으로)
            raise 기각("집계", "분산이 float 범위를 넘음")
        return 값

    def 명세_분산(나):
        """가중 분산: 상수 해면 0, 두 점 반반이면 (차/2)²"""
        return 나.집계(np.full(4, 0.25), np.full(4, 3.0)) == 0.0 and 나.집계(np.array([0.5, 0.5]), np.array([0.0, 2.0])) == 1.0


def 시연():
    class 판정고침(판정틀):
        패턴들 = (소수,)

        def 판정(self, *a):
            return 0.0
    assert type(판정고침().판정(2j, 2000, 0.3, 7)).__name__ == "조합거부"   # 템플릿은 고칠 수 없다
    v, s = 조합(소수)().판정(2j, 2000, 0.3, 7), 조합(분산)().판정(2j, 2000, 0.3, 7)
    assert isinstance(v, float) and s >= 0
    return {"소수": v, "분산": s}
