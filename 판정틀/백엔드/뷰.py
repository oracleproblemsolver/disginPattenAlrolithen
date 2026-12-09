"""뷰 — 결과 타입을 방문해 (상태 코드, 본문)을 만든다. 상태 코드는 타입이 물려받는다."""
import json
import math

import 틀


class 요청거부(틀.입력거부):
    상태코드 = 400


class 형식거부(요청거부):
    pass


class 스키마거부(요청거부):
    pass


class 기능거부(요청거부):
    pass


class 크기거부(요청거부):
    상태코드 = 413


class 메서드거부(요청거부):
    상태코드 = 405


class 경로거부(요청거부):
    상태코드 = 404


class 응답뷰:
    """비지터: 방문_<타입> 을 결과 타입의 상속 경로에서 찾는다"""

    def 그리기(self, 결과):
        return (결과.상태코드 if isinstance(결과, 틀.판정예외) else 200), 틀.방문(결과, self)

    def 그리기_일괄(self, 결과들):
        항목들 = [self.그리기(r) for r in 결과들]
        return 200, {"판정": "일괄", "개수": len(항목들), "결과": [dict(본문, 상태=상태) for 상태, 본문 in 항목들]}

    def 방문_통과(self, v):
        return {"판정": "통과", "값": v if math.isfinite(v) else None}

    def 방문_인증결과(self, e):
        return e.본문()

    def 방문_판정예외(self, e):
        return e.본문()

    def 방문_칸오류(self, e):
        return {"판정": "오류", "종류": "칸오류", "항목": e.항목}       # 사유(패턴 이름)는 서버 기록에만

    def 방문_사건(self, _):
        return {"판정": "사건"}

    def 방문_기타(self, x):
        return {"판정": "오류", "종류": "알 수 없는 결과"}


def 직렬화(본문):
    return json.dumps(본문, ensure_ascii=False, allow_nan=False).encode("utf-8")
