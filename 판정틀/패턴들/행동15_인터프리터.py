"""인터프리터
    if 독립시행         ← 여기 (허용 칸): '쓸 길이'의 규칙을 작은 언어로 쓴다
                          예) 서로소(6) & ~짝수 & 이상(2)
    for / try / except  ← 틀
    문법:  식 := 항 ('|' 항)*     항 := 인자 ('&' 인자)*     인자 := '~' 인자 | '(' 식 ')' | 원자
           원자 := 짝수 | 홀수 | 소수 | 서로소(정수) | 이상(정수) | 이하(정수) | 배수(정수)
    eval 을 쓰지 않는다. 해석은 정의할 때 한 번 하고, 실패하면 그 패턴의 정의 문제가 된다 (조합 거부).
"""
import re

import numpy as np

from 틀 import 조합, 패턴

_토큰 = re.compile(r"\s*(?:(\d{1,9})|(짝수|홀수|소수|서로소|이상|이하|배수)|([&|~()]))")


def 해석(식):
    """식 → 트리 (튜플). 실패하면 사유 문자열."""
    토큰들, i = [], 0
    while i < len(식):
        m = _토큰.match(식, i)
        if not m or m.end() == i:
            if 식[i:].strip() == "":
                break
            return f"{i}번째 글자에서 알 수 없는 기호"
        토큰들.append(m.group(1) or m.group(2) or m.group(3))
        i = m.end()
    위치 = [0]

    def 봄():
        return 토큰들[위치[0]] if 위치[0] < len(토큰들) else None

    def 먹음(t=None):
        x = 봄()
        if x is None or (t is not None and x != t):
            raise ValueError(f"'{t or '무엇이든'}' 이 필요함")
        위치[0] += 1
        return x

    def 식_():
        왼 = 항_()
        while 봄() == "|":
            먹음("|")
            왼 = ("또는", 왼, 항_())
        return 왼

    def 항_():
        왼 = 인자_()
        while 봄() == "&":
            먹음("&")
            왼 = ("그리고", 왼, 인자_())
        return 왼

    def 인자_():
        x = 봄()
        if x == "~":
            먹음("~")
            return ("아님", 인자_())
        if x == "(":
            먹음("(")
            안 = 식_()
            먹음(")")
            return 안
        이름 = 먹음()
        if 이름 in ("짝수", "홀수", "소수"):
            return (이름,)
        if 이름 in ("서로소", "이상", "이하", "배수"):
            먹음("(")
            k = 먹음()
            if not k.isdigit() or (이름 in ("서로소", "배수") and int(k) == 0):
                raise ValueError(f"{이름}의 인자는 양의 정수")
            먹음(")")
            return (이름, int(k))
        raise ValueError(f"알 수 없는 원자 '{이름}'")
    try:
        트리 = 식_()
        if 봄() is not None:
            return f"남은 기호 '{봄()}'"
        return 트리
    except ValueError as e:
        return str(e)


def 평가(트리, N):
    종류 = 트리[0]
    if 종류 == "또는":
        return 평가(트리[1], N) | 평가(트리[2], N)
    if 종류 == "그리고":
        return 평가(트리[1], N) & 평가(트리[2], N)
    if 종류 == "아님":
        return ~평가(트리[1], N)
    if 종류 == "짝수":
        return N % 2 == 0
    if 종류 == "홀수":
        return N % 2 == 1
    if 종류 == "소수":
        체 = np.ones(len(N), dtype=bool)
        체[:2] = False
        for q in range(2, int(len(N) ** 0.5) + 1):
            if 체[q]:
                체[q * q::q] = False
        return 체
    k = 트리[1]
    return {"서로소": lambda: np.gcd(N, k) == 1, "이상": lambda: N >= k, "이하": lambda: N <= k,
            "배수": lambda: N % k == 0}[종류]()


class 규칙패턴(패턴):
    식 = "홀수"
    _트리 = ("홀수",)

    def 허용(나, N, 기준):
        return 평가(나._트리, N)

    def 명세_해석과같음(나):
        """허용 = 해석한 규칙을 그대로 평가한 것 (길이마다 참/거짓)"""
        N = np.arange(64)
        return 나.허용(N, 7).dtype == bool and np.array_equal(나.허용(N, 7), 평가(나._트리, N))


def 규칙(식, 이름=None):
    """식으로 허용 패턴을 만든다. 해석에 실패하면 그 패턴은 정의 문제를 가진다 (조합하면 거부)."""
    트리 = 해석(식)
    cls = type(이름 or f"규칙({식})", (규칙패턴,), {"식": 식, "_트리": 트리 if isinstance(트리, tuple) else ("홀수",)})
    if not isinstance(트리, tuple):
        cls.정의문제 = cls.정의문제 + (f"규칙 '{식}' 해석 실패: {트리}",)
    return cls


def 시연():
    R = 규칙("서로소(6) & ~짝수 & 이상(2)")
    N = np.arange(30)
    assert list(np.flatnonzero(평가(R._트리, N))) == [5, 7, 11, 13, 17, 19, 23, 25, 29]
    v = 조합(R)().판정(2j, 2000, 0.3, 7)
    assert isinstance(v, float)
    for 나쁜식 in ("서로소(0)", "홀수 &", "__import__('os')", "이상(2) | 무엇"):
        assert type(조합(규칙(나쁜식))().판정(2j, 20, 0.5, 7)).__name__ == "조합거부"
    return {"값": v, "트리": repr(R._트리)}
