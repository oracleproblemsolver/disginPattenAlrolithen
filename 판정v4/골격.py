"""골격 — 보안 칸이 없는 4단 형식 판정 골격 (보안이 들어간 판정틀은 핵심.py)

    function 판정(…):
        for 미분연산자:      # 점화식을 넣는다
        if 독립시행:         # 매개변수(적분구간)를 낳는다
        try:
            return 종속변수  # 적분구간 길이 N과 기준이 서로소(gcd = 1)인 칸만 허용
        except 판정예외:     # 바깥 코드가 던진 것만 — 기각·거부는 값으로 돌아온다
    (구간판정.py) 종속변수 → 분류: 값의 구간과 허용범위의 서로소(두 집합)로 증명·반례·미결

정적 층  예외 '타입' 상속. 처리기는 클래스메서드 `처리(판정기, *값)`이고 하위 타입이 상속한다.
         정상 흐름에서는 예외 인스턴스를 만들지도 던지지도 않는다 → 생성 비용·메모리 0.
         처리기 없는 구체 타입은 클래스 정의 순간 거부된다.
동적 층  구조체(골격틀, 작업). 재개 지점은 필드에 있다.
골격     try/except는 `골격틀.판정` 한 곳에만 있고 모든 패턴은 이를 상속한다.
         패턴은 네 칸(연산자열 / 독립시행 / 종속변수 / 예외처리)과 그 하위 훅만 재정의한다.
"""
import math
from collections import deque
from functools import lru_cache

import numpy as np
import numpy.fft  # noqa: F401  — 지연 임포트가 판정 도중 일어나지 않도록


# ═══════════════════════ 정적 층: 예외 타입 상속 ═══════════════════════
class 판정예외(Exception):
    추상 = True

    def __init_subclass__(cls, **kw):
        super().__init_subclass__(**kw)
        if "추상" not in cls.__dict__:
            cls.추상 = False
        if not cls.추상 and cls.처리.__func__ is 판정예외.처리.__func__:
            raise TypeError(f"{cls.__name__}: 처리기가 없습니다 (상속받을 처리기도 없음)")

    @classmethod
    def 경로(cls):
        return ".".join(c.__name__ for c in reversed(cls.__mro__) if issubclass(c, 판정예외))

    @classmethod
    def 처리(cls, 판정기, *값):
        return NotImplemented

    @classmethod
    def 받기(cls, 방문자, *값):                       # 비지터: MRO를 따라 가장 가까운 방문_
        표 = type(방문자).__dict__
        for c in cls.__mro__:
            f = 표.get("방문_" + c.__name__)
            if f is not None:
                return f(방문자, cls, *값)
        return None


class 효과(판정예외):
    추상 = True


class 생성효과(효과):
    추상 = True


class 행동효과(효과):
    추상 = True


class 점화식요청(생성효과):                           # (가중치, 극점) → (가중치, |z|, arg z)
    @classmethod
    def 처리(cls, 판정기, 쌍):
        w, 극점 = 쌍
        r, φ = 파데(극점 * 판정기.h, 판정기.차수)
        return w, r, φ


class 시행(행동효과):                                 # 독립시행 → 적분구간 길이의 분포
    @classmethod
    def 처리(cls, 판정기, 횟수, 확률):
        return 판정기.분포전략(횟수, 확률)


class 통지(행동효과):
    @classmethod
    def 처리(cls, 판정기, 값):
        for 구독자 in 판정기.구독자들:
            구독자(값)


class 기각(판정예외):
    """판정 결과(값). 기각될 때만 인스턴스를 만든다."""
    추상 = False

    def __init__(self, 기준, 길이):
        super().__init__(기준, 길이)
        self.기준, self.길이 = 기준, 길이

    @classmethod
    def 처리(cls, 판정기, 기준, 길이, 점화식=None, 구간=None):
        return cls(기준, 길이)

    def __repr__(self):
        return f"{type(self).__name__}(기준={self.기준}, 길이={self.길이})"

    def __eq__(self, 다른):
        return type(self) is type(다른) and (self.기준, self.길이) == (다른.기준, 다른.길이)

    def __hash__(self):                                # [결함수정] == 와 같은 기준으로 해시
        return hash((type(self), self.기준, self.길이))


class 서로소아님(기각):
    pass


# ═══════════════════════ 계산: 점화식·변환 + key→value 캐시 ═══════════════════════
@lru_cache(maxsize=4096)                              # [결함수정] 캐시 상한
def 파데(x, m):
    """exp(x)의 (m,m) 파데 = 연분수 수렴자. 극형식 (|z|, arg z)."""
    c = [math.factorial(2 * m - j) * math.factorial(m)
         / (math.factorial(2 * m) * math.factorial(j) * math.factorial(m - j)) for j in range(m + 1)]
    z = sum(c[j] * x ** j for j in range(m + 1)) / sum(c[j] * (-x) ** j for j in range(m + 1))
    return abs(z), math.atan2(z.imag, z.real)


@lru_cache(maxsize=256)
def 분포_점화식(n, p):
    """같은 확률 n회: 이항 점화식을 로그 누적합으로 닫는다."""
    if p <= 0.0:
        return 고정구간(0, n)
    k = np.arange(n)
    시작 = n * math.log1p(-p)
    d = np.exp(np.concatenate(([시작], 시작 + np.cumsum(np.log(n - k) - np.log(k + 1) + math.log(p / (1 - p))))))
    d.flags.writeable = False
    return d


@lru_cache(maxsize=64)
def 분포_푸리에(n, 확률들):
    """시행마다 확률이 다름: 특성함수의 곱 → 실수 역FFT."""
    n = len(확률들)
    θ = 2 * np.pi * np.arange(n // 2 + 1) / (n + 1)
    φ = np.ones_like(θ, dtype=complex)
    for p in 확률들:
        φ *= 1 - p + p * np.exp(-1j * θ)
    d = np.clip(np.fft.irfft(φ, n + 1), 0, None)
    d.flags.writeable = False
    return d


@lru_cache(maxsize=256)
def 고정구간(길이, n=None):
    """독립시행이 아닐 때: 구간 길이가 하나로 정해진 분포."""
    d = np.zeros((길이 if n is None else n) + 1)
    d[길이] = 1.0
    d.flags.writeable = False
    return d


@lru_cache(maxsize=256)
def 격자(n):
    N = np.arange(n + 1)
    N.flags.writeable = False
    return N


@lru_cache(maxsize=256)
def 서로소_마스크(n, 기준):
    m = np.gcd(격자(n), 기준) == 1
    m.flags.writeable = False
    return m


# ═══════════════════════ 동적 층: 골격틀 (4단 형식) ═══════════════════════
class 골격틀:
    h = 1e-3
    차수 = 2
    점화식효과, 시행효과, 통지효과, 기각효과 = 점화식요청, 시행, 통지, 서로소아님

    def __init__(self, 구독자들=(), 분포전략=분포_점화식):
        self.구독자들 = list(구독자들)
        self.분포전략 = 분포전략

    def 요청(self, 효과타입, *값):                    # 효과 처리 = 직접 호출 후 즉시 복귀
        return 효과타입.처리(self, *값)

    def 판정(self, 연산자들, 횟수, 확률, 기준):
        점화식 = []
        for 미분연산자 in self.연산자열(연산자들):                  # 점화식을 넣는다
            점화식.append(self.요청(self.점화식효과, 미분연산자))
        if self.독립시행(확률):                                     # 매개변수(적분구간)를 낳는다
            구간 = self.요청(self.시행효과, 횟수, 확률)
        else:
            구간 = 고정구간(횟수)
        try:
            return self.종속변수(점화식, 구간, 기준)                  # 적분구간 길이 N과 기준이 서로소(gcd = 1)인 칸만 허용
        except 판정예외 as e:
            return self.예외처리(e)                                 # 판정예외만 — 기각·거부는 값으로 돌아온다

    # ── 칸 1: for 미분연산자 ──
    def 연산자열(self, 연산자들):
        if isinstance(연산자들, (list, tuple)):
            return [(1.0, z) for z in 연산자들]
        return ((1.0, 연산자들),)

    # ── 칸 2: if 독립시행 ──
    def 독립시행(self, 확률):
        return isinstance(확률, tuple) or (확률 is not None and 확률 != 1.0)

    # ── 칸 3: try: return 종속변수 ──
    def 종속변수(self, 점화식, 구간, 기준):
        n = len(구간) - 1
        N = 격자(n)
        가중 = 구간 * self.허용(N, 기준)
        합 = float(가중.sum())
        if 합 < 1e-12:
            return self.요청(self.기각효과, 기준, n, 점화식, 구간)
        해 = self.해(점화식, N)
        if type(self).집계 is 골격틀.집계 and "집계" not in self.__dict__:
            값 = float(가중 @ 해) / 합                       # 기본 집계: 정규화 배열을 만들지 않는다
        else:
            값 = self.집계(가중 / 합, 해)
        self.요청(self.통지효과, 값)
        return 값

    def 허용(self, N, 기준):
        return 서로소_마스크(len(N) - 1, 기준)

    def 해(self, 점화식, N):                         # 선형 중첩: Σ w·|z|ᴺ·cos(N·arg z)
        합 = None
        for i in range(len(점화식)):
            w, r, φ = 점화식[i]
            항 = np.cos(N * φ)
            if r != 1.0:
                항 *= r ** N
            if w != 1.0:
                항 *= w
            합 = 항 if 합 is None else 합 + 항
        return 합

    def 집계(self, 가중, 해):
        return float(가중 @ 해)

    # ── 칸 4: except: 예외처리 ──
    def 예외처리(self, e):                            # 바깥 코드가 던진 판정예외만 여기로 온다
        return e


# ═══════════════════════ 동적 층: 단계 작업 + 점화식 스케줄러 ═══════════════════════
진행, 대기, 끝 = 0, 1, 2


class 작업:
    """멈췄다 이어 가는 일. 한단계()는 진행 / 대기 / 끝 을 반환한다.
    대기를 반환하면 스케줄러가 남은 간격을 버리고 바로 다음 작업으로 넘어간다."""

    def 한단계(self, 환경):
        return 끝


def 점화식_차례(작업수, 간격=8):
    """피보나치 mod 작업수 (피사노 주기 한 바퀴). 빠진 작업은 뒤에 붙인다."""
    시작 = (0, 1 % 작업수)
    a, b, 차례 = *시작, []
    while True:
        차례.append(b)
        a, b = b, (a + b) % 작업수
        if (a, b) == 시작:
            break
    for i in range(작업수):
        if i not in 차례:
            차례.append(i)
    return [(i, 간격) for i in 차례]


def 스케줄(작업들, 차례열, 환경, 최대단계=1_000_000):
    """간격 = 단계 수 → 결정적. 대기면 간격을 즉시 양보한다. 반환: (실행 단계, 대기 단계)"""
    살아있음 = [True] * len(작업들)
    남은수, t, 단계, 대기수 = len(작업들), 0, 0, 0
    while 남은수 and 단계 < 최대단계:
        i, 간격 = 차례열[t % len(차례열)]
        t += 1
        if not 살아있음[i]:
            continue
        if 간격 == 1:                                   # 간격 1: 반복자 없이 한 번
            단계 += 1
            결과 = 작업들[i].한단계(환경)
        else:
            한단계 = 작업들[i].한단계
            for _ in range(간격):
                단계 += 1
                결과 = 한단계(환경)
                if 결과:                               # 진행(0)이 아니면 멈춘다
                    break
        if 결과 == 끝:
            살아있음[i] = False
            남은수 -= 1
        elif 결과 == 대기:
            대기수 += 1
    return 단계, 대기수


def 상한녹화(상한=1024):
    """커맨드·비지터용 녹화 버퍼. 상한을 넘으면 오래된 것부터 버린다(메모리 상한 보장)."""
    return deque(maxlen=상한)
