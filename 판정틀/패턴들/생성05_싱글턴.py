"""싱글턴
    if 독립시행         ← 여기: 분포는 프로세스에 하나뿐인 저장소에서 꺼낸다
    for / try / except  ← 틀
    `공유 = {"표": lambda: 기억표(512)}` 로 '프로세스에 하나'를 선언한다 (숨은 전역 변수가 아님 — 틀.공유목록()에 드러난다).
    공유는 기억표만 쓸 수 있다: 키마다 한 번만 쓰고, 값은 불변(읽기 전용 배열)이며, 크기 상한이 있고, 열거할 수 없다.
"""
import numpy as np

import 계산
from 틀 import 기억표, 조합, 판정틀, 패턴


class 분포저장소(패턴):
    공유 = {"표": lambda: 기억표(512)}

    def 분포(나, n, p):
        값 = 나.표.꺼내기((n, p))
        if 값 is None:
            값 = 계산.포아송이항(p) if isinstance(p, tuple) else 계산.이항(n, p)
            값.flags.writeable = False
            값 = 나.표.넣기((n, p), 값)
        return 값

    def 명세_같은분포(나):
        """저장소에서 꺼낸 분포 = 직접 계산한 분포, 읽기 전용"""
        a = 나.분포(40, 0.25)
        return np.array_equal(a, 계산.이항(40, 0.25)) and not a.flags.writeable and 나.분포(40, 0.25) is a


def 시연():
    a, b = 조합(분포저장소)(), 조합(분포저장소)()
    va, vb = a.판정(2j, 2000, 0.3, 7), b.판정(2j, 2000, 0.3, 7)
    assert va == vb == 판정틀().판정(2j, 2000, 0.3, 7)
    assert a.패턴(분포저장소).표 is b.패턴(분포저장소).표          # 프로세스에 하나
    assert not a.패턴(분포저장소).표.꺼내기((2000, 0.3)).flags.writeable
    return {"값": va, "표 크기": a.패턴(분포저장소).표.크기()}
