"""봉인 — 캐시에 맡기는 값을 틀이 봉인한다 (프록시의 키 무시·값 바꿔치기를 적중마다 잡는다)

    틀이 계산한 결과는 봉투에 넣어 캐시 칸에 넘긴다. 봉투 = (키 지문, 결과의 글, 서명)
        서명 = HMAC-SHA256(프로세스 비밀, 키 지문 ‖ 결과의 글)
    캐시 칸이 돌려준 봉투를 틀이 열 때마다 확인한다: 봉투인가, 서명이 맞는가, 키 지문이 지금 키와 같은가.
    어긋나면 칸오류 — 표본이 아니라 모든 적중을 본다.
    패턴은 봉투를 만들 수 없다 (_봉인은 틀 안에서만, 패턴 코드는 _로 시작하는 틀 이름을 쓸 수 없다).
    DB캐시처럼 밖에 저장할 때는 봉투.글로() / 봉투.읽기(글) — 서명까지 저장하고, 읽을 때 다시 확인한다.
    비밀은 프로세스마다 새로 만든다: 다른 프로세스가 저장한 봉투는 서명이 맞지 않아 '없는 것'으로 취급되고 다시 계산된다.
"""
import hashlib
import hmac
import json
import os

from 틀.결과 import 모든타입, 판정예외

_비밀 = os.urandom(32)


def 키지문(키):
    return hashlib.sha256(repr(키).encode("utf-8")).hexdigest()


def _글(결과):
    if isinstance(결과, float):
        return json.dumps({"값": repr(결과)})
    return json.dumps({"종류": type(결과).__name__, "항목": 결과.항목, "사유": 결과.사유}, ensure_ascii=False, sort_keys=True)


def _서명(지문, 글):
    return hmac.new(_비밀, (지문 + "\x00" + 글).encode("utf-8"), hashlib.sha256).hexdigest()


class 봉투:
    __slots__ = ("지문", "글", "서명")

    def __init__(self, 지문, 글, 서명):
        object.__setattr__(self, "지문", 지문)
        object.__setattr__(self, "글", 글)
        object.__setattr__(self, "서명", 서명)

    def __setattr__(self, k, v):
        raise AttributeError("봉투는 바꿀 수 없음")

    def 글로(self):
        return json.dumps([self.지문, self.글, self.서명], ensure_ascii=False)

    @staticmethod
    def 읽기(글):
        """저장한 글 → 봉투 (모양이 틀리면 None). 서명 확인은 틀이 연다 때 한다."""
        try:
            지문, 내용, 서명 = json.loads(글)
        except (ValueError, TypeError):
            return None
        return 봉투(지문, 내용, 서명) if all(isinstance(x, str) for x in (지문, 내용, 서명)) else None


def _봉인(키, 결과):
    지문, 글 = 키지문(키), _글(결과)
    return 봉투(지문, 글, _서명(지문, 글))


def _열기(봉, 키):
    """봉투 → 결과 (맞지 않으면 None)"""
    if not isinstance(봉, 봉투) or not hmac.compare_digest(봉.서명, _서명(봉.지문, 봉.글)) or 봉.지문 != 키지문(키):
        return None
    d = json.loads(봉.글)
    if "값" in d:
        return float(d["값"])
    타입 = {t.__name__: t for t in 모든타입()}.get(d["종류"])
    return 타입(d["항목"], d["사유"]) if 타입 is not None and issubclass(타입, 판정예외) else None
