"""어댑터
    입력 칸 (사슬)      ← 여기: 바깥 형식(선형계 u′ = A·u 의 행렬 A)을 틀의 연산자 목록(A의 고윳값)으로 바꾼다
    for / if / try / except ← 틀
    값 = tr R(A/n)^N 의 기댓값 (고윳값마다 가중 1). 어댑터가 낸 입력도 검문을 통과해야 칸으로 간다.
"""
import numpy as np

from 틀 import 조합, 판정틀, 패턴


class 행렬어댑터(패턴):
    순서 = 10

    def 입력(나, 입력):
        A, 횟수, 확률, 기준 = 입력
        if isinstance(A, np.ndarray) and A.ndim == 2 and A.shape[0] == A.shape[1] and 0 < len(A) <= 8 \
                and A.dtype.kind in "iuf" and np.all(np.isfinite(A)):
            return (list(np.linalg.eigvals(A)), 횟수, 확률, 기준)
        return 입력

    def 명세_고윳값(나):
        """대각 행렬의 고윳값이 연산자가 되고, 행렬이 아닌 입력은 그대로"""
        z = 나.입력((np.diag([-1.0, -2.0]), 10, 0.5, 7))[0]
        return sorted(complex(x).real for x in z) == [-2.0, -1.0] and 나.입력((2j, 1, 1, 1)) == (2j, 1, 1, 1)


def 시연():
    A = np.array([[0.0, 2.0], [-2.0, 0.0]])                 # 고윳값 ±2i
    v = 조합(행렬어댑터)().판정(A, 2000, 0.3, 7)
    assert abs(v - 판정틀().판정([2j, -2j], 2000, 0.3, 7)) < 1e-12
    나쁜 = 조합(행렬어댑터)().판정(np.array([[np.nan]]), 10, 0.5, 7)
    assert type(나쁜).__name__ == "연산자거부"               # 바꾸지 못한 입력은 검문이 거부
    return {"값": v}
