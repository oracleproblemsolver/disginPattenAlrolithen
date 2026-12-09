"""비지터 (예외 상속을 따라 방문)
    for 미분연산자      ← 여기: 점화식요청 녹화를 방문
    if 독립시행         ← 여기: 시행 녹화를 방문
    try: 종속변수       ← 여기: 통지·기각을 방문
    except: 예외처리    ← 상속
    네 칸이 낸 (효과 타입, 값) 녹화를 고치지 않고 새 연산을 붙인다.
    `받기`가 MRO로 가장 가까운 `방문_클래스이름`을 찾으므로 하위 타입은 상위의 방문을 상속한다.
"""
from 핵심 import 서로소아님, 상한녹화, 판정틀


class 비용추정:
    def 방문_점화식요청(self, t, 쌍):
        return 1

    def 방문_시행(self, t, 횟수, 확률):
        return 횟수

    def 방문_행동효과(self, t, *값):
        return 1

    def 방문_기각(self, t, *값):
        return 0


class 설명:
    def 방문_점화식요청(self, t, 쌍):
        return f"극점 {쌍[1]}의 파데 배율"

    def 방문_시행(self, t, 횟수, 확률):
        return f"{횟수}회 독립시행 분포"

    def 방문_판정예외(self, t, *값):
        return t.__name__


class 녹화판정기(판정틀):
    def __init__(self):
        super().__init__()
        self.녹화 = 상한녹화()

    def 요청(self, 효과타입, *값):
        self.녹화.append((효과타입, 값))
        return 효과타입.처리(self, *값)


def 시연():
    d = 녹화판정기()
    d.판정(2j, 2000, 0.3, 6)
    녹화 = list(d.녹화) + [(서로소아님, (6, 10))]
    비용 = [t.받기(비용추정(), *값) for t, 값 in 녹화]
    문장 = [t.받기(설명(), *값) for t, 값 in 녹화]
    assert 비용 == [1, 2000, 1, 0] and 문장[-1] == "서로소아님"
    return {"비용": 비용, "설명": 문장}
