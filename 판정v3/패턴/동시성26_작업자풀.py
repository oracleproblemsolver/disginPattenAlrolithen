"""작업자 풀 (단계 작업 + 점화식 스케줄)
    for 미분연산자      ← 상속
    if 독립시행         ← 상속
    try: 종속변수       ← 상속
    except: 예외처리    ← 상속 — 작업자 한 단계 = 네 칸 한 바퀴
    작업자 K개가 공유 대기열에서 판정 하나씩 처리한다. 한 단계 = 판정틀.판정 한 번 (네 칸 상속).
    배분은 점화식 차례가 정하므로 결과도 배분도 재현된다.
"""
from collections import deque

from 핵심 import 끝, 스케줄, 작업, 점화식_차례, 진행, 판정틀


class 환경:
    def __init__(self, 일들):
        self.대기열, self.결과, self.담당 = deque(enumerate(일들)), {}, {}


class 작업자(작업):
    def __init__(self, 이름):
        self.이름, self.판정기 = 이름, 판정틀()

    def 한단계(self, 환):
        if not 환.대기열:
            return 끝
        번호, 일 = 환.대기열.popleft()
        환.결과[번호], 환.담당[번호] = self.판정기.판정(*일), self.이름
        return 진행


def 돌리기(K):
    일들 = [(2j, 400, 0.05 * i, 7) for i in range(1, 13)]
    환 = 환경(일들)
    스케줄([작업자(f"W{i}") for i in range(K)], 점화식_차례(K), 환)
    return 환, 일들


def 시연():
    환, 일들 = 돌리기(3)
    순차 = {i: 판정틀().판정(*일) for i, 일 in enumerate(일들)}
    assert 환.결과 == 순차 and 돌리기(3)[0].담당 == 환.담당
    return {"담당": 환.담당}
