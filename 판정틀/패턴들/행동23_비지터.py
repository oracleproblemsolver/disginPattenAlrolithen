"""비지터
    결과 타입(판정예외 계층)을 고치지 않고 새 연산을 붙인다 (틀의 `방문`).
    `방문`이 결과 타입의 상속 경로에서 가장 가까운 `방문_<타입이름>` 을 찾으므로, 하위 타입은 상위의 방문을 물려받는다.
    for / if / try / except ← 틀
"""
from 틀 import 방문, 조합, 판정틀


class 요약방문자:
    def 방문_통과(self, v):
        return f"값 {v:.6f}"

    def 방문_기각(self, e):
        return f"기각: {e.사유}"

    def 방문_입력거부(self, e):
        return f"입력 거부({e.항목})"

    def 방문_판정예외(self, e):
        return f"오류: {type(e).__name__}"

    def 방문_사건(self, _):
        return "사건 처리"

    def 방문_기타(self, x):
        return repr(x)


def 시연():
    from 패턴들.행동21_전략 import 최빈
    결과 = [판정틀().판정(2j, 2000, 0.3, 7), 판정틀().판정(2j, 10, 1.0, 10), 판정틀().판정(2j, 10, 2.0, 7),
          조합(최빈, 최빈)().판정(2j, 10, 0.5, 7), None]
    글 = [방문(r, 요약방문자()) for r in 결과]
    assert 글[0].startswith("값") and 글[1].startswith("기각") and 글[2] == "입력 거부(확률)"
    assert 글[3] == "오류: 조합거부" and 글[4] == "사건 처리"
    return {"요약": 글}
