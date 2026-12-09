"""생산자-소비자
    실행 칸 (하나)      ← 여기: 생산자가 항목 번호를 크기 4의 버퍼에 넣고, 소비자가 꺼내 판정한다
    for / if / try / except ← 틀 — 소비자 한 단계 = 판정 한 번
    협력형 스케줄러(피보나치 차례)로 돌아 실행 순서가 언제나 같다. 결과는 입력 순서로.
"""
from collections import deque

import 계산
from 틀 import 사건거부, 사건, 조합, 패턴


class 생산자소비자(패턴):
    버퍼크기 = 4

    def 실행(나, 항목들, 판정):
        결과, 버퍼 = [None] * len(항목들), deque()
        번호들 = [i for i, x in enumerate(항목들) if not isinstance(x, 사건)]
        for i, x in enumerate(항목들):
            if isinstance(x, 사건):
                결과[i] = 사건거부("사건", "생산자-소비자는 사건을 처리하지 않음")

        def 생산자():
            for i in 번호들:
                while len(버퍼) >= 나.버퍼크기:
                    yield                                    # 가득 참: 차례를 양보
                버퍼.append(i)
                yield

        def 소비자():
            남은 = len(번호들)
            while 남은:
                if not 버퍼:
                    yield                                    # 비었음: 차례를 양보
                    continue
                i = 버퍼.popleft()
                결과[i] = 판정(i)
                남은 -= 1
                yield
        계산.스케줄([생산자(), 소비자()])
        return 결과

    def 명세_순차와같음(나):
        """결과는 입력 순서로, 하나씩 판정한 것과 같다"""
        항목들 = [(2j, 200, (i % 9 + 1) / 10, 6 + i % 2) for i in range(12)]
        return 조합(type(나))().일괄판정(항목들) == [조합()().판정(*x) for x in 항목들]


def 시연():
    from 패턴들.행동20_상태 import 적응차수
    항목들 = [(2j, 500, (i % 9 + 1) / 10, 7) for i in range(20)]
    d, 기준판정기 = 조합(생산자소비자, 적응차수)(), 조합(적응차수)()
    결과 = d.일괄판정(항목들)
    assert 결과 == [기준판정기.판정(*x) for x in 항목들]          # 상태적 조합도 입력 순서와 같은 결과
    return {"개수": len(결과)}
