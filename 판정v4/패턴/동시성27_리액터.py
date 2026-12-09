"""리액터 (단계 작업 + 외부 입력 로그)
    for 미분연산자      ← 상속
    if 독립시행         ← 상속
    try: 종속변수       ← 여기: 기준변경사건이 `허용` 훅을 교체
    except: 예외처리    ← 상속 — 판정사건 하나 = 네 칸 한 바퀴
    외부 사건은 점화식으로 정할 수 없으므로 (도착 단계, 사건 타입, 값)을 로그로 재생한다.
    사건 타입은 행동효과를 상속하고 MRO로 처리기가 골라진다.
    판정사건 = 판정틀.판정 한 번 / 기준변경사건 = `허용` 훅 교체 (네 칸 상속).
"""
from 핵심 import 끝, 스케줄, 작업, 점화식_차례, 진행, 판정틀, 행동효과


class 사건(행동효과):
    추상 = True


class 판정사건(사건):
    @classmethod
    def 처리(cls, 리액터, 확률):
        리액터.결과.append(리액터.판정기.판정(2j, 500, 확률, 7))


class 기준변경사건(사건):
    @classmethod
    def 처리(cls, 리액터, k):
        리액터.판정기.허용 = lambda N, 기준: (N % k) != 0


class 리액터(작업):
    def __init__(self, 로그):
        self.로그, self.커서, self.시계 = 로그, 0, 0
        self.판정기, self.결과, self.처리기록 = 판정틀(), [], []

    def 한단계(self, 환):
        while self.커서 < len(self.로그) and self.로그[self.커서][0] <= self.시계:
            _, 타입, *값 = self.로그[self.커서]
            타입.처리(self, *값)
            self.처리기록.append((self.시계, 타입.__name__))
            self.커서 += 1
        self.시계 += 1
        return 끝 if self.커서 == len(self.로그) else 진행


def 돌리기(로그):
    r = 리액터(로그)
    스케줄([r], 점화식_차례(1), None)
    return r


def 시연():
    로그 = [(0, 판정사건, 0.3), (3, 판정사건, 0.5), (3, 기준변경사건, 4), (7, 판정사건, 0.5)]
    a, b = 돌리기(로그), 돌리기(로그)
    assert a.처리기록 == b.처리기록 and a.결과 == b.결과 and a.결과[1] != a.결과[2]
    return {"처리": a.처리기록, "결과": a.결과}
