"""병렬 연산의 표준편차를 재귀 행렬로 0에 수렴시키기

병렬 작업자 P개가 각자 낸 값 x ∈ ℝᴾ 에 행렬을 거듭 곱한다:  x ← W x
  · W는 행 합 = 열 합 = 1 (이중 확률 행렬) → 평균은 보존되고 퍼짐만 줄어든다.

1) 나비 행렬 (재귀, 유한 단계에 정확히 0)
     평균 행렬 J_P = (1/P)·11ᵀ 는 크로네커 재귀로 분해된다.
         J_{2^m} = J_2 ⊗ J_{2^{m-1}}  =  B_{m-1} ··· B_1 B_0
     B_s = ½(I + 교환_s),  교환_s 는 i ↔ i XOR 2^s.
     각 단계는 짝끼리 한 번만 주고받는다(병렬 친화). log₂P 단계 후 모든 작업자가 같은 값 → 표준편차 0.
2) 고리 행렬 (이웃 평균, 기하급수적으로 0에 수렴)
     W = (I + 왼쪽 + 오른쪽)/3.  표준편차 ∝ λ₂ᵏ,  λ₂ = (1 + 2cos(2π/P))/3.

정적 층: 합의요청(행동효과) — 판정틀.요청 으로 부를 수 있다.
"""
import numpy as np

import 핵심 as H


def 나비행렬열(P):
    """B_0, B_1, …, B_{m-1}. P는 2의 거듭제곱."""
    m = P.bit_length() - 1
    if P != 1 << m:
        return None
    행렬들 = []
    for s in range(m):
        B = np.zeros((P, P))
        for i in range(P):
            B[i, i] = 0.5
            B[i, i ^ (1 << s)] = 0.5
        행렬들.append(B)
    return 행렬들


def 재귀평균행렬(P):
    """J_{2^m} = J_2 ⊗ J_{2^{m-1}} — 나비 행렬 곱과 같은지 검증용."""
    if P == 1:
        return np.ones((1, 1))
    return np.kron(np.full((2, 2), 0.5), 재귀평균행렬(P // 2))


def 고리행렬(P):
    W = np.zeros((P, P))
    for i in range(P):
        W[i, i] = W[i, (i - 1) % P] = W[i, (i + 1) % P] = 1 / 3
    return W


def 합의(x, 방식="나비", 허용=0.0, 최대=10_000):
    """반환: (합의된 값들, 단계별 작업자 간 표준편차)"""
    x = np.asarray(x, dtype=float).copy()
    기록 = [float(np.std(x))]
    if 방식 == "나비":
        for B in 나비행렬열(len(x)):
            x = B @ x
            기록.append(float(np.std(x)))
        x[:] = x[0]                    # 강제: 모든 작업자를 같은 비트 값으로 (반올림 잔여 제거)
        기록.append(float(np.std(x)))
        return x, 기록
    W = 고리행렬(len(x))
    while 기록[-1] > 허용 and len(기록) < 최대:
        x = W @ x
        기록.append(float(np.std(x)))
    return x, 기록


class 합의요청(H.행동효과):
    @classmethod
    def 처리(cls, 판정기, 값들, 방식="나비"):
        return 합의(값들, 방식)[0]
