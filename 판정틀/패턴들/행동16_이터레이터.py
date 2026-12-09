"""이터레이터
    판정을 지연 계산으로 훑는다 (틀의 `차례로`). for / if / try / except ← 틀
    끝없는 입력열도 필요한 만큼만 판정한다.
"""
import itertools

from 틀 import 조합


def 시연():
    from 패턴들.행동19_옵저버 import 관찰
    d = 조합(관찰)()
    끝없는 = ((2j, 200, (i % 9 + 1) / 10, 7) for i in itertools.count())
    처음5 = list(itertools.islice(d.차례로(끝없는), 5))
    assert len(처음5) == 5 and len(d.패턴(관찰).값들) == 5      # 다섯 번만 판정
    return {"값": 처음5}
