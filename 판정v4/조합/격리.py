"""격리 — 요청 하나 = 인스턴스 하나라는 격리가 실제로 지켜지는지 보는 사후 검사 (보안)

    function 격리검사(조합, 작업들):
        처음 ← 새 인스턴스가 보는 가변 상태의 지문
        한 인스턴스로 작업들을 모두 판정한다          # 앞 요청
        나중 ← 또 다른 새 인스턴스가 보는 지문        # 다음 요청이 보는 것
        return 처음과 나중이 다른 이름들             # 다르면 앞 요청의 데이터가 다음 요청으로 샌 것

지문은 세 곳의 가변 값(list·dict·set·deque·bytearray)을 본다.
    인스턴스 속성 / MRO의 클래스 속성 / MRO 클래스가 정의된 모듈의 전역 변수
객체 주소(0x…)는 인스턴스마다 다르므로 지운다.
모듈 수준의 순수 함수 캐시(파데·분포·마스크)는 입력이 같으면 값이 같아 격리와 무관하므로 보지 않는다(함수 객체라 가변 값이 아님).
모듈 전역 가운데 실행 중에 바뀌는 것이 정상인 등록부는 `격리_제외 = {"모듈": {"이름", …}}`로 뺀다.
파일·DB 같은 바깥 자원은 이 검사의 범위 밖이다.
"""
import re
import sys
from collections import deque

_가변 = (list, dict, set, deque, bytearray)
_주소 = re.compile(r" at 0x[0-9a-fA-F]+")


def _표기(v):
    """객체 주소는 인스턴스마다 다르므로 지우고 비교한다 (바운드 메서드 등)"""
    return _주소.sub("", repr(v))


def 지문(d, 격리_제외=None):
    본 = {}
    제외 = 격리_제외 or {}
    for 모듈이름 in sorted({c.__module__ for c in type(d).__mro__}):
        모듈 = sys.modules.get(모듈이름)
        if 모듈 is None or 모듈이름 == "builtins":
            continue
        for k, v in vars(모듈).items():
            if not k.startswith("__") and isinstance(v, _가변) and k not in 제외.get(모듈이름, ()):
                본[f"{모듈이름}:{k}"] = _표기(v)
    for c in reversed(type(d).__mro__):
        for k, v in vars(c).items():
            if not k.startswith("__") and isinstance(v, _가변):
                본[f"{c.__name__}.{k}"] = _표기(v)
    for k, v in vars(d).items():
        if isinstance(v, _가변):
            본[k] = _표기(v)
    return 본


def 격리검사(조합, 작업들, 격리_제외=None):
    """앞 요청이 다음 요청의 초기 상태를 바꾼 이름 목록 (빈 목록이면 격리됨)"""
    처음 = 지문(조합(), 격리_제외)
    앞 = 조합()
    for 일 in 작업들:
        앞.판정(*일)
    나중 = 지문(조합(), 격리_제외)
    return sorted(k for k in 처음.keys() | 나중.keys() if 처음.get(k) != 나중.get(k))
