"""인증구간 — 부수적인 정확도 확인: 판정값의 참값을 '반드시 감싸는 구간'으로 가두고 증명·반례·미결을 가른다

판정틀의 판정을 고치지 않는다. 판정기의 `해부`(중간값)를 받아 바깥에서 계산한다.

    층    참값                                              어긋나면
    식    의도한 식의 정확한 값 (파데 점화식 R(z/n)^N)       식반례 — 구현이 의도한 식과 다름 (반올림 이상)
    해    미분방정식 u′ = z·u 의 해 e^(z·N/n)               해반례 — 의도한 식이 해와 다름 (절단 오차)

    function 분류(구간):
        안 ← 구간 ⊂ 허용범위        # 서로소: 구간이 범위 밖과 겹치지 않음
        밖 ← 구간 ∩ 허용범위 = ∅    # 서로소: 구간이 범위와 겹치지 않음
        return 표[안 + 2·밖]        # 0 미결, 1 증명, 2 반례
    층을 합치기: 어느 층이든 반례면 반례(앞 층부터) > 하나라도 미결이면 미결 > 모두 증명이면 증명

계산은 유리수로, 초월수는 구간으로
  · 입력(극점, 가중, 분포 값)은 부동소수의 정확한 유리수 값으로 읽는다.
  · 파데 R(x)는 정확한 분수로, e^x는 테일러 부분합 + 나머지 상한으로 가둔다 (x를 2^k로 나눠 계산한 뒤 k번 제곱).
  · 구간 산술은 2^−256 단위 정수로, 아래 끝은 내림·위 끝은 올림. 마지막 구간 끝도 바깥쪽 부동소수로.
판정 자체가 거부·기각되는 입력이면 그 결과를 그대로 돌려준다.
인증할 수 없는 경우는 (−∞, ∞) → 미결:
  집계 칸을 채웠는데 인증집계(고른 길이 N)를 주지 않은 조합, 기각처리로 기준이 바뀐 판정, 너무 긴 구간(최대길이)
"""
import math
from fractions import Fraction

import numpy as np

from 틀 import 미결, 식반례, 증명, 판정예외, 해반례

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



인증불가 = (-math.inf, math.inf)


def 층구간(판정기, 입력, 층):
    """그 층의 참값을 감싸는 (아래, 위). 인증할 수 없으면 (−∞, ∞)."""
    중간 = 판정기.해부(*입력)
    if isinstance(중간, 판정예외):
        return 인증불가
    쌍들, n, 분포, 허용, m = 중간["쌍들"], 중간["n"], 중간["분포"], 중간["허용"], 중간["차수"]
    집계P = type(판정기)._차례["집계"]
    if n > 최대길이 or (집계P and "인증집계" not in 집계P[0].칸구현):
        return 인증불가
    h = Fraction(1, n)
    T = [(0, 0)] * (n + 1)
    for w, z in 쌍들:
        zr, zi = _분수(z)
        F = _파데(zr * h, zi * h, m) if 층 == "식" else _복소지수(zr * h, zi * h)
        W = _구간(Fraction(w))
        cur = ((_한, _한), (0, 0))
        for N in range(n + 1):
            T[N] = _더(T[N], _곱(W, cur[0]))
            cur = _복소곱(cur, F)
    가중 = 분포 * 허용
    if 가중.sum() <= 0:
        return 인증불가
    if 집계P:                                               # 선택형 집계: 고른 길이 N 의 T_N 이 곧 값
        try:
            N = 판정기._부름("인증집계", 집계P[0], 가중 / 가중.sum())
        except 판정예외:
            return 인증불가
        return (_바깥_부동소수(Fraction(T[N][0], _한), True), _바깥_부동소수(Fraction(T[N][1], _한), False))
    항 = [(N, float(가중[N]).as_integer_ratio()) for N in range(n + 1) if 가중[N] > 0]
    K = max(d.bit_length() - 1 for _, (_, d) in 항)
    합 = 아래 = 위 = 0
    for N, (gn, gd) in 항:
        s = gn << (K - (gd.bit_length() - 1))
        합 += s
        아래 += s * T[N][0]
        위 += s * T[N][1]
    return (_바깥_부동소수(Fraction(아래, 합 << P), True), _바깥_부동소수(Fraction(위, 합 << P), False))


def 인증(판정기, 입력, 허용범위, 층들=("식", "해")):
    """판정 결과가 허용범위 안에 있음을 층마다 증명 / 반례 / 미결 로. 결과는 값 (raise 없음)."""
    중간 = 판정기.해부(*입력)
    if isinstance(중간, 판정예외):                          # 판정 자체가 거부·기각이면 그 결과를 그대로
        return 중간
    a, b = 허용범위
    칸들 = []
    구간들 = {}
    for 층 in 층들:
        lo, hi = 구간들[층] = 층구간(판정기, 입력, 층)
        안 = a <= lo and hi <= b                       # 구간 ⊂ 범위
        밖 = hi < a or b < lo                          # 구간 ∩ 범위 = ∅
        칸들.append((층, 안 + 2 * 밖))
    층, 칸 = min(칸들, key=lambda x: (2, 0, 1).index(x[1]))     # 반례 > 미결 > 증명, 같으면 앞 층
    타입 = (미결, 증명, {"식": 식반례, "해": 해반례}[층])[칸]
    return 타입("허용범위", f"[{a:.17g}, {b:.17g}] 에 대해 {층} 층", 구간=구간들[층], 층=층)
