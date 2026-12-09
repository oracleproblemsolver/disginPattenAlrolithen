"""작업자 풀
    실행 칸 (하나)      ← 여기: 작업자 K개가 공유 대기열에서 판정 하나씩 처리한다 — 작업자 한 단계 = 판정 한 번
    for / if / try / except ← 틀
    작업자풀    협력형 스케줄러 (피보나치 차례) — 배분까지 언제나 같다. 상태적 조합에도 쓸 수 있다.
    스레드풀    실제 스레드 (병렬 = True) — 틀이 안전 조건을 강제한다:
                상태적 패턴·판정 범위 상태·캐시와는 조합 거부, 판정은 계산만 하고 관찰 알림은 끝난 뒤 입력 순서로.
                그래서 스레드가 어떤 순서로 끝나도 결과·관찰 기록이 순차와 같다.
"""
from collections import deque
from concurrent.futures import ThreadPoolExecutor

import 계산
from 틀 import 사건거부, 사건, 조합, 패턴


class 작업자풀(패턴):
    작업자수 = 3
    상태 = {"배분": list}

    def 실행(나, 항목들, 판정):
        결과 = [사건거부("사건", "작업자 풀은 사건을 처리하지 않음") if isinstance(x, 사건) else None for x in 항목들]
        대기열 = deque(i for i, x in enumerate(항목들) if not isinstance(x, 사건))

        def 작업자(번호):
            while 대기열:
                i = 대기열.popleft()
                결과[i] = 판정(i)
                나.배분.append((번호, i))
                yield
        계산.스케줄([작업자(k) for k in range(나.작업자수)])
        return 결과

    def 명세_순차와같음(나):
        """결과는 입력 순서로, 하나씩 판정한 것과 같다"""
        항목들 = [(2j, 200, (i % 9 + 1) / 10, 6 + i % 2) for i in range(12)]
        return 조합(type(나))().일괄판정(항목들) == [조합()().판정(*x) for x in 항목들]


class 스레드풀(패턴):
    병렬 = True
    작업자수 = 4

    def 실행(나, 항목들, 판정):
        결과 = [사건거부("사건", "스레드풀은 사건을 처리하지 않음") if isinstance(x, 사건) else None for x in 항목들]
        with ThreadPoolExecutor(나.작업자수) as 풀:
            미래 = [(i, 풀.submit(판정, i)) for i, x in enumerate(항목들) if not isinstance(x, 사건)]
        for i, f in 미래:
            결과[i] = f.result()
        return 결과

    def 명세_순차와같음(나):
        """스레드가 어떤 순서로 끝나도 결과는 입력 순서로, 하나씩 판정한 것과 같다"""
        항목들 = [(2j, 300, (i % 9 + 1) / 10, 6 + i % 2) for i in range(24)]
        return 조합(type(나))().일괄판정(항목들) == [조합()().판정(*x) for x in 항목들]


def 시연():
    항목들 = [(2j, 300, (i % 9 + 1) / 10, 6 + i % 2) for i in range(30)]
    a, b = 조합(작업자풀)(), 조합(작업자풀)()
    assert a.일괄판정(항목들) == b.일괄판정(항목들) == [조합()().판정(*x) for x in 항목들]
    assert a.패턴(작업자풀).배분 == b.패턴(작업자풀).배분              # 배분도 재현
    from 패턴들.행동19_옵저버 import 관찰
    from 패턴들.행동20_상태 import 적응차수
    d = 조합(스레드풀, 관찰)()
    assert d.일괄판정(항목들) == [조합()().판정(*x) for x in 항목들]
    assert d.패턴(관찰).값들 == [조합()().판정(*x) for x in 항목들]          # 관찰도 입력 순서로
    assert type(조합(스레드풀, 적응차수)().판정(2j, 10, 0.5, 7)).__name__ == "조합거부"   # 상태적과는 거부
    return {"작업자별": {k: sum(1 for w, _ in a.패턴(작업자풀).배분 if w == k) for k in range(3)}}
