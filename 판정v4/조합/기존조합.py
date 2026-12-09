"""기존 방식 쪽: 기능 = 독립된 래퍼 함수. 계산은 v4와 같은 닫힌 꼴(공정 비교).

  A (독립 세션): 각 호출이 파데·분포·마스크를 새로 계산
  B (전역 캐시): 세 계산에 functools.lru_cache — v4와 같은 캐시를 기존 방식에도 준 경우
기각은 raise, 받는 쪽은 try/except, 동시성은 스레드.
"""
import math
import queue
import threading
from collections import deque
from functools import lru_cache

import numpy as np


class 입력오류(ValueError):
    """기존 방식 시큐어 코딩: 잘못된 입력은 raise, 호출부가 try/except 로 받는다."""

    def __init__(self, 항목, 사유):
        super().__init__(항목, 사유)
        self.항목, self.사유 = 항목, 사유


class 서로소아님(Exception):
    def __init__(self, 기준, 길이):
        super().__init__(기준, 길이)
        self.기준, self.길이 = 기준, 길이


def _파데(x, m):
    c = [math.factorial(2 * m - j) * math.factorial(m)
         / (math.factorial(2 * m) * math.factorial(j) * math.factorial(m - j)) for j in range(m + 1)]
    z = sum(c[j] * x ** j for j in range(m + 1)) / sum(c[j] * (-x) ** j for j in range(m + 1))
    return abs(z), math.atan2(z.imag, z.real)


def _분포(n, p):
    if p >= 1.0:
        d = np.zeros(n + 1)
        d[n] = 1.0
        return d
    if p <= 0.0:
        d = np.zeros(n + 1)
        d[0] = 1.0
        return d
    k = np.arange(n)
    시작 = n * math.log1p(-p)
    return np.exp(np.concatenate(([시작], 시작 + np.cumsum(np.log(n - k) - np.log(k + 1) + math.log(p / (1 - p))))))


def _마스크(n, k):
    return np.gcd(np.arange(n + 1), k) == 1


def _소수(N):
    s = np.ones(len(N), dtype=bool)
    s[:2] = False
    for k in range(2, int(len(N) ** 0.5) + 1):
        if s[k]:
            s[k * k::k] = False
    return s


def 만들기(기능들, 전역캐시=False, 보안=False):
    """보안=True: v4 검문·경계와 같은 규칙을 기존 방식(raise + try/except)으로 넣는다.
    검사 판정 로직은 v4 와 같은 보조 함수(보안.검문의 _정수로·_수·_연산자검사)를 써서 공정하게 맞춘다."""
    파데, 분포, 마스크 = (lru_cache(None)(_파데), lru_cache(256)(_분포), lru_cache(256)(_마스크)) \
        if 전역캐시 else (_파데, _분포, _마스크)
    상태 = {"모드": "탐색" if "상태" in 기능들 else None, "직전": None}
    기록, 녹화, 관찰값, 격리기록 = [], deque(maxlen=256), [], []

    def 차수():
        if 상태["모드"] is None:
            return 2
        return 1 if 상태["모드"] == "탐색" else 3

    허용 = (lambda N, k: (np.gcd(N, k) == 1) & (N % 2 == 1)) if "해석" in 기능들 else \
        (lambda N, k: _소수(N)) if "소수" in 기능들 else (lambda N, k: 마스크(len(N) - 1, k))
    집계 = (lambda w, h: float(h[np.argmax(w)])) if "최빈" in 기능들 else None
    극점열 = (lambda z: [(0.5, z), (0.5, z.conjugate()), (1.0, -0.5 + 0j)]) if "합성" in 기능들 else (lambda z: [(1.0, z)])

    def 검사(z, n, p, k):
        from 보안.검문 import _수, _연산자검사, _정수로
        m = 차수()
        if not (isinstance(m, int) and 1 <= m <= 200):
            raise 입력오류("차수", "범위")
        nn = _정수로(n)
        if nn is None or not 0 <= nn <= 1_000_000:
            raise 입력오류("횟수", "0 이상 10⁶ 이하 정수")
        kk = _정수로(k)
        if kk is None or kk == 0:
            raise 입력오류("기준", "0이 아닌 정수")
        if isinstance(z, np.ndarray):
            z = tuple(complex(x) for x in z.ravel())
        for w, zz in (극점열(z) if not isinstance(z, (list, tuple)) else [(1.0, x) for x in z]):
            if not (_수(w) and _수(zz)) or not all(map(math.isfinite, (complex(zz).real, complex(zz).imag))):
                raise 입력오류("연산자", "유한한 수")
            사유, 로그r = _연산자검사(complex(zz) * 1e-3, m)
            if 사유 is not None:
                raise 입력오류("연산자", 사유)
            if 로그r > 0 and nn * 로그r > 700.0:
                raise 입력오류("연산자", "overflow")
        if isinstance(p, (list, np.ndarray)):
            p = tuple(float(x) for x in np.ravel(p))
        if isinstance(p, tuple):
            if len(p) != nn or not all(_수(x) and math.isfinite(x) and 0.0 <= x <= 1.0 for x in p):
                raise 입력오류("확률", "시행별 확률")
            if len(set(p)) > 1:
                raise 입력오류("확률", "시행마다 다른 확률은 미지원")
            p = float(p[0]) if p else 1.0
        elif not (_수(p) and math.isfinite(p) and 0.0 <= p <= 1.0):
            raise 입력오류("확률", "0~1")
        return z, nn, float(p), abs(kk)

    def 핵심(z, n, p, k):
        if "기록" in 기능들:
            기록.append("점화식")
        if "녹화" in 기능들:
            녹화.append(("점화식", z))
        m = 차수()
        항들 = [(w,) + 파데(zz * 1e-3, m) for w, zz in 극점열(z)]
        if "기록" in 기능들:
            기록.append("시행")
        d = 분포(n, p)
        N = np.arange(len(d))
        가중 = d * 허용(N, k)
        합 = float(가중.sum())
        if 합 < 1e-12:
            raise 서로소아님(k, n)
        해 = None
        for w, r, φ in 항들:
            항 = np.cos(N * φ)
            if r != 1.0:
                항 *= r ** N
            if w != 1.0:
                항 *= w
            해 = 항 if 해 is None else 해 + 항
        return float(가중 @ 해) / 합 if 집계 is None else 집계(가중 / 합, 해)

    f = 핵심
    if "완화" in 기능들:
        def f(z, n, p, k, _f=핵심):
            for 시도 in range(4):
                try:
                    return _f(z, n, p, k)
                except 서로소아님:
                    if k <= 1 or 시도 == 3:
                        raise
                    k //= 2
    if "관찰" in 기능들 or "상태" in 기능들:
        def f(z, n, p, k, _f=f):
            v = _f(z, n, p, k)
            if "관찰" in 기능들:
                if 보안:
                    try:                                       # 구독자 격리
                        관찰값.append(v)
                    except Exception as e:  # noqa: BLE001
                        격리기록.append(type(e).__name__)
                else:
                    관찰값.append(v)
            if 상태["모드"] is not None:
                변화 = 0.0 if 상태["직전"] is None else abs(v - 상태["직전"])
                if 상태["모드"] == "탐색" and 변화 > 0.05:
                    상태["모드"] = "정밀"
                elif 상태["모드"] == "정밀" and 변화 < 0.01:
                    상태["모드"] = "탐색"
                상태["직전"] = v
            return v

    if 보안:
        def f(z, n, p, k, _f=f):                           # 입구 검사 (raise)
            return _f(*검사(z, n, p, k))

    def 안전(z, n, p, k, _f=f):                          # 호출부 try/except
        try:
            return _f(z, n, p, k)
        except (서로소아님, 입력오류) as e:
            return e

    호출 = 안전
    if "프록시" in 기능들:
        표 = {}

        def 호출(z, n, p, k, _f=안전):
            키 = (z, n, p, k, 차수())
            v = 표.get(키)
            if v is None:
                v = 표[키] = _f(z, n, p, k)
            return v
    return 호출


def 실행(기능들, 작업목록, 전역캐시=False, 보안=False):
    호출 = 만들기(기능들, 전역캐시, 보안)
    if "작업자풀" in 기능들:
        결과, q = [None] * len(작업목록), queue.Queue()
        for i, 일 in enumerate(작업목록):
            q.put((i, 일))

        def 작업자():
            while True:
                try:
                    i, 일 = q.get_nowait()
                except queue.Empty:
                    return
                결과[i] = 호출(*일)

        ts = [threading.Thread(target=작업자) for _ in range(3)]
        for t in ts:
            t.start()
        for t in ts:
            t.join()
        return 결과
    return [호출(*일) for 일 in 작업목록]
