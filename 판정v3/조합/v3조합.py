"""v3 쪽: 기능 = 4단 형식의 칸을 바꾸는 협력 믹스인. 조합 = 다중 상속 한 줄."""
from collections import deque

import numpy as np

import 핵심 as H


class 관찰M(H.판정틀):
    칸 = ("구독자",)

    def __init__(self, **kw):
        super().__init__(**kw)
        self.관찰값 = []
        self.구독자들 += [self.관찰값.append, lambda v: None]


class 기록틀(H.판정틀):
    """요청을 '효과기록 + 처리'로 고정한 기반. 기록 기능은 효과기록만 협력적으로 재정의한다."""

    def 효과기록(self, t, 값):
        pass

    def 요청(self, t, *값):
        self.효과기록(t, 값)
        return t.처리(self, *값)


class 기록M(기록틀):
    칸 = ("요청",)

    def __init__(self, **kw):
        super().__init__(**kw)
        self.기록 = []

    def 효과기록(self, t, 값):                            # 일괄 경로에서도 같은 기록을 남기는 칸
        self.기록.append(t.__name__)
        super().효과기록(t, 값)


class 녹화M(기록틀):
    칸 = ("요청",)

    def __init__(self, **kw):
        super().__init__(**kw)
        self.녹화 = deque(maxlen=256)

    def 효과기록(self, t, 값):
        self.녹화.append((t, 값))
        super().효과기록(t, 값)


class 최빈M(H.판정틀):
    칸 = ("집계",)

    def 집계(self, 가중, 해):
        return float(해[np.argmax(가중)])

    def 일괄집계(self, 가중행렬, 해):                      # 행마다 최빈 구간의 해
        return 해[np.argmax(가중행렬, axis=1)]


class 해석M(H.판정틀):                                   # 서로소(기준) & 홀수
    칸 = ("허용",)

    def 허용(self, N, 기준):
        return (np.gcd(N, 기준) == 1) & (N % 2 == 1)


class 소수M(H.판정틀):                                   # 소수 길이만 (해석M과 같은 칸 → 충돌)
    칸 = ("허용",)

    def 허용(self, N, 기준):
        s = np.ones(len(N), dtype=bool)
        s[:2] = False
        for k in range(2, int(len(N) ** 0.5) + 1):
            if s[k]:
                s[k * k::k] = False
        return s


class 합성M(H.판정틀):
    칸 = ("연산자열",)

    def 연산자열(self, z):
        return [(0.5, z), (0.5, z.conjugate()), (1.0, -0.5 + 0j)]


class 상태M(H.판정틀):
    칸 = ("차수",)
    일괄가능 = False                                     # 결과가 다음 판정의 차수를 바꿈

    def __init__(self, **kw):
        super().__init__(**kw)
        self._모드, self._직전 = "탐색", None
        self.구독자들.append(self._전이)

    @property
    def 차수(self):
        return 1 if self._모드 == "탐색" else 3

    def _전이(self, 값):
        변화 = 0.0 if self._직전 is None else abs(값 - self._직전)
        if self._모드 == "탐색" and 변화 > 0.05:
            self._모드 = "정밀"
        elif self._모드 == "정밀" and 변화 < 0.01:
            self._모드 = "탐색"
        self._직전 = 값


class 완화기각R(H.서로소아님):
    @classmethod
    def 처리(cls, 판정기, 기준, 길이, 점화식=None, 구간=None):
        if 기준 > 1 and 판정기.완화횟수 < 3:
            판정기.완화횟수 += 1
            return 판정기.종속변수(점화식, 구간, 기준 // 2)
        return super().처리(판정기, 기준, 길이)


class 완화M(H.판정틀):
    칸 = ("기각",)
    기각효과 = 완화기각R

    def 판정(self, *a):
        self.완화횟수 = 0                                 # 판정마다 초기화 (결함 수정판)
        return super().판정(*a)


믹스인 = {"관찰": 관찰M, "기록": 기록M, "녹화": 녹화M, "최빈": 최빈M, "해석": 해석M, "소수": 소수M,
         "합성": 합성M, "상태": 상태M, "완화": 완화M}


def 충돌(기능들):
    """같은 칸을 둘 이상이 재정의하면 충돌. ('요청'·'구독자'는 협력형이라 겹쳐도 됨)"""
    협력형 = {"요청", "구독자"}
    본 = {}
    for f in 기능들:
        for 칸 in getattr(믹스인.get(f), "칸", ()):
            if 칸 in 협력형:
                continue
            if 칸 in 본:
                return f"{본[칸]}·{f} → '{칸}' 칸"
            본[칸] = f
    return None


def 만들기(기능들, 변환=None):
    클래스들 = tuple(믹스인[f] for f in 기능들 if f in 믹스인) or (H.판정틀,)
    조합 = type("조합_" + "_".join(기능들), 클래스들, {})
    if 변환 is not None:
        조합 = 변환(조합)
    d = 조합()
    호출 = d.판정
    if "프록시" in 기능들:                               # key에 설정 포함 (결함 수정판)
        표, 이름 = {}, 조합.__name__

        def 호출(z, n, p, k, _f=d.판정):
            키 = (z, n, p, k, d.차수, d.h, 이름)
            v = 표.get(키)
            if v is None:
                v = 표[키] = _f(z, n, p, k)
            return v
    return d, 호출


def 실행(기능들, 작업목록, 변환=None, 일괄=False):
    d, 호출 = 만들기(기능들, 변환)
    if 일괄:
        from 가속 import 일괄판정
        r = 일괄판정(d, 작업목록, 작업자수=3 if "작업자풀" in 기능들 else 1, 프록시="프록시" in 기능들)
        if r is not None:
            return r
    if "작업자풀" in 기능들:
        결과 = [None] * len(작업목록)
        대기열 = deque(enumerate(작업목록))

        class 작업자(H.작업):
            def 한단계(self, 환):
                if not 대기열:
                    return H.끝
                i, 일 = 대기열.popleft()
                결과[i] = 호출(*일)
                return H.진행

        H.스케줄([작업자() for _ in range(3)], H.점화식_차례(3), None)
        return 결과
    return [호출(*일) for 일 in 작업목록]


def 캐시비우기():
    for f in (H.파데, H.분포_점화식, H.서로소_마스크, H.격자, H.고정구간):
        f.cache_clear()
