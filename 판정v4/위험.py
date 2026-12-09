"""위험 변수 = 예외 타입 (보안 칸이 없는 골격틀의 동작을 기록한다 — 보안 판정틀 결과는 test_보안.py)

정적 층(상속)으로 '무엇이 위험한가'를 선언한다.
    판정예외
     └ 위험                         처리기: 탐침을 실행해 실측 분류를 돌려준다 (모든 위험이 상속)
        ├ 조용한오답 / 오류 / 경계정상      ← 분류
        └ 입력 / 필드 / 자원 / 조합 / 스케줄 ← 구역
           └ 구체 위험 타입 (다중 상속: 분류 × 구역)

구체 타입은 `탐침`(재현 코드)과, 분류가 조용한오답·경계정상이면 `기대`(옳다면 참이어야 할 조건)를 가진다.
빠뜨리면 클래스 정의 순간 거부된다.
DB key = `위험.<분류>.<구역>.<타입이름>`, value = 선언 정보 + 실측 결과.
"""
import math
import sys

import numpy as np

import 핵심 as H


# ═══════════════════════ 정적 층 ═══════════════════════
class 위험(H.판정예외):
    추상 = True
    분류명 = 구역명 = ""
    변수 = 값 = 증상 = 원인 = 막는법 = ""
    결함 = False                         # True면 입구 검사로 못 막는 코드 결함
    수정 = ""                            # 결함을 고쳤으면 어디서 고쳤는지
    기대 = None

    def __init_subclass__(cls, **kw):
        super().__init_subclass__(**kw)
        if not cls.추상:
            if "탐침" not in cls.__dict__:
                raise TypeError(f"{cls.__name__}: 탐침이 없습니다")
            if cls.분류명 in ("조용한오답", "경계정상") and cls.기대 is None:
                raise TypeError(f"{cls.__name__}: 기대 조건이 없습니다")

    @classmethod
    def 경로(cls):
        return f"위험.{cls.분류명}.{cls.구역명}.{cls.__name__}"

    @classmethod
    def 처리(cls, 판정기=None):          # 모든 위험이 상속하는 유일한 처리기
        try:
            r = cls.탐침()
        except Exception as e:  # noqa: BLE001 — 탐침의 목적이 예외 수집
            실측, 내용 = "오류", f"{type(e).__name__}: {str(e)[:100]}"
        else:
            옳음 = cls.기대(r) if cls.기대 is not None else True
            실측, 내용 = ("경계정상" if 옳음 else "조용한오답"), repr(r)[:100]
        return {"변수": cls.변수, "값": cls.값, "증상": cls.증상, "원인": cls.원인, "막는법": cls.막는법,
                "결함": cls.결함, "수정": cls.수정, "선언분류": cls.분류명, "실측분류": 실측, "실측내용": 내용,
                "일치": 실측 == cls.분류명}


# 분류
class 조용한오답(위험):
    추상, 분류명 = True, "조용한오답"


class 오류(위험):
    추상, 분류명 = True, "오류"


class 경계정상(위험):
    추상, 분류명 = True, "경계정상"


# 구역
class 입력(위험):
    추상, 구역명 = True, "입력"


class 필드(위험):
    추상, 구역명 = True, "필드"


class 자원(위험):
    추상, 구역명 = True, "자원"


class 조합(위험):
    추상, 구역명 = True, "조합"


class 스케줄(위험):
    추상, 구역명 = True, "스케줄"


# 분류 × 구역
class 입력_조용(조용한오답, 입력): 추상 = True                    # noqa: E701
class 입력_오류(오류, 입력): 추상 = True                          # noqa: E701
class 입력_정상(경계정상, 입력): 추상 = True                      # noqa: E701
class 필드_조용(조용한오답, 필드): 추상 = True                    # noqa: E701
class 필드_오류(오류, 필드): 추상 = True                          # noqa: E701
class 필드_정상(경계정상, 필드): 추상 = True                      # noqa: E701
class 자원_조용(조용한오답, 자원): 추상 = True                    # noqa: E701
class 자원_정상(경계정상, 자원): 추상 = True                      # noqa: E701
class 조합_정상(경계정상, 조합): 추상 = True                      # noqa: E701
class 조합_조용(조용한오답, 조합): 추상 = True                    # noqa: E701
class 조합_오류(오류, 조합): 추상 = True                          # noqa: E701
class 스케줄_조용(조용한오답, 스케줄): 추상 = True                # noqa: E701
class 스케줄_오류(오류, 스케줄): 추상 = True                      # noqa: E701


# ═══════════════════════ 보조 ═══════════════════════
def 판(*a, **kw):
    return H.골격틀(**kw).판정(*a)


def 유한실수(v):
    return isinstance(v, float) and math.isfinite(v)


def 아님(v):                              # 조용한오답: 지금 코드에서는 '옳은 결과'가 나올 수 없음을 선언
    return False


def 필드판정(이름, 값, 횟수=100):
    d = H.골격틀()
    setattr(d, 이름, 값)
    return d.판정(2j, 횟수, 0.3, 7)


기준값 = H.골격틀().판정(2j, 2000, 0.3, 6)


# ═══════════════════════ 입력 ═══════════════════════
class 연산자_증가극점(입력_조용):
    변수, 값, 증상 = "연산자", "+500, 횟수 20000", "nan"
    원인, 막는법 = "|z|ᴺ overflow → inf×0 = nan", "Re(연산자)·h·횟수 < 700"
    탐침, 기대 = staticmethod(lambda: 판(500 + 0j, 20000, 0.3, 7)), staticmethod(유한실수)


class 연산자_nan(입력_조용):
    변수, 값, 증상, 원인, 막는법 = "연산자", "nan", "nan", "그대로 전파", "math.isfinite 검사"
    탐침, 기대 = staticmethod(lambda: 판(complex("nan"), 100, 0.3, 7)), staticmethod(유한실수)


class 횟수_음수(입력_조용):
    변수, 값, 증상 = "횟수", "-5", "길이 0 분포로 바뀌어 기각"
    원인, 막는법 = "점화식 배열이 비어 길이 1 분포", "횟수 >= 0 정수"
    탐침, 기대 = staticmethod(lambda: 판(2j, -5, 0.3, 7)), staticmethod(아님)


class 확률_음수(입력_조용):
    변수, 값, 증상 = "확률", "-0.2", "확률 0처럼 진행"
    원인, 막는법 = "p <= 0 분기가 0과 음수를 구분하지 않음", "0 <= 확률 <= 1"
    탐침, 기대 = staticmethod(lambda: 판(2j, 100, -0.2, 7)), staticmethod(아님)


class 확률_nan(입력_조용):
    변수, 값, 증상, 원인, 막는법 = "확률", "nan", "nan", "비교가 모두 거짓 → 점화식 분기", "math.isfinite 검사"
    탐침, 기대 = staticmethod(lambda: 판(2j, 100, float("nan"), 7)), staticmethod(유한실수)


class 확률_길이불일치(입력_조용):
    변수, 값, 증상 = "확률", "tuple 길이 50 ≠ 횟수 100 (푸리에)", "횟수를 무시"
    원인, 막는법 = "분포_푸리에가 n = len(확률들)로 덮어씀", "len(확률) == 횟수"
    탐침 = staticmethod(lambda: 판(2j, 100, (0.3,) * 50, 7, 분포전략=H.분포_푸리에))
    기대 = staticmethod(아님)


class 기준_영(입력_조용):
    변수, 값, 증상 = "기준", "0", "길이 1만 허용 → 대부분 기각"
    원인, 막는법 = "gcd(N, 0) = N", "기준 >= 1"
    탐침, 기대 = staticmethod(lambda: 판(2j, 100, 0.3, 0)), staticmethod(아님)


class 연산자_파데분모근(입력_오류):
    변수, 값, 증상 = "연산자", "파데(2,2) 분모의 근 (x = 3 ± √3 i)", "ZeroDivisionError"
    원인, 막는법 = "파데 분모 = 0", "분모 |·| > ε 검사"
    탐침 = staticmethod(lambda: 판(complex(3000, 1732.0508075688772), 100, 0.3, 7))


class 연산자_numpy배열(입력_오류):
    변수, 값, 증상, 원인, 막는법 = "연산자", "numpy 배열", "TypeError", "lru_cache key 불가", "list/tuple로"
    탐침 = staticmethod(lambda: 판(np.array([2j, 3j]), 100, 0.3, 7))


class 횟수_음수_확률1(입력_오류):
    변수, 값, 증상, 원인, 막는법 = "횟수", "-5 + 확률 1", "ValueError", "음수 길이 배열", "횟수 >= 0"
    탐침 = staticmethod(lambda: 판(2j, -5, 1.0, 7))


class 횟수_float_확률1(입력_오류):
    변수, 값, 증상, 원인, 막는법 = "횟수", "2000.0 + 확률 1", "TypeError", "np.zeros(float)", "int(횟수)"
    탐침 = staticmethod(lambda: 판(2j, 2000.0, 1.0, 7))


class 확률_1초과(입력_오류):
    변수, 값, 증상, 원인, 막는법 = "확률", "1.5", "ValueError", "log(음수)", "0 <= 확률 <= 1"
    탐침 = staticmethod(lambda: 판(2j, 100, 1.5, 7))


class 확률_list(입력_오류):
    변수, 값, 증상, 원인, 막는법 = "확률", "list", "TypeError", "lru_cache key 불가", "tuple로"
    탐침 = staticmethod(lambda: 판(2j, 100, [0.3] * 100, 7))


class 확률_numpy배열(입력_오류):
    변수, 값, 증상, 원인, 막는법 = "확률", "numpy 배열", "ValueError", "배열 진릿값 모호", "tuple로"
    탐침 = staticmethod(lambda: 판(2j, 100, np.full(100, 0.3), 7))


class 확률_tuple_기본전략(입력_오류):
    변수, 값, 증상, 원인, 막는법 = "확률", "tuple + 기본 분포전략", "TypeError", "점화식 전략은 수 하나만", "tuple이면 분포_푸리에"
    탐침 = staticmethod(lambda: 판(2j, 100, (0.3,) * 100, 7))


class 기준_float(입력_오류):
    변수, 값, 증상, 원인, 막는법 = "기준", "6.0", "UFuncTypeError", "np.gcd는 정수만", "int(기준)"
    탐침 = staticmethod(lambda: 판(2j, 100, 0.3, 6.0))


class 연산자_실수2000(입력_정상):
    변수, 값 = "연산자", "2000 (실수)"
    탐침, 기대 = staticmethod(lambda: 판(2000.0 + 0j, 100, 0.3, 7)), staticmethod(유한실수)


class 연산자_증가50(입력_정상):
    변수, 값 = "연산자", "+50, 횟수 2000"
    탐침, 기대 = staticmethod(lambda: 판(50 + 0j, 2000, 0.3, 7)), staticmethod(유한실수)


class 연산자_정수(입력_정상):
    변수, 값 = "연산자", "정수 2"
    탐침, 기대 = staticmethod(lambda: 판(2, 100, 0.3, 7)), staticmethod(유한실수)


class 횟수_영(입력_정상):
    변수, 값 = "횟수", "0"
    탐침, 기대 = staticmethod(lambda: 판(2j, 0, 0.3, 7)), staticmethod(lambda v: isinstance(v, H.기각))


class 횟수_float(입력_정상):
    변수, 값 = "횟수", "2000.0"
    탐침, 기대 = staticmethod(lambda: 판(2j, 2000.0, 0.3, 6)), staticmethod(lambda v: v == 기준값)


class 확률_거의1(입력_정상):
    변수, 값 = "확률", "0.9999999999999999 vs 1.0"
    탐침 = staticmethod(lambda: (판(2j, 50, 1.0, 7), 판(2j, 50, 0.9999999999999999, 7)))
    기대 = staticmethod(lambda v: abs(v[0] - v[1]) < 1e-9)


class 기준_음수(입력_정상):
    변수, 값 = "기준", "-6"
    탐침, 기대 = staticmethod(lambda: 판(2j, 2000, 0.3, -6)), staticmethod(lambda v: v == 기준값)


# ═══════════════════════ 필드 ═══════════════════════
class 차수_영(필드_조용):
    변수, 값, 증상, 원인, 막는법 = "차수", "0", "해가 상수 1.0", "(0,0) 파데 = 1", "차수 >= 1"
    탐침, 기대 = staticmethod(lambda: 필드판정("차수", 0)), staticmethod(아님)


class _판정예외구독(H.기각):
    pass


def _던지는구독자(v):
    raise _판정예외구독(7, 100)


class 구독자_판정예외(필드_조용):
    변수, 값, 증상 = "구독자들", "판정예외를 던지는 구독자", "예외 객체가 판정 결과로 반환"
    원인, 막는법 = "except 칸이 판정예외를 잡아 값으로 반환", "결과가 float인지 확인"
    탐침 = staticmethod(lambda: H.골격틀(구독자들=[_던지는구독자]).판정(2j, 100, 0.3, 7))
    기대 = staticmethod(유한실수)


class 차수_음수(필드_오류):
    변수, 값, 증상, 원인, 막는법 = "차수", "-1", "ZeroDivisionError", "음수 차수 파데", "차수 >= 1"
    탐침 = staticmethod(lambda: 필드판정("차수", -1))


class 분포전략_None(필드_오류):
    변수, 값, 증상, 원인, 막는법 = "분포전략", "None", "TypeError", "호출 불가", "callable 검사"
    탐침 = staticmethod(lambda: 필드판정("분포전략", None))


class 구독자_일반예외(필드_오류):
    변수, 값, 증상, 원인, 막는법 = "구독자들", "ZeroDivisionError 구독자", "그대로 전파", "판정예외가 아님", "구독자 쪽에서 처리"
    탐침 = staticmethod(lambda: H.골격틀(구독자들=[lambda v: 1 / 0]).판정(2j, 100, 0.3, 7))


class _제자리수정(H.골격틀):
    def 허용(self, N, 기준):
        N += 0
        return super().허용(N, 기준)


class 허용훅_제자리수정(필드_오류):
    변수, 값, 증상 = "허용 훅", "공유 배열 제자리 수정", "ValueError (read-only)"
    원인, 막는법 = "공유 배열 보호(의도된 동작)", "복사 후 수정"
    탐침 = staticmethod(lambda: _제자리수정().판정(2j, 100, 0.3, 7))


class _짧은마스크(H.골격틀):
    def 허용(self, N, 기준):
        return np.ones(3, bool)


class 허용훅_길이불일치(필드_오류):
    변수, 값, 증상, 원인, 막는법 = "허용 훅", "길이 3 마스크", "ValueError (broadcast)", "모양 불일치", "len(마스크) == len(N)"
    탐침 = staticmethod(lambda: _짧은마스크().판정(2j, 100, 0.3, 7))


class 차수_200(필드_정상):
    변수, 값 = "차수", "200"
    탐침, 기대 = staticmethod(lambda: 필드판정("차수", 200)), staticmethod(유한실수)


class h_영(필드_정상):
    변수, 값 = "h", "0"
    탐침, 기대 = staticmethod(lambda: 필드판정("h", 0.0)), staticmethod(lambda v: v == 1.0)


class h_음수(필드_정상):
    변수, 값 = "h", "-1e-3"
    탐침, 기대 = staticmethod(lambda: 필드판정("h", -1e-3)), staticmethod(유한실수)


# ═══════════════════════ 자원 ═══════════════════════
def _파데캐시증가():
    for i in range(5000):
        H.파데(complex(0, i * 1e-7 + 0.123), 2)
    정보 = H.파데.cache_info()
    return 정보.currsize, 정보.maxsize


class 파데캐시_무한(자원_정상):
    변수, 값, 증상, 결함 = "파데 캐시", "서로 다른 연산자 5000개", "캐시가 계속 늘어남", True
    원인, 막는법, 수정 = "lru_cache(maxsize=None)", "상한 설정", "핵심.py 파데 maxsize=4096"
    탐침 = staticmethod(_파데캐시증가)
    기대 = staticmethod(lambda v: v[1] is not None and v[0] <= v[1])


class 횟수_거대(자원_조용):
    변수, 값, 증상 = "횟수", "10**7", "배열 하나 76MB × 캐시 256개"
    원인, 막는법 = "캐시 상한이 항목 수 기준", "큰 횟수는 캐시 우회 / 바이트 기준 상한"
    탐침 = staticmethod(lambda: H.분포_점화식(10 ** 7, 0.3).nbytes / 2 ** 20)
    기대 = staticmethod(lambda v: v < 10)


def _기각해시():
    a, b = H.서로소아님(6, 10), H.서로소아님(6, 10)
    return a == b, hash(a) == hash(b), len({a, b})


class 기각_해시불일치(자원_정상):
    수정 = "핵심.py 기각.__hash__ = (타입, 기준, 길이)"
    변수, 값, 증상, 결함 = "기각 값", "같은 기각 둘", "== 참, hash 다름 → set에 2개", True
    원인, 막는법 = "__hash__가 객체 주소", "__hash__ = (타입, 기준, 길이)"
    탐침, 기대 = staticmethod(_기각해시), staticmethod(lambda v: v == (True, True, 1))


# ═══════════════════════ 조합 ═══════════════════════
def _적응판정기():
    from 패턴.행동20_상태 import 적응판정기
    return 적응판정기()


def _상태_프로토():
    from 패턴.생성04_프로토타입 import 복제
    return 복제(_적응판정기(), 차수=3)


def _상태_메멘토():
    from 패턴.행동18_메멘토 import 복원, 저장
    d = _적응판정기()
    복원(d, 저장(H.골격틀()))
    return d.차수


class 상태_프로토타입(조합_정상):
    변수, 값, 증상, 결함 = "상태 + 프로토타입", "적응판정기 복제 시 차수 변경", "AttributeError", True
    원인, 막는법, 수정 = "차수 property에 setter 없음", "setter 추가", "패턴/행동20_상태.py 차수.setter"
    탐침, 기대 = staticmethod(_상태_프로토), staticmethod(lambda v: v.차수 == 3)


class 상태_메멘토(조합_정상):
    변수, 값, 증상, 결함 = "상태 + 메멘토", "적응판정기 복원", "AttributeError", True
    원인, 막는법, 수정 = "차수 property에 setter 없음", "setter 추가", "패턴/행동20_상태.py 차수.setter"
    탐침, 기대 = staticmethod(_상태_메멘토), staticmethod(lambda v: v == 2)


def _데코_복제():
    from 패턴.구조09_데코레이터 import 기록한다
    from 패턴.생성04_프로토타입 import 복제
    원 = 기록한다(H.골격틀())
    사본 = 복제(원)
    사본.기록 = []
    사본.판정(2j, 100, 0.3, 7)
    return len(원.기록), len(사본.기록)


class 데코레이터_프로토타입(조합_조용):
    변수, 값, 증상 = "데코레이터 + 프로토타입", "감싼 판정틀 복제", "사본의 요청이 원본 기록에 쌓임"
    원인, 막는법 = "copy가 원본에 묶인 요청 클로저를 복사", "복제 후 데코레이터 다시 씌우기"
    탐침, 기대 = staticmethod(_데코_복제), staticmethod(lambda v: v == (0, 3))


def _프록시_공유():
    from 패턴 import 구조12_프록시 as 프
    프._연결.execute("DELETE FROM 판정")
    거친, 정밀 = H.골격틀(), H.골격틀()
    거친.차수, 정밀.차수 = 1, 4
    a = 프.DB프록시(거친).판정(2j, 2000, 0.3, 6)
    b = 프.DB프록시(정밀).판정(2j, 2000, 0.3, 6)
    return a, b, 정밀.판정(2j, 2000, 0.3, 6)


class 프록시_설정무시(조합_정상):
    수정 = "패턴/구조12_프록시.py key에 (클래스, 차수, h, 분포전략) 포함"
    변수, 값, 증상, 결함 = "프록시 + 다른 설정", "차수 1 / 4 판정틀", "다른 판정틀의 결과를 반환", True
    원인, 막는법 = "DB key에 판정틀 설정 없음, 연결 공유", "key에 (차수, h, 전략) 포함"
    탐침, 기대 = staticmethod(_프록시_공유), staticmethod(lambda v: v[1] == v[2])


def _연쇄_재사용():
    from 패턴.행동13_책임연쇄 import 완화판정기
    d = 완화판정기(완화한도=3)
    return type(d.판정(2j, 10, 1.0, 10)).__name__, type(d.판정(2j, 10, 1.0, 10)).__name__


class 책임연쇄_재사용(조합_정상):
    수정 = "패턴/행동13_책임연쇄.py 판정마다 완화횟수 초기화"
    변수, 값, 증상, 결함 = "책임 연쇄 재사용", "같은 판정기로 두 번", "두 번째 판정 실패", True
    원인, 막는법 = "완화횟수 미초기화", "판정 시작 시 초기화"
    탐침, 기대 = staticmethod(_연쇄_재사용), staticmethod(lambda v: v[0] == v[1])


def _싱글턴_브리지():
    from 패턴.생성05_싱글턴 import 분포저장소
    저장 = 분포저장소()
    저장.표.clear()
    a = H.골격틀(분포전략=저장).판정(2j, 50, 0.3, 7)
    저장.표.clear()
    저장.표[(50, 0.3)] = np.ones(51) / 51                    # 다른 구현이 먼저 채운 값
    c = H.골격틀(분포전략=저장).판정(2j, 50, 0.3, 7)
    저장.표.clear()
    return a, c


class 싱글턴_브리지(조합_정상):
    수정 = "패턴/생성05_싱글턴.py key에 구현 이름 포함"
    변수, 값, 증상, 결함 = "싱글턴 + 브리지", "저장소 key에 구현 정보 없음", "다른 구현의 분포를 그대로 씀", True
    원인, 막는법 = "key = (횟수, 확률)뿐", "key에 구현 이름 포함"
    탐침, 기대 = staticmethod(_싱글턴_브리지), staticmethod(lambda v: v[0] == v[1])


# ═══════════════════════ 스케줄 ═══════════════════════
class _None작업(H.작업):
    def 한단계(self, 환):
        pass


class _v2작업(H.작업):
    def __init__(self):
        self.n = 3

    def 한단계(self, 환):
        self.n -= 1
        return self.n <= 0


class 한단계_None(스케줄_조용):
    변수, 값, 증상 = "한단계 반환", "None (return 누락)", "최대단계까지 돌고 정상 반환"
    원인, 막는법 = "None은 거짓 → 진행", "반환값 ∈ {진행, 대기, 끝}"
    탐침 = staticmethod(lambda: H.스케줄([_None작업()], H.점화식_차례(1), None, 최대단계=10_000))
    기대 = staticmethod(아님)


class 한단계_True(스케줄_조용):
    변수, 값, 증상 = "한단계 반환", "True (v2 관례)", "끝나지 않음"
    원인, 막는법 = "True == 1 == 대기", "v2 작업 섞지 않기"
    탐침 = staticmethod(lambda: H.스케줄([_v2작업()], H.점화식_차례(1), None, 최대단계=10_000))
    기대 = staticmethod(lambda v: v[0] < 10)


class 최대단계_도달(스케줄_조용):
    변수, 값, 증상 = "최대단계", "도달", "미완료가 정상 반환과 구별 안 됨"
    원인, 막는법 = "반환값에 완료 여부 없음", "반환에 남은 작업 수 포함"
    탐침 = staticmethod(lambda: H.스케줄([_None작업()], H.점화식_차례(1), None, 최대단계=100))
    기대 = staticmethod(아님)


def _리액터정렬():
    from 패턴.동시성27_리액터 import 돌리기, 판정사건
    return 돌리기([(5, 판정사건, 0.3), (1, 판정사건, 0.5)]).처리기록


class 리액터_비정렬(스케줄_조용):
    변수, 값, 증상 = "리액터 로그", "도착 단계 비정렬", "앞 사건이 늦으면 뒤 사건도 늦음"
    원인, 막는법 = "커서가 순서대로만 읽음", "로그를 도착 단계로 정렬"
    탐침, 기대 = staticmethod(_리액터정렬), staticmethod(lambda v: v[1][0] == 1)


class 작업수_영(스케줄_오류):
    변수, 값, 증상, 원인, 막는법 = "작업수", "0", "ZeroDivisionError", "1 % 0", "작업수 >= 1"
    탐침 = staticmethod(lambda: H.점화식_차례(0))


# ═══════════════════════ 목록 ═══════════════════════
def 모든_위험():
    결과, 쌓기 = [], [위험]
    while 쌓기:
        c = 쌓기.pop()
        for s in c.__subclasses__():
            쌓기.append(s)
            if not s.추상 and s not in 결과:
                결과.append(s)
    return sorted(결과, key=lambda c: c.경로())


def 찾기(경로):
    for c in 모든_위험():
        if c.경로() == 경로:
            return c
    return None


if __name__ == "__main__":
    for c in 모든_위험():
        print(c.경로())
    print(len(모든_위험()), "개", file=sys.stderr)
