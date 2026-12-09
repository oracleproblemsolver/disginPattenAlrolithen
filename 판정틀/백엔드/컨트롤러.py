"""컨트롤러 — 4단 형식

    function 처리(요청):
        for 미들웨어:        # 점화식을 넣는다    — 경로 → 크기 → JSON → 스키마. 다듬은 요청 또는 '거부 값'
        if 일괄요청:         # 매개변수를 낳는다  — 단건 / 일괄 / 인증
        return 뷰(모델(…))  # 종속변수          — 값·기각·거부 → (상태, 본문)
        (except)            # 판정예외는 모델(판정틀)이 값으로 돌려준다. 그 밖의 오류는 서버의 경계 하나가 받는다.
"""
import json

import 틀
from 백엔드 import 뷰 as 뷰모듈
from 백엔드.모델 import 허용패턴

최대본문 = 64 * 1024
최대일괄 = 1000
경로표 = {("POST", "/판정"): "단건", ("POST", "/판정/일괄"): "일괄", ("POST", "/인증"): "인증",
         ("GET", "/패턴"): "패턴", ("GET", "/예외목록"): "예외목록", ("GET", "/건강"): "건강"}


def 경로검사(요청):
    키 = (요청["메서드"], 요청["경로"])
    if 키 in 경로표:
        return dict(요청, 동작=경로표[키])
    if any(p == 요청["경로"] for _, p in 경로표):
        return 뷰모듈.메서드거부("메서드", "허용되지 않는 메서드")
    return 뷰모듈.경로거부("경로", "없는 경로")


def 크기검사(요청):
    return 뷰모듈.크기거부("본문", f"{최대본문} 바이트 초과") if 요청["본문길이"] > 최대본문 else 요청


def JSON해석(요청):
    if 요청["메서드"] == "GET":
        return dict(요청, 자료={})
    try:                                                     # 형식 경계: 잘못된 JSON 은 형식거부 값으로
        자료 = json.loads(요청["본문"].decode("utf-8"), parse_constant=lambda c: {"__상수__": c})
    except (ValueError, UnicodeDecodeError, RecursionError):
        return 뷰모듈.형식거부("본문", "JSON 이 아님")
    if not isinstance(자료, dict):
        return 뷰모듈.형식거부("본문", "JSON 객체여야 함")
    return dict(요청, 자료=자료)


def _연산자(v):
    """수 · [실수부, 허수부] · {"가중": w, "극점": 수 또는 [실, 허]} · 그 목록 → 틀의 연산자 (모양이 틀리면 None)"""
    def 수(x):
        if isinstance(x, (int, float)) and not isinstance(x, bool):
            return complex(x)
        if isinstance(x, list) and len(x) == 2 and all(isinstance(y, (int, float)) and not isinstance(y, bool) for y in x):
            return complex(x[0], x[1])
        return None

    def 하나(x):
        if isinstance(x, dict) and set(x) == {"가중", "극점"} and isinstance(x["가중"], (int, float)) \
                and not isinstance(x["가중"], bool) and 수(x["극점"]) is not None:
            return (float(x["가중"]), 수(x["극점"]))
        return 수(x)
    if isinstance(v, list) and v and all(isinstance(x, (list, dict)) for x in v) and not (len(v) == 2 and 수(v) is not None):
        나온 = [하나(x) for x in v]
        return None if None in 나온 else 나온
    return 하나(v)


def _일(항목):
    if isinstance(항목, dict) and set(항목) == {"사건", "값"} and isinstance(항목["사건"], str):
        return 틀.사건(항목["사건"][:50], 항목["값"])
    if not (isinstance(항목, list) and len(항목) == 4):
        return "판정 항목은 [연산자, 횟수, 확률, 기준] 또는 {\"사건\": 종류, \"값\": 값}"
    if any(isinstance(x, dict) and "__상수__" in x for x in 항목):
        return "NaN·Infinity 는 허용되지 않음"
    z = _연산자(항목[0])
    확률 = tuple(항목[2]) if isinstance(항목[2], list) else 항목[2]
    return (z if z is not None else "잘못된 연산자", 항목[1], 확률, 항목[3])   # 범위·타입 검사는 틀의 검문이 한다


def 스키마검사(요청):
    if 요청["메서드"] == "GET":
        return 요청
    자료 = 요청["자료"]
    이름들 = 자료.get("패턴", [])
    if not (isinstance(이름들, list) and all(isinstance(x, str) for x in 이름들)):
        return 뷰모듈.스키마거부("패턴", "문자열 목록이어야 함")
    if len(set(이름들)) != len(이름들) or not set(이름들) <= set(허용패턴):
        return 뷰모듈.기능거부("패턴", "없는 패턴이거나 중복 (GET /패턴)")
    if 요청["동작"] == "일괄":
        항목들 = 자료.get("일들")
        if not (isinstance(항목들, list) and 항목들):
            return 뷰모듈.스키마거부("일들", "비어 있지 않은 목록이어야 함")
        if len(항목들) > 최대일괄:
            return 뷰모듈.크기거부("일들", f"{최대일괄}개 초과")
        일들 = [_일(x) for x in 항목들]
        틀림 = next((i for i, x in enumerate(일들) if isinstance(x, str)), None)
        if 틀림 is not None:
            return 뷰모듈.스키마거부(f"일들[{틀림}]", 일들[틀림])
        return dict(요청, 이름들=이름들, 일들=일들)
    일 = _일(자료.get("입력"))
    if isinstance(일, str) or isinstance(일, 틀.사건):
        return 뷰모듈.스키마거부("입력", 일 if isinstance(일, str) else "사건은 일괄 판정에서만")
    if 요청["동작"] == "인증":
        범위, 층들 = 자료.get("허용범위"), 자료.get("층", ["식", "해"])
        if not (isinstance(범위, list) and len(범위) == 2 and all(isinstance(x, (int, float)) and not isinstance(x, bool)
                                                              for x in 범위) and 범위[0] <= 범위[1]):
            return 뷰모듈.스키마거부("허용범위", "[아래, 위] 실수 두 개")
        if not (isinstance(층들, list) and 층들 and set(층들) <= {"식", "해"} and len(set(층들)) == len(층들)):
            return 뷰모듈.스키마거부("층", "['식', '해'] 의 부분")
        return dict(요청, 이름들=이름들, 일=일, 범위=tuple(범위), 층들=tuple(층들))
    return dict(요청, 이름들=이름들, 일=일)


기본미들웨어 = (경로검사, 크기검사, JSON해석, 스키마검사)


def HTTP상태목록():
    """판정예외 계층 전체 → 상태 코드"""
    return {t.경로(): t.상태코드 for t in 틀.모든타입()}


class 판정컨트롤러:
    def __init__(self, 모델, 뷰=None, 미들웨어들=기본미들웨어):
        self.모델, self.뷰, self.미들웨어들 = 모델, 뷰 or 뷰모듈.응답뷰(), 미들웨어들

    def 처리(self, 요청):
        for 미들웨어 in self.미들웨어들:                    # 점화식을 넣는다: 요청을 한 단계씩 다듬는다
            요청 = 미들웨어(요청)
            if not isinstance(요청, dict):                 # 거부는 값 — 바로 뷰로
                return self.뷰.그리기(요청)
        동작 = 요청["동작"]
        if 동작 == "일괄":                                  # 매개변수(구간)를 낳는다
            return self.뷰.그리기_일괄(self.모델.일괄(요청["이름들"], 요청["일들"]))
        if 동작 == "단건":
            return self.뷰.그리기(self.모델.단건(요청["이름들"], 요청["일"]))
        if 동작 == "인증":
            return self.뷰.그리기(self.모델.인증(요청["이름들"], 요청["일"], 요청["범위"], 요청["층들"]))
        if 동작 == "패턴":
            return 200, {P.이름: {"칸": [k for k in P.칸구현], "성질": P.성질} for P in 허용패턴.values()}
        if 동작 == "예외목록":
            return 200, {"HTTP상태": HTTP상태목록()}
        return 200, {"상태": "정상"}
