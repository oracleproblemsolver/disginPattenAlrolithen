"""중재자
    try: 종속변수       ← 여기 (관찰 칸): 판정 결과를 중재자에게만 알린다 — 판정기들은 서로를 모른다
    for / if / except   ← 틀
    중재자는 판정기를 만들 때 주입한다 (`필요 = ("중재자", "이름표")`). 숨은 전역 연결이 없다.
"""
from collections import defaultdict

from 틀 import 조합, 패턴


class 중재자:
    def __init__(self):
        self.받은함 = defaultdict(list)
        self.참가자 = []

    def 참가(self, 이름표):
        self.참가자.append(이름표)

    def 알림(self, 보낸이, 결과):
        for 이름 in self.참가자:
            if 이름 != 보낸이:
                self.받은함[이름].append((보낸이, 결과))


class 중재(패턴):
    성질 = "투명"
    필요 = ("중재자", "이름표")

    def 관찰(나, 기록):
        나.중재자.알림(나.이름표, 기록.결과)


def 시연():
    m = 중재자()
    D = 조합(중재)
    a, b = D(중재자=m, 이름표="가"), D(중재자=m, 이름표="나")
    m.참가("가")
    m.참가("나")
    v = a.판정(2j, 2000, 0.3, 7)
    assert m.받은함["나"] == [("가", v)] and m.받은함["가"] == []
    assert type(D().판정(2j, 20, 0.5, 7)).__name__ == "조합거부"          # 주입 없음
    assert type(D(중재자=m, 이름표="다", 엉뚱=1).판정(2j, 20, 0.5, 7)).__name__ == "조합거부"   # 모르는 주입
    return {"나의 받은함": len(m.받은함["나"])}
