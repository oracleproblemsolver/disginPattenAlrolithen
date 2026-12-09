"""액터 (단계 작업 + 예외 타입 메시지)
    for 미분연산자      ← 상속
    if 독립시행         ← 상속
    try: 종속변수       ← 상속
    except: 예외처리    ← 상속 — 판정요청 메시지 하나 = 네 칸 한 바퀴
    메시지 = (행동효과를 상속한 타입, 값). 처리기 없는 메시지 타입은 정의 단계에서 거부된다.
    판정 액터의 한 단계 = 판정틀.판정 한 번 (네 칸 상속).
"""
from collections import deque

from 핵심 import 끝, 대기, 스케줄, 작업, 점화식_차례, 진행, 판정틀, 행동효과


class 판정요청(행동효과):
    @classmethod
    def 처리(cls, 액터, 확률, 답장):
        액터.보내기(답장, 결과보고, 확률, 액터.판정기.판정(2j, 500, 확률, 7))


class 결과보고(행동효과):
    @classmethod
    def 처리(cls, 액터, 확률, 값):
        액터.모음[확률] = 값


class 환경:
    def __init__(self):
        self.미처리, self.기록 = 0, []


class 액터(작업):
    def __init__(self, 이름, 환):
        self.이름, self.환, self.우편함 = 이름, 환, deque()
        self.판정기, self.모음 = 판정틀(), {}

    def 보내기(self, 받는이, 타입, *값):
        받는이.우편함.append((타입, 값))
        self.환.미처리 += 1

    def 한단계(self, 환):
        if not self.우편함:
            return 끝 if 환.미처리 == 0 else 대기
        타입, 값 = self.우편함.popleft()
        환.미처리 -= 1
        환.기록.append(f"{self.이름}:{타입.__name__}")
        타입.처리(self, *값)
        return 진행


def 돌리기():
    환 = 환경()
    a, b, 집계 = 액터("판정1", 환), 액터("판정2", 환), 액터("집계", 환)
    for i, p in enumerate((0.2, 0.4, 0.6, 0.8)):
        집계.보내기(a if i % 2 == 0 else b, 판정요청, p, 집계)
    스케줄([a, b, 집계], 점화식_차례(3, 2), 환)
    return 환, 집계.모음


def 시연():
    환a, 모음a = 돌리기()
    환b, 모음b = 돌리기()
    assert 환a.기록 == 환b.기록 and 모음a == 모음b and len(모음a) == 4
    return {"순서": 환a.기록, "모음": 모음a}
