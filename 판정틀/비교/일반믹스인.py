"""일반 믹스인 — 비교용. 같은 계산·같은 패턴을 흔한 방식(템플릿 메서드 + super() 협력 믹스인)으로 짠 것

판정틀과 다른 점: 패턴이 기반 클래스의 훅을 직접 재정의하고, 조합은 다중 상속, 합치는 순서는 MRO가 정한다.
아래의 패턴들은 모두 '올바르게' 짠 버전이다 (실수를 넣은 버전은 비교실험.py 에 있다).
입구 검사는 판정틀과 같은 수준으로 하지 않는다 — 비교는 조합의 실수만 본다.
"""
from collections import deque

import numpy as np

import 계산
from 틀 import 서로소아님


class 기본판정:
    차수 = 2

    def __init__(self):
        self.구독자들 = []

    def 판정(self, z, n, p, k):
        쌍들 = self.연산자열([(1.0, complex(z))])
        점화 = [(w, 계산.파데(zz / n, self.차수)[0]) for w, zz in 쌍들]
        분포 = self.분포(n, p) if 0 < p < 1 else 계산.한점(n, round(p * n))
        결과 = self.종속변수(점화, 분포, n, k)
        self.통지(결과)
        return 결과

    def 종속변수(self, 점화, 분포, n, k):
        N = np.arange(n + 1)
        해 = sum(w * np.power(r, N).real for w, r in 점화)
        가중 = 분포 * self.허용(N, k)
        if 가중.sum() <= 0:
            return self.기각처리(서로소아님("기준", "서로소인 길이 없음", 기준=k),
                             lambda 새기준: self.종속변수(점화, 분포, n, 새기준))
        return self.집계(가중 / 가중.sum(), 해)

    def 연산자열(self, 쌍들):
        return 쌍들

    def 분포(self, n, p):
        return 계산.이항(n, p)

    def 허용(self, N, k):
        return 계산.서로소(N, k)

    def 집계(self, 가중, 해):
        return float(가중 @ 해)

    def 기각처리(self, 기각, 다시):
        return 기각

    def 통지(self, 값):
        for f in self.구독자들:
            f(값)


class 켤레평균M(기본판정):
    def 연산자열(self, 쌍들):
        쌍들 = super().연산자열(쌍들)
        return [(w / 2, z) for w, z in 쌍들] + [(w / 2, z.conjugate()) for w, z in 쌍들]


class 주파수이동M(기본판정):
    ω = 0.5

    def 연산자열(self, 쌍들):
        return [(w, z + 1j * self.ω) for w, z in super().연산자열(쌍들)]


class 홀수M(기본판정):
    def 허용(self, N, k):
        return super().허용(N, k) & (N % 2 == 1)


class 소수M(기본판정):
    def 허용(self, N, k):
        체 = np.ones(len(N), dtype=bool)
        체[:2] = False
        for q in range(2, int(len(N) ** 0.5) + 1):
            if 체[q]:
                체[q * q::q] = False
        return super().허용(N, k) & 체


class 최빈M(기본판정):
    def 집계(self, 가중, 해):
        return float(해[int(np.argmax(가중))])


class 중앙값M(기본판정):
    def 집계(self, 가중, 해):
        누적 = np.cumsum(가중)
        return float(해[int(np.argmax(누적 >= 누적[-1] / 2))])


class 균등분포M(기본판정):
    def 분포(self, n, p):
        return np.ones(n + 1) / (n + 1)


class 적응차수M(기본판정):
    def __init__(self):
        super().__init__()
        self._모드, self._직전 = "탐색", None
        self.구독자들.append(self._전이)

    @property
    def 차수(self):
        return 1 if self._모드 == "탐색" else 4

    def _전이(self, 값):
        if not isinstance(값, float):
            return
        변화 = 0.0 if self._직전 is None else abs(값 - self._직전)
        if self._모드 == "탐색" and 변화 > 0.05:
            self._모드 = "정밀"
        elif self._모드 == "정밀" and 변화 < 0.01:
            self._모드 = "탐색"
        self._직전 = 값


class 완화M(기본판정):
    def 판정(self, *a):
        self.완화횟수 = 0
        return super().판정(*a)

    def 기각처리(self, 기각, 다시):
        if isinstance(기각, 서로소아님) and 기각.자료["기준"] > 1 and self.완화횟수 < 3:
            self.완화횟수 += 1
            return 다시(기각.자료["기준"] // 2)
        return super().기각처리(기각, 다시)


class 관찰M(기본판정):
    def __init__(self):
        super().__init__()
        self.값들 = []
        self.구독자들.append(self.값들.append)


class 기록M(기본판정):
    def __init__(self):
        super().__init__()
        self.이력 = deque(maxlen=256)
        self.구독자들.append(self.이력.append)


표준 = {"켤레평균": 켤레평균M, "주파수이동": 주파수이동M, "홀수": 홀수M, "소수": 소수M, "최빈": 최빈M, "중앙값": 중앙값M,
      "균등분포": 균등분포M, "적응차수": 적응차수M, "완화": 완화M, "관찰": 관찰M, "기록": 기록M}


def 조합(*이름들):
    return type("일반_" + "_".join(이름들), tuple(표준[x] for x in 이름들) or (기본판정,), {})
