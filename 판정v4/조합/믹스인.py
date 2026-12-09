"""v4 쪽: 기능 = 4단 형식의 칸을 바꾸는 협력 믹스인. 조합 = 다중 상속 한 줄."""
import math
from collections import deque

import numpy as np

import 패턴키트 as K
import 핵심 as H
from 조합 import 형제가림


@K.패턴("관찰")
class 관찰M(K.패턴M):
    칸 = ("구독자",)
    성질 = "투명"

    def __init__(self, **kw):
        super().__init__(**kw)
        self.관찰값 = []
        self.구독자들 += [self.관찰값.append, lambda v: None]


class 기록틀(K.패턴M):
    """요청을 '효과기록 + 처리'로 고정한 기반. 기록 기능은 효과기록만 협력적으로 재정의한다."""
    칸 = ("요청",)
    협력 = ("효과기록",)
    성질 = "투명"

    def 효과기록(self, t, 값):
        pass

    def 요청(self, t, *값):
        self.효과기록(t, 값)
        return t.처리(self, *값)


@K.패턴("기록")
class 기록M(기록틀):
    칸 = ("요청",)

    def __init__(self, **kw):
        super().__init__(**kw)
        self.기록 = []

    def 효과기록(self, t, 값):                            # 일괄 경로에서도 같은 기록을 남기는 칸
        self.기록.append(t.__name__)
        super().효과기록(t, 값)


@K.패턴("녹화")
class 녹화M(기록틀):
    칸 = ("요청",)

    def __init__(self, **kw):
        super().__init__(**kw)
        self.녹화 = deque(maxlen=256)

    def 효과기록(self, t, 값):
        self.녹화.append((t, 값))
        super().효과기록(t, 값)


@K.패턴("최빈")
class 최빈M(K.패턴M):
    칸 = ("집계",)

    def 집계(self, 가중, 해):
        return float(해[np.argmax(가중)])

    def 인증집계(self, 가중):                              # 선택형 집계: 고른 길이 N (인증구간이 그 N의 구간을 값으로 씀)
        return int(np.argmax(가중))

    def 일괄집계(self, 가중행렬, 해):                      # 행마다 최빈 구간의 해
        return 해[np.argmax(가중행렬, axis=1)]

    def 명세_최빈(self):
        """가중이 가장 큰 길이의 해를 고른다 (순차·일괄·인증 세 경로 모두)"""
        g = np.random.default_rng(0)
        가중행렬, 해 = g.random((8, 50)), g.random(50)
        return all(self.집계(w, 해) == 해[np.argmax(w)] == 해[self.인증집계(w)] for w in 가중행렬) and \
            bool(np.array_equal(self.일괄집계(가중행렬, 해), [self.집계(w, 해) for w in 가중행렬]))


@K.패턴("해석")
class 해석M(K.패턴M):                                   # 서로소(기준) & 홀수
    칸 = ("허용",)

    def 허용(self, N, 기준):
        return (np.gcd(N, 기준) == 1) & (N % 2 == 1)

    def 명세_홀수서로소(self):
        """기준과 서로소이면서 홀수인 길이만 허용한다"""
        N = np.arange(200)
        return all(list(self.허용(N, k)) == [math.gcd(i, k) == 1 and i % 2 == 1 for i in range(200)]
                   for k in (1, 6, 7, 10, 30))


@K.패턴("소수")
class 소수M(K.패턴M):                                   # 소수 길이만 (해석M과 같은 칸 → 충돌)
    칸 = ("허용",)

    def 허용(self, N, 기준):
        s = np.ones(len(N), dtype=bool)
        s[:2] = False
        for k in range(2, int(len(N) ** 0.5) + 1):
            if s[k]:
                s[k * k::k] = False
        return s

    def 명세_소수(self):
        """소수인 길이만 허용한다"""
        return list(self.허용(np.arange(300), 7)) == [i > 1 and all(i % q for q in range(2, i)) for i in range(300)]


@K.패턴("합성")
class 합성M(K.패턴M):
    칸 = ("연산자열",)

    def 연산자열(self, 연산자들):                         # 연산자마다 z와 켤레를 반씩, 상수항은 한 번
        쌍 = super().연산자열(연산자들)
        return [(0.5 * w, z) for w, z in 쌍] + [(0.5 * w, z.conjugate()) for w, z in 쌍] + [(1.0, -0.5 + 0j)]

    def 명세_켤레평균(self):
        """z와 켤레 z를 반씩 섞고(실수 판정) 상수항 하나를 가중 1로 더한다"""
        for z in (2j, 1 + 3j, -0.5 + 0.25j):
            쌍 = self.연산자열(z)
            가중 = {w for w, x in 쌍 if x in (z, z.conjugate())}
            if 가중 != {0.5} or sum(w for w, _ in 쌍) != 2.0 or len(쌍) != 3:
                return False
        return True


@K.패턴("상태")
class 상태M(K.패턴M):
    칸 = ("차수",)
    성질 = "상태적"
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

    def 명세_모드전이(self):
        """탐색(차수 1)에서 0.05보다 크게 변하면 정밀(차수 3), 정밀에서 0.01보다 작게 변하면 탐색"""
        기대 = [(0.0, 1), (0.04, 1), (0.10, 3), (0.12, 3), (0.13, 3), (0.139, 1), (0.2, 3), (0.211, 3), (0.205, 1)]
        for 값, 차수 in 기대:
            self._전이(값)
            if self.차수 != 차수:
                return False
        return True


class 완화기각R(H.서로소아님):
    @classmethod
    def 처리(cls, 판정기, 기준, 길이, 점화식=None, 구간=None):
        if 기준 > 1 and 판정기.완화횟수 < 3:
            판정기.완화횟수 += 1
            return 판정기.종속변수(점화식, 구간, 기준 // 2)
        return super().처리(판정기, 기준, 길이)


@K.패턴("완화")
class 완화M(K.패턴M):
    칸 = ("기각",)
    기각효과 = 완화기각R

    def 판정(self, *a):
        self.완화횟수 = 0                                 # 판정마다 초기화 (결함 수정판)
        return super().판정(*a)

    def 명세_반으로완화(self):
        """서로소아님으로 거부되면 기준을 반으로 줄여 최대 세 번 다시 판정한다 (횟수는 판정마다 새로 센다)"""
        기본 = H.판정틀()
        for k in (1, 2, 3, 8, 10, 12, 16, 20, 30, 64):
            j, 기대 = 0, 기본.판정(2j, 10, 1.0, k)
            while isinstance(기대, H.서로소아님) and (k >> j) > 1 and j < 3:
                j += 1
                기대 = 기본.판정(2j, 10, 1.0, k >> j)
            for _ in range(2):                           # 같은 인스턴스로 두 번
                r = self.판정(2j, 10, 1.0, k)
                if isinstance(기대, float) and not (isinstance(r, float) and abs(r - 기대) <= 1e-12):
                    return False
                if not isinstance(기대, float) and not (isinstance(r, H.기각) and r.기준 == 기대.기준):
                    return False
        return True


믹스인 = {"관찰": 관찰M, "기록": 기록M, "녹화": 녹화M, "최빈": 최빈M, "해석": 해석M, "소수": 소수M,
         "합성": 합성M, "상태": 상태M, "완화": 완화M}


def 충돌(기능들):
    """조합을 만들기 전에 거부할 사유를 돌려준다(없으면 None). 두 단계로 본다.
      1) 칸 선언: 같은 칸을 둘 이상이 재정의 ('요청'·'구독자'는 협력형이라 겹쳐도 됨)
      2) 형제가림: 선언과 무관하게 클래스 자체를 읽어, 조용히 가려지는 정의와 인스턴스가 나눠 쓰는 가변 상태를 찾는다"""
    협력형 = {"요청", "구독자"}
    본 = {}
    for f in 기능들:
        for 칸 in getattr(믹스인.get(f), "칸", ()):
            if 칸 in 협력형:
                continue
            if 칸 in 본:
                return f"{본[칸]}·{f} → '{칸}' 칸"
            본[칸] = f
    클래스들 = tuple(믹스인[f] for f in 기능들 if f in 믹스인)
    if not 클래스들:
        return None
    이름표 = {c.__name__: f for f, c in 믹스인.items()}
    문제 = 형제가림.검사(type("조합검사", 클래스들, {}), tuple(H.판정틀.__mro__), 무시=K.메타)
    if not 문제:
        return None
    종류, 이름, 이긴, 가려진 = 문제[0]
    if 종류 == "가림":
        return f"{이름표.get(이긴, 이긴)}·{'·'.join(이름표.get(s, s) for s in 가려진)} → '{이름}' 가림 (super로 잇지 않음)"
    return f"{이름표.get(이긴, 이긴)} → '{이름}' 공유 상태 (모든 인스턴스가 나눠 씀)"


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
