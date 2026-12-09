"""추상 팩토리
    for 미분연산자      ← 여기: 군이 배율 차수를 정한다
    if 독립시행         ← 여기: 군이 분포 계산법과 확률 형식을 짝 맞춰 정한다
    try: 종속변수       ← 상속
    except: 예외처리    ← 상속
"""
import numpy as np

from 핵심 import 분포_점화식, 분포_푸리에, 판정틀


class 스킴군:
    차수 = 2
    분포전략 = staticmethod(분포_점화식)

    def 판정기(self):
        d = 판정틀(분포전략=self.분포전략)
        d.차수 = self.차수
        return d

    def 확률(self, 횟수, p):
        return p


class 동일확률군(스킴군):
    pass


class 이질확률군(스킴군):
    차수 = 3
    분포전략 = staticmethod(분포_푸리에)

    def 확률(self, 횟수, p):
        return tuple(np.linspace(0.5 * p, 1.5 * p, 횟수))


def 판정(군, 연산자, 횟수, p, 기준):
    return 군.판정기().판정(연산자, 횟수, 군.확률(횟수, p), 기준)


def 시연():
    a = 판정(동일확률군(), 2j, 1000, 0.3, 6)
    b = 판정(이질확률군(), 2j, 1000, 0.3, 6)
    assert abs(a - b) < 0.05
    return {"동일": a, "이질": b}
