"""상태
    for 미분연산자      ← 여기: 배율 차수를 현재 상태 객체가 정한다
    try: 종속변수       ← 여기: 판정기가 자기 자신의 `통지`를 구독해 결과 변화로 상태를 바꾼다
    if / except         ← 상속
"""
from 핵심 import 판정틀


class 탐색:
    차수 = 1

    def 다음(self, 변화):
        return 정밀() if 변화 > 0.05 else self


class 정밀:
    차수 = 3

    def 다음(self, 변화):
        return 탐색() if 변화 < 0.01 else self


class 고정:
    def __init__(self, 차수):
        self.차수 = 차수

    def 다음(self, 변화):
        return self


class 적응판정기(판정틀):
    def __init__(self, **kw):
        super().__init__(**kw)
        self.상태, self.직전, self.이력 = 탐색(), None, []
        self.구독자들.append(self._전이)

    @property
    def 차수(self):
        return self.상태.차수

    @차수.setter
    def 차수(self, 값):                                     # [결함수정] 바깥에서 정하면 그 차수로 고정
        self.상태 = 고정(값)

    def _전이(self, 값):
        self.이력.append(type(self.상태).__name__)
        변화 = 0.0 if self.직전 is None else abs(값 - self.직전)
        self.상태, self.직전 = self.상태.다음(변화), 값


def 시연():
    d = 적응판정기()
    for p in (0.30, 0.31, 0.60, 0.605, 0.606):
        d.판정(2j, 2000, p, 7)
    assert d.이력 == ["탐색", "탐색", "탐색", "정밀", "정밀"] and type(d.상태).__name__ == "탐색"
    return {"상태이력": d.이력}
