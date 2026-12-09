"""검문 — 판정 입구의 보안 조각

    function 판정(…):
        ▶ 검문: 입력·설정을 검사하고 정규화한다. 문제가 있으면 '입력거부'를 값으로 반환(raise 없음)
        for 미분연산자:      # 점화식을 넣는다
        if 독립시행:         # 매개변수(적분구간)를 낳는다
        try: return 종속변수
        except 판정예외: …

거부 사유는 예외 타입 상속으로 분류된다:  판정예외.기각.입력거부.{연산자거부, 횟수거부, 확률거부, 기준거부, 설정거부}
정규화(값은 같고 형식만 다른 입력):
    횟수·기준의 정수형 실수(2000.0) → int,  기준 음수 → 절댓값,  연산자 numpy 배열 → tuple,
    연산자는 패턴의 연산자열 칸에 넘기기 전에 모양(수 하나 또는 수 1~64개 목록)부터 검사한다 — 칸은 검사된 입력만 받는다
    (연산자모양 = "자유"로 선언한 판정기는 연산자열 칸이 모양을 스스로 해석하고, 펼친 결과만 검사한다)
    확률 list/배열 → tuple,  모두 같은 확률 tuple + 점화식 전략 → 수 하나로
"""
import math
from functools import lru_cache

import numpy as np

import 골격 as H


# ═══ 정적 층: 거부 타입 ═══
class 입력거부(H.기각):
    def __init__(self, 항목, 사유):
        Exception.__init__(self, 항목, 사유)
        self.항목, self.사유 = 항목, 사유
        self.기준 = self.길이 = None

    @classmethod
    def 처리(cls, 판정기, 항목, 사유):
        return cls(항목, 사유)

    def __repr__(self):
        return f"{type(self).__name__}({self.항목}: {self.사유})"

    def __eq__(self, 다른):
        return type(self) is type(다른) and (self.항목, self.사유) == (다른.항목, 다른.사유)

    def __hash__(self):
        return hash((type(self), self.항목, self.사유))


class 연산자거부(입력거부):
    pass


class 횟수거부(입력거부):
    pass


class 확률거부(입력거부):
    pass


class 기준거부(입력거부):
    pass


class 설정거부(입력거부):
    pass


# ═══ 검사 보조 ═══
def _수(v):
    return isinstance(v, (int, float, complex, np.number)) and not isinstance(v, bool)


def _실수(v):
    return _수(v) and not isinstance(v, (complex, np.complexfloating))


def _파데분모(x, m):
    c = [math.factorial(2 * m - j) * math.factorial(m)
         / (math.factorial(2 * m) * math.factorial(j) * math.factorial(m - j)) for j in range(m + 1)]
    return abs(sum(c[j] * (-x) ** j for j in range(m + 1)))


@lru_cache(maxsize=4096)
def _연산자검사(x, m):
    """(사유 또는 None, ln|z|) — 같은 연산자·h·차수는 한 번만 검사"""
    if not math.isfinite(abs(x)) or (abs(x) > 1 and m * math.log10(abs(x)) > 300):
        return f"연산자·h = {x} 가 너무 커서 파데({m},{m}) 다항식이 float 범위를 넘음", 0.0
    if _파데분모(x, m) < 1e-9:
        return f"연산자·h = {x} 가 파데({m},{m}) 분모의 근에 너무 가까움", 0.0
    r, _ = H.파데(x, m)
    return None, (math.log(r) if r > 0 else -math.inf)


def _정수로(v):
    if isinstance(v, bool):
        return None
    if isinstance(v, (int, np.integer)):
        return int(v)
    if isinstance(v, (float, np.floating)) and math.isfinite(v) and float(v).is_integer():
        return int(v)
    return None


# ═══ 동적 층: 검문 칸 ═══
class 검문M(H.골격틀):
    최대횟수 = 1_000_000
    최대차수 = 200
    최대지수 = 700.0                                  # |z|ᴺ 의 자연로그 상한 (float overflow 방지)
    최대기준 = 2 ** 62                                 # 서로소 마스크(np.gcd, int64)가 다룰 수 있는 범위
    최대연산자 = 64
    연산자모양 = "표준"     # 표준: 수 하나 또는 수 1~64개 목록만 연산자열 칸에 넘긴다
                            # 자유: 연산자열 칸이 다른 모양(트리·None·팩토리…)을 스스로 해석한다 — 그 칸이 모든 입력에 값을 돌려줄 책임

    def 판정(self, 연산자들, 횟수, 확률, 기준):
        결과 = self.검문(연산자들, 횟수, 확률, 기준)
        if isinstance(결과, 입력거부):
            return 결과
        return super().판정(*결과)

    def 검문(self, 연산자들, 횟수, 확률, 기준):
        # 설정
        if not (isinstance(self.차수, int) and 1 <= self.차수 <= self.최대차수):
            return self.요청(설정거부, "차수", f"1 이상 {self.최대차수} 이하의 정수여야 함 (받은 값 {self.차수!r})")
        if not (isinstance(self.h, (int, float)) and math.isfinite(self.h)):
            return self.요청(설정거부, "h", "유한한 실수여야 함")
        if not callable(self.분포전략):
            return self.요청(설정거부, "분포전략", "호출 가능해야 함")
        # 횟수
        n = _정수로(횟수)
        if n is None or not 0 <= n <= self.최대횟수:
            return self.요청(횟수거부, "횟수", f"0 이상 {self.최대횟수} 이하의 정수여야 함 (받은 값 {횟수!r})")
        # 기준
        k = _정수로(기준)
        if k is None or k == 0 or abs(k) > self.최대기준:
            return self.요청(기준거부, "기준", f"절댓값 {self.최대기준} 이하, 0이 아닌 정수여야 함 (받은 값 {기준!r})")
        k = abs(k)
        # 연산자: 패턴의 연산자열 칸에 넘기기 전에 모양부터 본다 (수 하나 또는 수의 비어 있지 않은 목록)
        if isinstance(연산자들, np.ndarray):
            if 연산자들.dtype.kind not in "iufc":
                return self.요청(연산자거부, "연산자", "수 배열이어야 함")
            연산자들 = tuple(complex(z) for z in 연산자들.ravel())
        if self.연산자모양 != "자유":
            if isinstance(연산자들, (list, tuple)):
                if not 0 < len(연산자들) <= self.최대연산자 or not all(_수(z) for z in 연산자들):
                    return self.요청(연산자거부, "연산자", f"수 1~{self.최대연산자}개의 목록이어야 함")
            elif not _수(연산자들):
                return self.요청(연산자거부, "연산자", f"수 또는 수의 목록이어야 함 (받은 값 {type(연산자들).__name__})")
        쌍들 = list(self.연산자열(연산자들))
        if not 0 < len(쌍들) <= 4 * self.최대연산자:
            return self.요청(연산자거부, "연산자", "펼친 연산자가 없거나 너무 많음")
        for w, z in 쌍들:
            if not (_수(w) and _수(z)) or not all(map(math.isfinite, (complex(w).real, complex(w).imag,
                                                                      complex(z).real, complex(z).imag))):
                return self.요청(연산자거부, "연산자", f"유한한 수여야 함 (받은 값 {z!r})")
            사유, 로그r = _연산자검사(complex(z) * self.h, self.차수)
            if 사유 is not None:
                return self.요청(연산자거부, "연산자", 사유)
            if 로그r > 0 and n * 로그r > self.최대지수:
                return self.요청(연산자거부, "연산자", f"|z|ᴺ 이 float 범위를 넘음 (ln = {n * 로그r:.0f})")
        # 확률
        if isinstance(확률, np.ndarray):
            확률 = tuple(np.ravel(확률)) if 확률.dtype.kind in "iuf" else ("배열",)
        elif isinstance(확률, list):
            확률 = tuple(확률)
        if isinstance(확률, tuple):
            if len(확률) != n:
                return self.요청(확률거부, "확률", f"시행별 확률 개수 {len(확률)} ≠ 횟수 {n}")
            if not all(_실수(p) and math.isfinite(p) and 0.0 <= p <= 1.0 for p in 확률):
                return self.요청(확률거부, "확률", "모든 확률이 0~1 사이의 유한한 수여야 함")
            if self.분포전략 is H.분포_점화식:
                if len(set(확률)) <= 1:
                    확률 = float(확률[0]) if 확률 else 1.0
                else:
                    return self.요청(확률거부, "확률", "시행마다 다른 확률은 분포_푸리에 전략이 필요함")
        else:
            if not (_실수(확률) and math.isfinite(확률) and 0.0 <= 확률 <= 1.0):
                return self.요청(확률거부, "확률", f"0~1 사이의 유한한 수여야 함 (받은 값 {확률!r})")
            확률 = float(확률)
        return 연산자들, n, 확률, k
