"""어댑터 (예외 상속으로 인터페이스 맞추기)
    for 미분연산자      ← 여기: 외부 상태전이 행렬을 `점화식요청`을 상속한 타입으로 변환
    if / try / except   ← 상속
"""
import numpy as np

from 핵심 import 점화식요청, 판정틀


def 외부_솔버(ω, h):                                    # 크랭크-니콜슨 상태전이 행렬
    A = np.array([[0.0, 1.0], [-ω * ω, 0.0]])
    I = np.eye(2)
    return np.linalg.solve(I - h / 2 * A, I + h / 2 * A)


class 행렬점화식요청(점화식요청):
    @classmethod
    def 처리(cls, 판정기, 쌍):
        w, 극점 = 쌍
        λ = np.linalg.eigvals(외부_솔버(극점.imag, 판정기.h))
        z = λ[np.argmax(λ.imag)]
        return w, abs(z), float(np.angle(z))


class 어댑터판정기(판정틀):
    점화식효과 = 행렬점화식요청


def 시연():
    기본 = 판정틀()
    기본.차수 = 1                                        # 파데(1,1) = 크랭크-니콜슨
    a = 기본.판정(2j, 2000, 0.3, 6)
    b = 어댑터판정기().판정(2j, 2000, 0.3, 6)
    assert abs(a - b) < 1e-10
    return {"파데(1,1)": a, "외부행렬": b}
