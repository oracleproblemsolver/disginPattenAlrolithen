"""컨트롤러 — 4단 형식

    function 처리(요청):
        for 미들웨어:        # 점화식을 넣는다    — 메서드 → 크기 → JSON → 스키마. 각 단계는 다듬은 요청 또는 '거부 값'을 돌려준다
        if 일괄요청:         # 매개변수를 낳는다  — 단건/일괄 구간
        return 뷰(모델(…))  # 종속변수          — 값·기각·거부 → (상태, 본문)
        (except)            # 판정예외만 — 도메인 예외는 모델(판정틀)의 except 칸이 값으로 바꿔 돌려준다.
                            #                     그 밖의 예상 못 한 오류는 서버의 경계 하나가 받는다.

컨트롤러와 미들웨어에는 raise 도 try 도 없다. JSON 해석의 try 하나만 형식 경계로 둔다(예외목록 DB에 등록).
"""
import json
import math

from 백엔드 import 뷰 as 뷰모듈
from 백엔드.모델 import 허용기능
from 조합 import 믹스인 as V

최대본문 = 64 * 1024
최대일괄 = 1000
경로표 = {("POST", "/판정"): "단건", ("POST", "/판정/일괄"): "일괄",
         ("GET", "/예외목록"): "예외목록", ("GET", "/건강"): "건강",
         ("POST", "/judge"): "단건", ("POST", "/judge/batch"): "일괄",          # ASCII 별칭
         ("GET", "/exceptions"): "예외목록", ("GET", "/health"): "건강"}


# ═══ 미들웨어: (요청) → 요청 | 요청거부 ═══
def 경로검사(요청):
    키 = (요청["메서드"], 요청["경로"])
    if 키 in 경로표:
        return dict(요청, 동작=경로표[키])
    if any(p == 요청["경로"] for _, p in 경로표):
        return 뷰모듈.메서드거부("메서드", f"{요청['메서드']} 은 허용되지 않음")
    return 뷰모듈.경로거부("경로", f"{요청['경로']} 없음")


def 크기검사(요청):
    if 요청["본문길이"] > 최대본문:
        return 뷰모듈.크기거부("본문", f"{최대본문} 바이트 초과")
    return 요청


def _상수거부(이름):
    return {"__상수거부__": 이름}                          # NaN·Infinity 를 값으로 표시해 두었다가 스키마에서 거부


def JSON해석(요청):
    if 요청["동작"] in ("예외목록", "건강"):
        return dict(요청, 자료={})
    try:                                                  # 형식 경계: 잘못된 JSON 을 '형식거부' 값으로
        자료 = json.loads(요청["본문"].decode("utf-8"), parse_constant=_상수거부)
    except (ValueError, UnicodeDecodeError, RecursionError):   # 깊은 중첩 공격도 형식거부로
        return 뷰모듈.형식거부("본문", "JSON 이 아님")
    if not isinstance(자료, dict):
        return 뷰모듈.형식거부("본문", "JSON 객체여야 함")
    return dict(요청, 자료=자료)


def _복소(v):
    """연산자: 수 하나(실수) 또는 [실수부, 허수부]"""
    if isinstance(v, bool):
        return None
    if isinstance(v, (int, float)):
        return complex(v, 0)
    if isinstance(v, list) and len(v) == 2 and all(isinstance(x, (int, float)) and not isinstance(x, bool) for x in v):
        return complex(v[0], v[1])
    return None


def _일(항목):
    """[연산자, 횟수, 확률, 기준] 또는 {"연산자":…, "횟수":…, "확률":…, "기준":…} → 튜플 | 사유"""
    if isinstance(항목, dict):
        항목 = [항목.get("연산자"), 항목.get("횟수"), 항목.get("확률"), 항목.get("기준")]
    if not (isinstance(항목, list) and len(항목) == 4):
        return "판정 항목은 [연산자, 횟수, 확률, 기준]"
    if any(isinstance(x, dict) and "__상수거부__" in x for x in 항목):
        return "NaN·Infinity 는 허용되지 않음"
    z = _복소(항목[0])
    if z is None:
        return "연산자는 수 또는 [실수부, 허수부]"
    확률 = 항목[2]
    if isinstance(확률, list):
        확률 = tuple(확률)                                 # 시행별 확률 — 의미 검사는 검문이 한다
    return (z, 항목[1], 확률, 항목[3])                     # 범위·정수성 등 의미 검사는 모델의 검문 칸이 한다


def 스키마검사(요청):
    if 요청["동작"] in ("예외목록", "건강"):
        return 요청
    자료 = 요청["자료"]
    기능들 = 자료.get("기능", [])
    if not (isinstance(기능들, list) and all(isinstance(f, str) for f in 기능들)):
        return 뷰모듈.스키마거부("기능", "문자열 목록이어야 함")
    if len(set(기능들)) != len(기능들) or not set(기능들) <= set(허용기능):
        return 뷰모듈.기능거부("기능", f"허용: {', '.join(허용기능)} (중복 불가)")
    충돌 = V.충돌(기능들)
    if 충돌:
        return 뷰모듈.기능거부("기능", f"같은 칸 충돌: {충돌}")
    if 요청["동작"] == "단건":
        일 = _일(자료.get("판정"))
        if isinstance(일, str):
            return 뷰모듈.스키마거부("판정", 일)
        return dict(요청, 기능들=기능들, 일=일)
    항목들 = 자료.get("일들")
    if not isinstance(항목들, list) or not 항목들:
        return 뷰모듈.스키마거부("일들", "비어 있지 않은 목록이어야 함")
    if len(항목들) > 최대일괄:
        return 뷰모듈.크기거부("일들", f"{최대일괄}개 초과")
    일들 = []
    for i, 항목 in enumerate(항목들):
        일 = _일(항목)
        if isinstance(일, str):
            return 뷰모듈.스키마거부(f"일들[{i}]", 일)
        일들.append(일)
    return dict(요청, 기능들=기능들, 일들=일들)


기본미들웨어 = (경로검사, 크기검사, JSON해석, 스키마검사)


# ═══ 컨트롤러 ═══
class 판정컨트롤러:
    def __init__(self, 모델, 뷰=None, 미들웨어들=기본미들웨어):
        self.모델, self.뷰, self.미들웨어들 = 모델, 뷰 or 뷰모듈.응답뷰(), 미들웨어들

    def 처리(self, 요청):
        for 미들웨어 in self.미들웨어들:                    # 점화식을 넣는다: 요청을 한 단계씩 다듬는다
            요청 = 미들웨어(요청)
            if not isinstance(요청, dict):                 # 거부는 값 — 바로 뷰로
                return self.뷰.그리기(요청)
        동작 = 요청["동작"]
        if 동작 == "일괄":                                  # 매개변수(구간)를 낳는다: 단건/일괄
            return self.뷰.그리기_일괄(self.모델.일괄(요청["기능들"], 요청["일들"]))
        if 동작 == "단건":
            return self.뷰.그리기(self.모델.단건(요청["기능들"], 요청["일"]))   # 종속변수
        if 동작 == "예외목록":
            return 200, {"HTTP상태": HTTP상태목록()}
        return 200, {"상태": "정상"}


def HTTP상태목록():
    """판정예외 계층 전체 → 상태 코드 (DB HTTP상태 테이블과 같은 내용)"""
    import 핵심 as H
    결과, 쌓기 = {}, [H.판정예외]
    while 쌓기:
        c = 쌓기.pop()
        결과[c.경로()] = 뷰모듈.상태코드(c)
        쌓기.extend(c.__subclasses__())
    return dict(sorted(결과.items()))
