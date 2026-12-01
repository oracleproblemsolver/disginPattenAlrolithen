"""중재자
    for 미분연산자      ← 상속
    if 독립시행         ← 상속
    try: 종속변수       ← 여기: 끝의 통지가 중재자로만 감
    except: 예외처리    ← 상속
    try: 종속변수 끝의 `통지`가 중재자에게만 간다. 판정틀들은 서로를 모른다. 네 칸은 상속.
"""
from 핵심 import 판정틀


class 판정위원회:
    def __init__(self, 허용오차):
        self.허용오차, self.보고 = 허용오차, {}

    def 등록(self, 이름, d):
        d.구독자들.append(lambda 값: self.보고.__setitem__(이름, 값))
        return d

    def 합의(self):
        v = list(self.보고.values())
        return max(v) - min(v) <= self.허용오차


def 시연():
    위원회 = 판정위원회(1e-6)
    for 차수 in (2, 3, 4):
        d = 판정틀()
        d.차수 = 차수
        위원회.등록(f"파데{차수}", d).판정(2j, 2000, 0.3, 6)
    assert 위원회.합의()
    return {"보고": 위원회.보고}
