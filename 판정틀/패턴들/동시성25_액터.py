"""액터
    실행 칸 (하나)      ← 여기: 메시지를 우편함에 넣고 액터가 하나씩 처리한다 — 메시지 하나 = 판정 한 번
    for / if / try / except ← 틀
    메시지의 타입으로 처리를 고른다 (판정 입력 → 판정, 사건 → 사건 종류별 처리기, 모르는 사건 → 사건거부 값).
"""
from collections import deque

import 계산
from 틀 import 사건거부, 사건, 조합, 패턴


class 판정액터(패턴):
    상태 = {"처리한사건": list}

    def 실행(나, 항목들, 판정):
        결과, 우편함 = [None] * len(항목들), deque(enumerate(항목들))

        def 액터():
            while 우편함:
                i, 메시지 = 우편함.popleft()
                결과[i] = 나._받기(i, 메시지, 판정)
                yield
        계산.스케줄([액터()])
        return 결과

    def _받기(나, i, 메시지, 판정):
        if not isinstance(메시지, 사건):
            return 판정(i)
        if 메시지.종류 == "표시":                        # 메시지 종류 → 처리기 (이름으로 메서드를 찾지 않는다)
            나.처리한사건.append(메시지.값)
            return None
        return 사건거부("사건", f"액터가 모르는 메시지 '{메시지.종류}'")

    def 명세_순차와같음(나):
        """결과는 입력 순서로, 하나씩 판정한 것과 같다"""
        항목들 = [(2j, 200, (i % 9 + 1) / 10, 6 + i % 2) for i in range(12)]
        return 조합(type(나))().일괄판정(항목들) == [조합()().판정(*x) for x in 항목들]


def 시연():
    d = 조합(판정액터)()
    결과 = d.일괄판정([(2j, 200, 0.3, 7), 사건("표시", "중간"), (2j, 200, 0.6, 7), 사건("모름", 1)])
    assert isinstance(결과[0], float) and 결과[1] is None and type(결과[3]).__name__ == "사건거부"
    assert d.패턴(판정액터).처리한사건 == ["중간"]
    return {"결과": [repr(x) for x in 결과]}
