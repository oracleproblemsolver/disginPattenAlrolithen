"""플라이웨이트
    if 독립시행         ← 여기 (허용 칸): 홀수 마스크(내재 상태)를 길이마다 하나만 만들어 모든 판정기가 나눠 쓴다
    for / try / except  ← 틀
    외재 상태(기준, 분포)는 인자로만 받는다. 공유는 기억표(쓰기 한 번 · 불변 값 · 크기 상한 · 열거 불가), 마스크는 읽기 전용 배열로 넣는다.
"""
import numpy as np

from 틀 import 기억표, 조합, 패턴


class 홀수(패턴):
    공유 = {"표": lambda: 기억표(256)}

    def 허용(나, N, 기준):
        마스크 = 나.표.꺼내기(len(N))
        if 마스크 is None:
            마스크 = N % 2 == 1
            마스크.flags.writeable = False
            마스크 = 나.표.넣기(len(N), 마스크)
        return 마스크

    def 명세_홀수만(나):
        """홀수 길이만 허용"""
        N = np.arange(200)
        return list(나.허용(N, 7)) == [x % 2 == 1 for x in range(200)]


def 시연():
    a, b = 조합(홀수)(), 조합(홀수)()
    va, vb = a.판정(2j, 2000, 0.3, 7), b.판정(2j, 2000, 0.3, 7)
    assert va == vb and a.패턴(홀수).표 is b.패턴(홀수).표
    마스크 = a.패턴(홀수).표.꺼내기(2001)
    assert not 마스크.flags.writeable and list(마스크[:6]) == [False, True, False, True, False, True]
    _ = np
    return {"값": va}
