"""비교 대상: 기존 방식 (교과서적인 파이썬 구현)

v3와 같은 일을 하되, 흔히 쓰는 방식으로 짠다.
  · 수치      : 시간 스텝 루프 + 몬테카를로 표본 (닫힌 꼴·분포 계산 없음)
  · 기각      : raise 서로소아님 → 호출한 쪽이 try/except 로 받는다
  · 효과·메시지: 예외/메시지 객체를 매번 인스턴스로 만든다
  · 이터레이터: 제너레이터 (끝날 때 StopIteration)
  · 동시성    : threading + queue.Queue (OS가 순서를 정함)
"""
import math
import queue
import threading

import numpy as np


class 서로소아님(Exception):
    def __init__(self, 기준, 길이):
        super().__init__(기준, 길이)
        self.기준, self.길이 = 기준, 길이


# ── 수치: 스텝 루프 + 몬테카를로 ──
def 판정_표본(연산자, 횟수, 확률, 기준, 표본=300, h=1e-3, seed=0):
    x = 연산자 * h
    배율 = (1 + x / 2 + x * x / 12) / (1 - x / 2 + x * x / 12)     # 같은 파데(2,2) 배율
    rng = np.random.default_rng(seed)
    값들 = []
    for _ in range(표본):
        n = int(rng.binomial(횟수, 확률))
        if math.gcd(n, 기준) != 1:
            continue
        y = 1 + 0j
        for _ in range(n):                                       # 시간 스텝 루프
            y *= 배율
        값들.append(y.real)
    if not 값들:
        raise 서로소아님(기준, 횟수)
    return sum(값들) / len(값들)


# ── 구조: 같은 닫힌 꼴 수치 + 기존 방식 제어 흐름(raise) ──
def 판정_닫힌꼴_raise(연산자, 횟수, 확률, 기준, h=1e-3):
    import 핵심 as H
    r, φ = H.파데(연산자 * h, 2)
    분포 = H.분포_점화식(횟수, 확률) if 확률 != 1.0 else H.고정구간(횟수)
    N = H.격자(len(분포) - 1)
    가중 = 분포 * H.서로소_마스크(len(분포) - 1, 기준)
    합 = float(가중.sum())
    if 합 < 1e-12:
        raise 서로소아님(기준, 횟수)                             # 기존 방식: 던진다
    해 = np.cos(N * φ)
    if r != 1.0:
        해 *= r ** N
    return float(가중 @ 해) / 합


def 판정_안전(연산자, 횟수, 확률, 기준):                       # 호출부마다 try/except
    try:
        return 판정_닫힌꼴_raise(연산자, 횟수, 확률, 기준)
    except 서로소아님 as e:
        return e


# ── 이터레이터: 제너레이터 ──
def 확률훑기(확률들, 연산자=2j, 횟수=1000, 기준=7):
    for p in 확률들:
        yield p, 판정_안전(연산자, 횟수, p, 기준)


# ── 동시성: 스레드 + 큐 ──
def 생산자소비자_스레드(확률들, 용량=2):
    q, 기록, 결과 = queue.Queue(maxsize=용량), [], []
    잠금 = threading.Lock()

    def 생산자():
        for i, p in enumerate(확률들):
            q.put(p)
            with 잠금:
                기록.append(f"P{i}")
        q.put(None)

    def 소비자():
        while True:
            p = q.get()
            if p is None:
                return
            결과.append(판정_안전(2j, 500, p, 7))
            with 잠금:
                기록.append(f"C{len(결과) - 1}")

    스레드들 = [threading.Thread(target=생산자), threading.Thread(target=소비자)]
    for t in 스레드들:
        t.start()
    for t in 스레드들:
        t.join()
    return 기록, 결과
