"""인증구간 — 구간판정의 값구간을 '참값을 반드시 감싸는 구간'으로 바꾸고, 두 층을 한 번에 판정하는 믹스인

    구간판정M.값구간(값) = 값 ± 오차한계      ← 선언한 폭. 참값이 그 안에 있다는 보장이 없다
    인증구간M            = 층마다 [참값의 아래 끝, 위 끝] ← 정확한 정수 산술. 참값은 반드시 이 안에 있다

한 번의 판정에서 두 참값을 모두 본다 (칼럼 6–7장의 층의 사슬: 식 → 해).

    식 층  참값 = 의도한 식의 정확한 값 (파데 점화식 R(zh)^N)   — 구현 층의 기준. 계산값과는 반올림만큼 다르다
    해 층  참값 = 미분방정식 u′ = z·u 의 해 e^(z·h·N)          — 정확도 층의 기준. 절단 오차만큼 식과 다르다

    층마다 분류: 안 ← 구간 ⊂ 허용범위,  밖 ← 구간 ∩ 허용범위 = ∅  →  표[안 + 2·밖] (0 미결, 1 증명, 2 반례)
    합치기:      어느 층이든 반례면 반례 (앞 층부터) > 하나라도 미결이면 미결 > 모두 증명이면 증명
    결과 타입:   증명 / 식반례(의도한 식의 값이 범위 밖) / 해반례(미분방정식의 해가 범위 밖) / 미결
                 반례 둘은 반례를 상속한다 — return 은 여전히 하나

계산은 유리수로, 초월수는 구간으로
  · 입력(극점 z, 걸음 h, 가중치 w, 분포 값)은 부동소수의 '정확한 유리수 값'으로 읽는다 (float.as_integer_ratio).
  · 파데 R(x)는 계수가 유리수인 유리식이라 정확한 분수로 계산한다.
  · e^x는 초월수라 등식이 불가능하다. 테일러 부분합(정확한 분수) + 나머지 상한으로 가두고,
    x를 2^k로 나눠 |x| ≤ 1/2에서 계산한 뒤 k번 제곱한다.
  · 구간 산술은 2^−256 단위의 정수로 하고, 아래 끝은 내림·위 끝은 올림이다 (방향 반올림).
    그래서 구간의 모든 계산 단계가 참값을 감싸는 방향으로만 넓어진다.
  · 마지막 구간 끝은 부동소수로 바꿀 때도 바깥쪽으로 한 칸 민다.

선택형 집계 (최빈·중앙값처럼 길이 N 하나를 골라 그 값을 내는 패턴)
  패턴이 인증집계(가중) → N 을 주면, 그 N의 인증 구간이 값의 인증 구간이 된다. 가중은 부동소수 그대로의 정확한 값이다.

인증할 수 없는 층은 판정하지 않는다
  해 칸을 바꾼 조합, 집계 칸을 바꾸고 인증집계를 주지 않은 조합(값의 뜻이 달라짐), 극점이나 가중치가 수가 아닌 조합은 두 층 모두, 점화식효과를 바꾼 조합은
  식 층을 (−∞, ∞)로 돌려준다. 이 구간은 어떤 허용범위와도 경계에 걸치므로 그 층은 '미결'이다.
  허용 칸(정수 마스크)은 어떤 패턴이 바꿔도 그 마스크를 그대로 따라 계산하므로 인증할 수 있다.

비용: 구간 길이 n에 비례한다 (n = 2000에서 판정 한 번에 수십 ms). 빠른 경로가 아니라 증명이 필요할 때 붙이는 믹스인이다.
"""
import math
from fractions import Fraction

import numpy as np

import 골격 as H
import 구간판정 as G

P = 256                                   # 고정소수점 자릿수 (2^−P 단위)
_한 = 1 << P
최대길이 = 20000                          # 이보다 긴 구간 분포는 인증하지 않는다 (비용 상한)


# ═══ 방향 반올림 구간 산술 (정수 쌍 (아래, 위), 값 = 정수 × 2^−P) ═══
def _구간(fr):
    """정확한 분수 → 그 값을 감싸는 고정소수점 구간"""
    n, d = fr.numerator, fr.denominator
    return ((n << P) // d, -((-n << P) // d))


def _더(a, b):
    return (a[0] + b[0], a[1] + b[1])


def _빼(a, b):
    return (a[0] - b[1], a[1] - b[0])


def _곱(a, b):
    p = (a[0] * b[0], a[0] * b[1], a[1] * b[0], a[1] * b[1])
    return (min(p) >> P, -((-max(p)) >> P))                 # 아래 끝 내림, 위 끝 올림


def _복소곱(x, y):
    (ar, ai), (br, bi) = x, y
    return (_빼(_곱(ar, br), _곱(ai, bi)), _더(_곱(ar, bi), _곱(ai, br)))


def _분수(x):
    """수 → 정확한 분수 (부동소수의 정확한 값). 복소수면 (실수부, 허수부)."""
    z = complex(x)
    return Fraction(z.real), Fraction(z.imag)


def _복소지수(xr, xi):
    """e^(xr + i·xi)를 감싸는 복소 구간. 테일러 부분합 + 나머지 상한, 반으로 나눠 계산한 뒤 제곱."""
    k, 크기 = 0, abs(xr) + abs(xi)
    while 크기 > Fraction(1, 2):
        크기 /= 2
        k += 1
    yr, yi = xr / (1 << k), xi / (1 << k)                  # |y| ≤ |yr| + |yi| ≤ 1/2
    sr, si = Fraction(1), Fraction(0)
    tr, ti = Fraction(1), Fraction(0)
    j, 항크기 = 0, Fraction(1)
    while True:
        j += 1
        tr, ti = (tr * yr - ti * yi) / j, (tr * yi + ti * yr) / j
        sr, si = sr + tr, si + ti
        항크기 = 항크기 * 크기 / j
        if 항크기 * (1 << (P + 8)) < 1:                    # 남은 꼬리 ≤ 다음 항 × 2 (|y| ≤ 1/2이므로 등비로 눌림)
            break
    꼬리 = 항크기 * 크기 / (j + 1) * 2
    w = (꼬리.numerator << P) // 꼬리.denominator + 1
    re, im = _구간(sr), _구간(si)
    z = ((re[0] - w, re[1] + w), (im[0] - w, im[1] + w))
    for _ in range(k):
        z = _복소곱(z, z)
    return z


def _파데(xr, xi, m):
    """exp(x)의 (m,m) 파데 R(x) = P(x)/P(−x) — 계수가 유리수인 유리식이라 정확한 분수로 계산"""
    c = [Fraction(math.factorial(2 * m - j) * math.factorial(m),
                  math.factorial(2 * m) * math.factorial(j) * math.factorial(m - j)) for j in range(m + 1)]
    pr = pi = qr = qi = Fraction(0)
    ur, ui = Fraction(1), Fraction(0)                       # x^j
    for j in range(m + 1):
        pr, pi = pr + c[j] * ur, pi + c[j] * ui
        s = -1 if j % 2 else 1
        qr, qi = qr + s * c[j] * ur, qi + s * c[j] * ui
        ur, ui = ur * xr - ui * xi, ur * xi + ui * xr
    분모 = qr * qr + qi * qi
    rr, ri = (pr * qr + pi * qi) / 분모, (pi * qr - pr * qi) / 분모
    return (_구간(rr), _구간(ri))


def _바깥_부동소수(fr, 아래):
    """정확한 분수 → 그 값을 넘지 않는(아래) 또는 넘는(위) 가장 가까운 부동소수"""
    f = float(fr)
    if 아래 and Fraction(f) > fr:
        f = math.nextafter(f, -math.inf)
    if not 아래 and Fraction(f) < fr:
        f = math.nextafter(f, math.inf)
    return f


# ═══ 결과 타입: 어느 층에서 틀렸는지 ═══
class 식반례(G.반례):                                  # 처리기는 구간결과에서 상속
    pass


class 해반례(G.반례):
    pass


# ═══ 믹스인 ═══
class 인증구간M(G.구간판정M):
    """두 층의 인증 구간을 계산하고 한 결과로 합친다."""
    인증불가 = (-math.inf, math.inf)
    층들 = ("식", "해")                             # 하나만 보려면 ("식",) 또는 ("해",)
    반례효과들 = {"식": 식반례, "해": 해반례}

    def 연산자열(self, 연산자들):
        쌍 = super().연산자열(연산자들)
        self._쌍, self._h, self._차수 = list(쌍), self.h, self.차수   # 판정을 시작한 순간의 설정
        return 쌍

    def 종속변수(self, 점화식, 구간, 기준):
        self._구간, self._기준, self._층구간 = 구간, 기준, {}
        return super().종속변수(점화식, 구간, 기준)

    # ── 층마다 무엇을 참값으로 보나 ──
    def 인증가능(self, 층):
        cls = type(self)
        집계됨 = cls.집계 is H.골격틀.집계 or callable(getattr(cls, "인증집계", None))   # 선택형 집계는 인증집계로
        값의뜻 = cls.해 is H.골격틀.해 and 집계됨 and not {"해", "집계"} & set(self.__dict__)
        return 값의뜻 and (층 != "식" or cls.점화식효과 is H.점화식요청)

    def 한걸음(self, 층, xr, xi):
        """걸음 하나의 배율을 감싸는 복소 구간: 식 층은 파데 R(x), 해 층은 e^x"""
        return _파데(xr, xi, self._차수) if 층 == "식" else _복소지수(xr, xi)

    # ── 분류: 층마다 표[안 + 2·밖], 우선순위로 하나를 고른다 ──
    def 분류(self, 값):
        if self.허용범위 is None or isinstance(값, H.판정예외):
            return self.그대로효과
        a, b = self.허용범위
        칸들 = []
        for 층 in self.층들:
            lo, hi = self.층구간(층)
            안 = a <= lo and hi <= b                       # 구간 ⊂ 범위
            밖 = hi < a or b < lo                          # 구간 ∩ 범위 = ∅
            칸들.append((층, 안 + 2 * 밖))
        층, 칸 = min(칸들, key=lambda x: (2, 0, 1).index(x[1]))   # 반례 > 미결 > 증명, 같으면 앞 층
        self._결정층 = 층
        return (self.미결효과, self.증명효과, self.반례효과들[층])[칸]

    def 값구간(self, 값):
        """결과에 담을 구간: 판정을 정한 층의 인증 구간"""
        return self.층구간(getattr(self, "_결정층", self.층들[0]))

    def 층구간(self, 층):
        """그 층의 참값을 감싸는 구간 (판정 한 번에 층마다 한 번만 계산)"""
        저장 = getattr(self, "_층구간", None)
        if 저장 is None:
            return self.인증불가
        if 층 not in 저장:
            저장[층] = self._계산(층)
        return 저장[층]

    def _계산(self, 층):
        쌍, 구간, 기준 = getattr(self, "_쌍", None), self._구간, self._기준
        if 쌍 is None or not self.인증가능(층) or len(구간) - 1 > 최대길이:
            return self.인증불가
        if not all(isinstance(w, (int, float)) and isinstance(z, (int, float, complex)) for w, z in 쌍):
            return self.인증불가
        n = len(구간) - 1
        마스크 = self.허용(H.격자(n), 기준)
        h = Fraction(self._h)
        # 연산자마다 걸음 배율 F와 F^N의 실수부 구간을 누적 → T_N = Σ w·Re(F^N)
        T = [(0, 0)] * (n + 1)
        for w, z in 쌍:
            zr, zi = _분수(z)
            F = self.한걸음(층, zr * h, zi * h)
            W = _구간(Fraction(w))
            cur = ((_한, _한), (0, 0))
            for N in range(n + 1):
                T[N] = _더(T[N], _곱(W, cur[0]))
                cur = _복소곱(cur, F)
        if type(self).집계 is not H.골격틀.집계:                  # 선택형 집계: 패턴이 고른 길이 N의 T_N이 곧 값
            N = self.인증집계(구간 * 마스크)
            if not (isinstance(N, (int, np.integer)) and 0 <= N <= n):
                return self.인증불가
            return (_바깥_부동소수(Fraction(T[N][0], _한), True), _바깥_부동소수(Fraction(T[N][1], _한), False))
        # 값 = Σ g_N·T_N / Σ g_N,  g_N = 분포 × 마스크 (부동소수의 정확한 값, 음이 아님)
        항 = [(N, float(구간[N]).as_integer_ratio()) for N in range(n + 1) if 마스크[N] and 구간[N] > 0]
        if not 항:
            return self.인증불가
        K = max(d.bit_length() - 1 for _, (_, d) in 항)        # 분모는 모두 2의 거듭제곱
        합 = 아래 = 위 = 0
        for N, (gn, gd) in 항:
            s = gn << (K - (gd.bit_length() - 1))
            합 += s
            아래 += s * T[N][0]
            위 += s * T[N][1]
        return (_바깥_부동소수(Fraction(아래, 합 << P), True), _바깥_부동소수(Fraction(위, 합 << P), False))
