"""뷰 — 결과를 HTTP 상태와 JSON 본문으로

결과는 세 종류다: 값(float) / 기각(도메인 판정 결과) / 거부(입력·요청 문제).
상태 코드는 예외 타입의 상속을 따라 가장 가까운 조상에서 정해진다(비지터의 MRO 디스패치와 같은 원리).
그래서 새 거부 타입을 만들면 부모의 상태 코드를 자동으로 물려받는다. 이 대응표는 DB(HTTP상태)에 key → value로 남긴다.

    판정예외                       500  (예상 못 한 도메인 예외)
     └ 기각                        200  (판정 결과: 허용 구간 없음 — 오류가 아님)
        └ 입력거부                  422  (검문: 값의 의미가 틀림)
           └ 요청거부               400  (미들웨어: 요청 형식이 틀림)
              ├ 크기거부            413
              ├ 메서드거부          405
              └ 경로거부            404
"""
import json
import math

import 핵심 as H


# ═══ 정적 층: 요청 단계의 거부 타입 (검문의 입력거부를 상속) ═══
class 요청거부(H.입력거부):
    pass


class 형식거부(요청거부):
    pass


class 스키마거부(요청거부):
    pass


class 기능거부(요청거부):
    pass


class 크기거부(요청거부):
    pass


class 메서드거부(요청거부):
    pass


class 경로거부(요청거부):
    pass


상태표 = {"판정예외": 500, "기각": 200, "입력거부": 422, "요청거부": 400,
         "크기거부": 413, "메서드거부": 405, "경로거부": 404}


def 상태코드(t):
    for c in t.__mro__:
        if c.__name__ in 상태표:
            return 상태표[c.__name__]
    return 500


class 응답뷰:
    """방문_<클래스이름> 을 MRO로 찾아 본문을 만든다(판정예외.받기)."""

    def 그리기(self, 결과):
        if isinstance(결과, float):
            return 200, self.값(결과)
        if isinstance(결과, H.판정예외):
            return 상태코드(type(결과)), type(결과).받기(self, 결과)
        return 500, {"판정": "오류", "사유": "알 수 없는 결과 형식"}

    def 그리기_일괄(self, 결과들):
        항목들 = [self.그리기(r) for r in 결과들]
        return 200, {"판정": "일괄", "개수": len(항목들),
                     "결과": [dict(본문, 상태=상태) for 상태, 본문 in 항목들]}

    def 값(self, v):
        return {"판정": "통과", "값": v if math.isfinite(v) else None}

    # ── 방문 메서드: 상속을 따라 골라진다 ──
    def 방문_입력거부(self, t, e):
        return {"판정": "거부", "종류": t.__name__, "항목": e.항목, "사유": e.사유}

    def 방문_기각(self, t, e):
        return {"판정": "기각", "종류": t.__name__, "기준": e.기준, "길이": e.길이}

    def 방문_판정예외(self, t, e):
        return {"판정": "오류", "종류": t.__name__}


def 직렬화(본문):
    return json.dumps(본문, ensure_ascii=False, allow_nan=False).encode("utf-8")
