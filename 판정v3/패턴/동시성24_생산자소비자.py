"""생산자-소비자 (단계 작업 + 점화식 스케줄)
    for 미분연산자      ← 상속
    if 독립시행         ← 상속
    try: 종속변수       ← 상속
    except: 예외처리    ← 상속 — 소비자 한 단계 = 네 칸 한 바퀴
    소비자의 한 단계 = 판정틀.판정 한 번 (네 칸 상속).
    차례는 피보나치 mod 2, 간격은 단계 수. 버퍼가 차거나 비면 `대기`를 반환해 간격을 즉시 양보한다.
"""
from collections import deque

from 핵심 import 끝, 대기, 스케줄, 작업, 점화식_차례, 진행, 판정틀


class 환경:
    def __init__(self, 용량):
        self.버퍼, self.용량, self.생산끝 = deque(), 용량, False
        self.기록, self.결과, self.판정기 = [], [], 판정틀()


class 생산자(작업):
    def __init__(self, 확률들):
        self.확률들, self.커서 = 확률들, 0

    def 한단계(self, 환):
        if self.커서 == len(self.확률들):
            환.생산끝 = True
            return 끝
        if len(환.버퍼) >= 환.용량:
            return 대기
        환.버퍼.append(self.확률들[self.커서])
        환.기록.append(f"P{self.커서}")
        self.커서 += 1
        return 진행


class 소비자(작업):
    def 한단계(self, 환):
        if not 환.버퍼:
            return 끝 if 환.생산끝 else 대기
        환.결과.append(환.판정기.판정(2j, 500, 환.버퍼.popleft(), 7))
        환.기록.append(f"C{len(환.결과) - 1}")
        return 진행


def 돌리기(간격):
    환 = 환경(용량=2)
    단계, 대기수 = 스케줄([소비자(), 생산자([0.1 * k for k in range(1, 9)])], 점화식_차례(2, 간격), 환)
    return 환, 단계, 대기수


def 시연():
    a, 단계, 대기수 = 돌리기(4)
    b, *_ = 돌리기(4)
    assert a.기록 == b.기록 and a.결과 == b.결과 and len(a.결과) == 8
    return {"순서": a.기록, "단계": 단계, "대기": 대기수}
