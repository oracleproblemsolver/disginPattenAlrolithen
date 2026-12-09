"""계산 — 틀이 쓰는 수치 부품 (패턴과 무관한 순수 함수)

    미분방정식 u′ = z·u 를 걸음 h = 1/n 의 점화식 u_{N+1} = R(z·h)·u_N 으로 푼다.
    R은 e^x 의 파데(m, m) 근사:  R(x) = P(x) / P(−x),  P(x) = Σ c_j x^j
    독립시행 n번 중 성공 횟수 N (이항분포)이 적분구간 [0, N·h] 의 끝을 정한다.
"""
import math
from functools import lru_cache

import numpy as np


@lru_cache(maxsize=64)
def 파데계수(m):
    """P(x) = Σ c_j x^j 의 계수 (j = 0…m)"""
    return tuple(math.factorial(2 * m - j) * math.factorial(m)
                 / (math.factorial(2 * m) * math.factorial(j) * math.factorial(m - j)) for j in range(m + 1))


def 파데(x, m):
    """(R(x), 분모 P(−x)) — 분모가 0에 가까운지는 부르는 쪽(검문)이 본다"""
    c = 파데계수(m)
    분자 = sum(cj * x ** j for j, cj in enumerate(c))
    분모 = sum(cj * (-x) ** j for j, cj in enumerate(c))
    return (분자 / 분모 if 분모 != 0 else complex("nan")), 분모


def 이항(n, p):
    """N = 0…n 의 이항 확률. 점화식 P(N+1) = P(N)·(n−N)/(N+1)·p/(1−p) 를 로그 공간에서 누적 (0 < p < 1)"""
    N = np.arange(n)
    로그 = np.empty(n + 1)
    로그[0] = n * math.log1p(-p)
    로그[1:] = 로그[0] + np.cumsum(np.log((n - N) / (N + 1)) + math.log(p) - math.log1p(-p))
    P = np.exp(로그 - 로그.max())
    return P / P.sum()


def 포아송이항(확률들):
    """시행마다 확률이 다를 때 성공 횟수 N의 분포. 점화식: 시행 하나를 더할 때마다
    P_{j+1}(N) = P_j(N)·(1−p_j) + P_j(N−1)·p_j   (n² 연산, 정확)"""
    P = np.zeros(len(확률들) + 1)
    P[0] = 1.0
    for j, p in enumerate(확률들):
        P[1:j + 2] = P[1:j + 2] * (1 - p) + P[0:j + 1] * p
        P[0] *= 1 - p
    return P / P.sum()


def 포아송이항_푸리에(확률들):
    """같은 분포를 특성함수의 이산 푸리에 변환으로 (n log n 에 가깝게, 반올림 오차는 조금 더 큼)"""
    n = len(확률들)
    ω = np.exp(2j * np.pi * np.arange(n + 1) / (n + 1))
    p = np.asarray(확률들)
    로그특성 = np.log((1 - p)[None, :] + p[None, :] * ω[:, None]).sum(axis=1)
    P = np.fft.fft(np.exp(로그특성)).real / (n + 1)
    P = np.clip(P, 0, None)
    return P / P.sum()


def 한점(n, N):
    """확률이 0 또는 1인 시행: 길이 N 하나에 확률 1"""
    P = np.zeros(n + 1)
    P[N] = 1.0
    return P


def 서로소(N, 기준):
    """길이 N과 기준의 최대공약수가 1인 칸"""
    return np.gcd(N, 기준) == 1


def 피보나치차례(K, 길이):
    """작업 K개의 실행 차례: 피보나치 수 mod K (결정적이고, 모든 작업에 차례가 돌아간다)"""
    a, b, 나온 = 0, 1, []
    for _ in range(길이):
        나온.append(a % K)
        a, b = b, a + b
    return 나온


def 스케줄(일꾼들, 최대단계=10 ** 6):
    """협력형 스케줄러: 일꾼(제너레이터)마다 한 단계씩, 차례는 피보나치 mod K. 끝난 일꾼은 건너뛴다.
    반환: 끝까지 돌았으면 True (단계 상한에 걸리면 False). 스레드를 쓰지 않으므로 실행 순서가 언제나 같다."""
    남은 = list(range(len(일꾼들)))
    a, b, 단계 = 0, 1, 0
    while 남은 and 단계 < 최대단계:
        i = 남은[a % len(남은)]
        a, b = b, a + b
        단계 += 1
        try:
            next(일꾼들[i])
        except StopIteration:
            남은.remove(i)
    return not 남은
