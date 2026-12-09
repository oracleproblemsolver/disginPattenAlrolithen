"""옵저버
    try: 종속변수       ← 여기: 허용된 값이 나오면 `통지` 타입이 모든 구독자에게 보낸다
                          기각되면 통지하지 않는다
    for / if / except   ← 상속
"""
from 핵심 import 판정틀


class 통계구독자:
    def __init__(self):
        self.개수, self.합 = 0, 0.0

    def __call__(self, 값):
        self.개수 += 1
        self.합 += 값


def 시연():
    기록, 통계 = [], 통계구독자()
    d = 판정틀(구독자들=[기록.append, 통계])
    for p in (0.2, 0.4, 0.6):
        d.판정(2j, 1000, p, 7)
    d.구독자들.remove(기록.append)                         # 구독 해지
    d.판정(2j, 1000, 0.8, 7)
    d.판정(2j, 10, 1.0, 10)                                # 기각 → 통지 없음
    assert len(기록) == 3 and 통계.개수 == 4
    return {"기록": 기록, "평균": 통계.합 / 통계.개수}
