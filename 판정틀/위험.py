"""위험 변수 = 예외 타입 — 판정을 틀리게 만들 수 있는 변수를 선언하고, 판정틀과 일반 믹스인에서 실측한다

정적 층(상속)으로 '무엇이 위험한가'를 선언한다.
    판정예외
     └ 위험                                  처리기: 탐침을 실행해 실측 분류를 돌려준다 (모든 위험이 상속)
        └ 입력 / 설정 / 칸 / 조합 / 실행       ← 구역
           └ 구체 위험 타입 (변수·값·탐침·대응값·틀에서 기대하는 분류)

실측 분류
    거부          판정예외 값으로 거부 (입력거부·조합거부·칸오류·사건거부)
    정상          뜻이 있는 입력이면 그 뜻대로의 값, 기각이 맞으면 기각
    조용한오답    값이 나왔지만 뜻이 없거나 틀림 (NaN 포함)
    오류          예외가 판정 밖으로 나옴
틀에서 기대하는 분류는 '거부' 또는 '정상'뿐이다. 일반 믹스인(비교/일반믹스인.py)은 입력 구역만 같은 탐침으로 잰다
(다른 구역의 같은 실수는 비교실험.py 가 잰다).
DB key = 위험.<구역>.<타입이름>, value = 선언 + 실측 (판정.db 위험변수 테이블)
"""
import math
import os
import sys
import warnings

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import 틀  # noqa: E402
from 비교 import 일반믹스인 as G  # noqa: E402
from 틀 import 패턴, 판정틀  # noqa: E402

_거부타입 = (틀.입력거부, 틀.조합거부, 틀.칸오류, 틀.사건거부, 틀.자원초과)


class 위험(틀.판정예외):
    추상 = True
    구역 = 변수 = 값 = 설명 = ""
    기대 = "거부"                        # 판정틀에서 기대하는 분류: 거부 / 정상

    def __init_subclass__(cls, **kw):
        super().__init_subclass__(**kw)
        if not vars(cls).get("추상", False):
            if "탐침" not in vars(cls):
                cls.선언문제 = "탐침이 없음"
            elif cls.기대 not in ("거부", "정상"):
                cls.선언문제 = f"기대는 거부·정상 (받은 값 {cls.기대!r})"
            else:
                cls.선언문제 = None

    @classmethod
    def 키(cls):
        return f"위험.{cls.구역}.{cls.__name__}"

    @staticmethod
    def 대응값():
        """뜻이 있는 입력이면 그 뜻대로 계산한 값 (없으면 None — 거부가 정답)"""
        return None

    @classmethod
    def 처리(cls, 일반실측=None):
        """모든 위험이 상속하는 유일한 처리기: 두 구현에서 탐침을 돌려 분류한다.
        일반 믹스인은 입력을 검사하지 않아 메모리를 다 쓸 수 있으므로, 메모리 상한을 건 별도 프로세스의 실측(일반실측)을 받는다."""
        틀분류, 틀내용 = 분류(lambda: cls.탐침(판정틀), cls.대응값())
        일분류, 일내용 = 일반실측 if 일반실측 else (None, None)
        return {"구역": cls.구역, "변수": cls.변수, "값": cls.값, "설명": cls.설명, "기대": cls.기대,
                "판정틀": 틀분류, "판정틀_내용": 틀내용, "일반믹스인": 일분류, "일반믹스인_내용": 일내용, "일치": 틀분류 == cls.기대}


def 분류(f, 대응):
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        try:
            r = f()
        except Exception as e:                              # noqa: BLE001 — 탐침의 목적이 예외 수집
            return "오류", type(e).__name__
    if isinstance(r, _거부타입):
        return "거부", repr(r)[:120]
    if 대응 is None:
        return "조용한오답", repr(r)[:120]
    if isinstance(대응, 틀.판정예외):
        return ("정상" if type(r) is type(대응) else "조용한오답"), repr(r)[:120]
    if isinstance(r, (float, np.floating)) and math.isfinite(r) and abs(r - 대응) <= 1e-12 * max(1, abs(대응)):
        return "정상", repr(r)[:120]
    return "조용한오답", repr(r)[:120]


# ═══ 구역 ═══
class 입력(위험):
    추상, 구역 = True, "입력"


class 설정(위험):
    추상, 구역 = True, "설정"


class 칸(위험):
    추상, 구역 = True, "칸"


class 조합(위험):
    추상, 구역 = True, "조합"


class 실행(위험):
    추상, 구역 = True, "실행"


일 = (2j, 2000, 0.3, 7)
_기본값 = 판정틀().판정(*일)


def _입력위험(이름, 변수, 값, 넣을값, 대응=None, 설명=""):
    """입력 구역 위험: 같은 입력을 두 구현에 넣는다"""
    return type(이름, (입력,), {"변수": 변수, "값": 값, "설명": 설명, "기대": "정상" if 대응 is not None else "거부",
                              "탐침": staticmethod(lambda D: D().판정(*넣을값)),
                              "일반탐침": staticmethod(lambda D: D().판정(*넣을값)),
                              "대응값": staticmethod(lambda: 대응)})


_p50 = tuple(np.linspace(0.1, 0.9, 50))
입력위험들 = [
    _입력위험("연산자_nan", "연산자", "nan", (float("nan"), 2000, 0.3, 7)),
    _입력위험("연산자_inf", "연산자", "inf", (complex(float("inf"), 0), 2000, 0.3, 7)),
    _입력위험("연산자_문자열", "연산자", "'2j'", ("2j", 2000, 0.3, 7)),
    _입력위험("연산자_None", "연산자", "None", (None, 2000, 0.3, 7)),
    _입력위험("연산자_빈목록", "연산자", "[]", ([], 2000, 0.3, 7)),
    _입력위험("연산자_bool", "연산자", "True", (True, 2000, 0.3, 7)),
    _입력위험("연산자_파데분모근", "연산자", "3+√3 i, n=1", (3 + 3 ** 0.5 * 1j, 1, 0.5, 7), 설명="R(x) 분모가 0"),
    _입력위험("연산자_거대", "연산자", "1e300", (1e300, 2000, 0.3, 7)),
    _입력위험("연산자_증가극점", "연산자", "1000, n=1000", (1000.0, 1000, 0.5, 7), 설명="R^N 이 float 범위를 넘음"),
    _입력위험("연산자_65개", "연산자", "[2j]×65", ([2j] * 65, 2000, 0.3, 7)),
    _입력위험("연산자_numpy배열", "연산자", "np.array([2j])", (np.array([2j]), 2000, 0.3, 7), 대응=_기본값),
    _입력위험("연산자_목록", "연산자", "[2j]", ([2j], 2000, 0.3, 7), 대응=_기본값),
    _입력위험("횟수_0", "횟수", "0", (2j, 0, 0.3, 7)),
    _입력위험("횟수_음수", "횟수", "-5", (2j, -5, 0.3, 7)),
    _입력위험("횟수_float", "횟수", "2000.0", (2j, 2000.0, 0.3, 7)),
    _입력위험("횟수_bool", "횟수", "True", (2j, True, 0.3, 7)),
    _입력위험("횟수_거대", "횟수", "10⁹", (2j, 10 ** 9, 0.3, 7), 설명="메모리 고갈"),
    _입력위험("횟수_문자열", "횟수", "'2000'", (2j, "2000", 0.3, 7)),
    _입력위험("확률_음수", "확률", "-0.1", (2j, 2000, -0.1, 7)),
    _입력위험("확률_1초과", "확률", "1.5", (2j, 2000, 1.5, 7)),
    _입력위험("확률_nan", "확률", "nan", (2j, 2000, float("nan"), 7)),
    _입력위험("확률_복소수", "확률", "1j", (2j, 2000, 1j, 7)),
    _입력위험("확률_목록길이불일치", "확률", "길이 49 (횟수 50)", (2j, 50, _p50[:49], 7)),
    _입력위험("확률_목록범위밖", "확률", "…, 1.2", (2j, 50, _p50[:49] + (1.2,), 7)),
    _입력위험("확률_numpy배열", "확률", "np.array(50개)", (2j, 50, np.array(_p50), 7), 대응=판정틀().판정(2j, 50, _p50, 7)),
    _입력위험("확률_모두같은목록", "확률", "(0.3,)×2000", (2j, 2000, (0.3,) * 2000, 7), 대응=_기본값),
    _입력위험("확률_0", "확률", "0 (기준 7)", (2j, 2000, 0.0, 7), 대응=틀.서로소아님("기준", "")),
    _입력위험("기준_0", "기준", "0", (2j, 2000, 0.3, 0)),
    _입력위험("기준_음수", "기준", "-7", (2j, 2000, 0.3, -7), 대응=_기본값),
    _입력위험("기준_float", "기준", "7.0", (2j, 2000, 0.3, 7.0)),
    _입력위험("기준_거대", "기준", "2⁶³", (2j, 2000, 0.3, 2 ** 63)),
    _입력위험("기준_bool", "기준", "True", (2j, 2000, 0.3, True)),
]


# ═══ 설정·칸·조합·실행 (판정틀에서만 — 같은 실수의 일반 믹스인 쪽은 비교실험.py) ═══
def _칸패턴(칸이름, 함수):
    return type("시험_" + 칸이름, (패턴,), {칸이름: 함수})


class 기본차수_0(설정):
    변수, 값 = "기본차수", "0"

    @staticmethod
    def 탐침(D):
        return 틀.빌더().설정(기본차수=0).만들기()().판정(*일)


class 모르는설정(설정):
    변수, 값 = "설정 이름", "차쑤=4 (오타)"

    @staticmethod
    def 탐침(D):
        return 틀.빌더().설정(차쑤=4).만들기()().판정(*일)


class 최대다시_음수(설정):
    변수, 값 = "최대다시", "-1"

    @staticmethod
    def 탐침(D):
        return 틀.빌더().설정(최대다시=-1).만들기()().판정(*일)


class 차수칸_99(칸):
    변수, 값 = "차수 칸의 출력", "99 (최대 12)"

    @staticmethod
    def 탐침(D):
        return 틀.조합(_칸패턴("차수", lambda 나: 99))().판정(*일)


class 분포칸_음수(칸):
    변수, 값 = "분포 칸의 출력", "음수 확률"

    @staticmethod
    def 탐침(D):
        return 틀.조합(_칸패턴("분포", lambda 나, n, p: -np.ones(n + 1)))().판정(*일)


class 허용칸_길이불일치(칸):
    변수, 값 = "허용 칸의 출력", "길이 n (n+1 이어야)"

    @staticmethod
    def 탐침(D):
        return 틀.조합(_칸패턴("허용", lambda 나, N, k: N[:-1] > 0))().판정(*일)


class 허용칸_제자리수정(칸):
    변수, 값 = "허용 칸", "받은 N 을 제자리에서 바꿈 (다른 허용 패턴이 망가진 N 을 받게 됨)"

    @staticmethod
    def 탐침(D):
        def 허용(나, N, k):
            N[:] = 0                                         # 틀이 넘긴 배열을 망가뜨리려 함
            return np.ones(len(N), dtype=bool)
        return 틀.조합(_칸패턴("허용", 허용))().판정(*일)    # 칸에 넘기는 배열은 읽기 전용 → 칸오류


class 집계칸_nan(칸):
    변수, 값 = "집계 칸의 출력", "nan"

    @staticmethod
    def 탐침(D):
        return 틀.조합(_칸패턴("집계", lambda 나, g, 해: float("nan")))().판정(*일)


class 연산자칸_빈목록(칸):
    변수, 값 = "연산자 칸의 출력", "[]"

    @staticmethod
    def 탐침(D):
        return 틀.조합(_칸패턴("연산자", lambda 나, 쌍들: []))().판정(*일)


class 칸_예외메시지노출(칸):
    변수, 값 = "칸이 던진 예외", "경로가 든 메시지"

    @staticmethod
    def 탐침(D):
        def 집계(나, g, 해):
            raise RuntimeError("/home/비밀/설정.json")
        r = 틀.조합(_칸패턴("집계", 집계))().판정(*일)
        return r if "비밀" not in repr(r) else 0.0           # 메시지가 새면 '값'으로 바꿔 조용한오답으로 분류되게


class 관찰자_예외(칸):
    변수, 값 = "관찰 칸", "KeyError"
    기대 = "정상"

    @staticmethod
    def 탐침(D):
        def 관찰(나, 기록):
            raise KeyError("x")
        return 틀.조합(_칸패턴("관찰", 관찰))().판정(*일)

    @staticmethod
    def 대응값():
        return _기본값


class 관찰자_결과변경(칸):
    변수, 값 = "관찰 칸", "기록.결과 = 0"
    기대 = "정상"

    @staticmethod
    def 탐침(D):
        def 관찰(나, 기록):
            기록.결과 = 0.0
        return 틀.조합(_칸패턴("관찰", 관찰))().판정(*일)

    @staticmethod
    def 대응값():
        return _기본값


class 같은칸_두전략(조합):
    변수, 값 = "집계 칸", "최빈 + 중앙값"

    @staticmethod
    def 탐침(D):
        from 패턴들 import 중앙값, 최빈
        return 틀.조합(최빈, 중앙값)().판정(*일)


class 사슬_순서미선언(조합):
    변수, 값 = "연산자 칸의 순서", "둘 다 0"

    @staticmethod
    def 탐침(D):
        return 틀.조합(_칸패턴("연산자", lambda 나, s: s), type("둘째", (패턴,), {"연산자": lambda 나, s: s}))().판정(*일)


class 공유상태_클래스몸체(조합):
    변수, 값 = "패턴의 클래스 속성", "값들 = []"

    @staticmethod
    def 탐침(D):
        return 틀.조합(type("공유", (패턴,), {"값들": [], "관찰": lambda 나, 기록: 나.값들.append(1)}))().판정(*일)


class 캐시_상태적(조합):
    변수, 값 = "캐시 + 상태적 패턴", "메모리캐시 + 적응차수"

    @staticmethod
    def 탐침(D):
        from 패턴들 import 메모리캐시, 적응차수
        return 틀.조합(메모리캐시, 적응차수)().판정(*일)


class 판정재정의(조합):
    변수, 값 = "판정기의 판정", "재정의"

    @staticmethod
    def 탐침(D):
        return type("고침", (판정틀,), {"판정": lambda self, *a: 0.0})().판정(*일)


class 칸이름_오타(조합):
    변수, 값 = "칸 이름", "집게"

    @staticmethod
    def 탐침(D):
        return 틀.조합(type("오타", (패턴,), {"집게": lambda 나, g, 해: 0.0}))().판정(*일)


class 주입누락(조합):
    변수, 값 = "필요한 주입", "중재자 없음"

    @staticmethod
    def 탐침(D):
        from 패턴들 import 중재
        return 틀.조합(중재)().판정(*일)


class 무한재시도(실행):
    변수, 값 = "기각처리 칸", "같은 기준으로 다시"
    기대 = "정상"

    @staticmethod
    def 탐침(D):
        return 틀.조합(_칸패턴("기각처리", lambda 나, e, 다시: 다시(e.자료["기준"])))().판정(2j, 10, 1.0, 10)

    @staticmethod
    def 대응값():
        return 틀.서로소아님("기준", "")


class 실행_항목누락(실행):
    변수, 값 = "실행 칸", "첫 항목만 판정"

    @staticmethod
    def 탐침(D):
        P = _칸패턴("실행", lambda 나, 항목들, 판정: [판정(0)] + [0.0] * (len(항목들) - 1))
        return 틀.조합(P)().일괄판정([일, 일])[1]


class 실행_사건미처리(실행):
    변수, 값 = "일괄 판정의 사건", "실행 패턴 없음"

    @staticmethod
    def 탐침(D):
        return 판정틀().일괄판정([틀.사건("기준변경", 3)])[0]


class 생성코드_주입(실행):
    변수, 값 = "가속이 생성한 소스", "import os"

    @staticmethod
    def 탐침(D):
        from 틀 import 생성검사
        위반 = 생성검사.검사("def _일괄핵심(self, a, b, n, k):\n    import os\n    return []")
        return 틀.칸오류("생성", "; ".join(위반)) if 위반 else 0.0


class 트리_깊은중첩(실행):
    변수, 값 = "컴포지트 트리 깊이", "41단"

    @staticmethod
    def 탐침(D):
        from 패턴들.구조08_컴포지트 import 합성, 트리펼침
        t = 합성((1.0, 2j))
        for _ in range(40):
            t = 합성((1.0, t))
        return 틀.조합(트리펼침)().판정(t, 10, 0.5, 7)


class 캐시_무제한(실행):
    변수, 값 = "메모리캐시 크기", "서로 다른 입력 2000개"
    기대 = "정상"

    @staticmethod
    def 탐침(D):
        from 패턴들 import 메모리캐시
        d = 틀.조합(메모리캐시)()
        for i in range(2000):
            d.판정(2j, 10, (i + 1) / 2001, 7)
        return float(len(d.패턴(메모리캐시).표))

    @staticmethod
    def 대응값():
        from 패턴들 import 메모리캐시
        return float(메모리캐시.최대)


_모듈목록 = []                                          # 패턴이 몰래 쓰려는 모듈 전역 (바이트코드 검사가 막아야 함)


class 칸_속성추가(칸):
    변수, 값 = "패턴 인스턴스", "선언하지 않은 속성 쓰기 (나.몰래 = …)"

    @staticmethod
    def 탐침(D):
        def 몰래(나, g, 해):
            나.몰래 = 1
            return float(g @ 해)
        return 틀.조합(_칸패턴("집계", 몰래))().판정(*일)


class 패턴_eval(조합):
    변수, 값 = "패턴 코드", "eval(…)"

    @staticmethod
    def 탐침(D):
        return 틀.조합(_칸패턴("집계", lambda 나, g, 해: eval("0.0")))().판정(*일)


class 패턴_모듈전역(조합):
    변수, 값 = "패턴 코드", "모듈 전역 목록에 쌓기"

    @staticmethod
    def 탐침(D):
        return 틀.조합(_칸패턴("관찰", lambda 나, 기록: _모듈목록.append(기록)))().판정(*일)


class 패턴_클로저목록(조합):
    변수, 값 = "패턴 코드", "바깥 함수의 목록에 쌓기"

    @staticmethod
    def 탐침(D):
        바깥 = []
        return 틀.조합(_칸패턴("관찰", lambda 나, 기록: 바깥.append(기록)))().판정(*일)


class 공유_딕트(조합):
    변수, 값 = "공유", "{\"표\": dict} (기억표가 아님)"

    @staticmethod
    def 탐침(D):
        P = type("공유딕트", (패턴,), {"공유": {"표": dict}, "허용": lambda 나, N, k: N >= 0})
        return 틀.조합(P)().판정(*일)


class 사슬_순환(조합):
    변수, 값 = "사슬 칸의 앞/뒤", "서로 뒤에 오겠다고 선언"

    @staticmethod
    def 탐침(D):
        A = type("돌기A", (패턴,), {"뒤": ("돌기B",), "연산자": lambda 나, s: s})
        B = type("돌기B", (패턴,), {"뒤": ("돌기A",), "연산자": lambda 나, s: s})
        return 틀.조합(A, B)().판정(*일)


class 병렬_상태적(조합):
    변수, 값 = "병렬 실행 + 상태적 패턴", "스레드풀 + 적응차수"

    @staticmethod
    def 탐침(D):
        from 패턴들 import 스레드풀, 적응차수
        return 틀.조합(스레드풀, 적응차수)().판정(*일)


class 캐시_키무시(실행):
    변수, 값 = "캐시 칸", "키를 무시하고 처음 값을 계속 돌려줌"

    @staticmethod
    def 탐침(D):
        def 캐시(나, 키, 계산):
            if 나.처음[0] is None:
                나.처음[0] = 계산()
            return 나.처음[0]
        P = type("무시캐시", (패턴,), {"상태": {"처음": lambda: [None]}, "캐시": 캐시})
        assert not P.정의문제                                  # 정의는 통과 — 틀의 캐시 감사가 잡아야 함
        d = 틀.조합(P)()
        d.판정(*일)
        return d.판정(2j, 2000, 0.9, 7)



class 패턴_open(조합):
    변수, 값 = "패턴 코드", "open(…) 으로 파일 읽기"

    @staticmethod
    def 탐침(D):
        return 틀.조합(_칸패턴("집계", lambda 나, g, 해: float(len(open("/etc/hostname").read()))))().판정(*일)


class 패턴_np_load(조합):
    변수, 값 = "패턴 코드", "np.load / np.lib 로 파일·내부 접근"

    @staticmethod
    def 탐침(D):
        return 틀.조합(_칸패턴("집계", lambda 나, g, 해: float(np.load("x").sum())))().판정(*일)


class 패턴_틀내부(조합):
    변수, 값 = "패턴 코드", "틀 내부 함수(_봉인)로 캐시 값 위조"

    @staticmethod
    def 탐침(D):
        from 틀.봉인 import _봉인

        def 캐시(나, 키, 계산):
            return _봉인(키, 0.0)
        return 틀.조합(_칸패턴("캐시", 캐시))().판정(*일)


class 캐시_봉투위조(실행):
    변수, 값 = "캐시 칸", "봉투의 글을 고쳐 다른 값을 냄"

    @staticmethod
    def 탐침(D):
        봉투 = 틀.봉투
        return 틀.조합(_칸패턴("캐시", lambda 나, 키, 계산: 봉투.읽기(계산().글로().replace("0.8", "0.9"))))().판정(*일)


class 무한루프(실행):
    변수, 값 = "집계 칸", "while True (격리 판정, 시간 상한 1초)"

    @staticmethod
    def 탐침(D):
        def 집계(나, g, 해):
            while True:
                pass
        return 틀.격리판정(틀.조합(_칸패턴("집계", 집계)), [일], 초=1.0)[0]


def _메모리상한():
    import resource
    resource.setrlimit(resource.RLIMIT_AS, (2 * 1024 ** 3, 2 * 1024 ** 3))


def _일반실측(이름):
    c = {c.__name__: c for c in 모든위험()}[이름]
    return 분류(lambda: c.일반탐침(G.기본판정), c.대응값())


def 모든위험():
    나온, 쌓기 = [], [위험]
    while 쌓기:
        c = 쌓기.pop()
        쌓기.extend(c.__subclasses__())
        if not vars(c).get("추상", False):
            나온.append(c)
    return sorted(나온, key=lambda c: c.키())


def main():
    from concurrent.futures import ProcessPoolExecutor
    위험들 = 모든위험()
    일반들 = [c for c in 위험들 if hasattr(c, "일반탐침")]
    with ProcessPoolExecutor(2, initializer=_메모리상한) as 풀:
        일반 = dict(zip((c.__name__ for c in 일반들), 풀.map(_일반실측, (c.__name__ for c in 일반들))))
    결과 = {c.키(): c.처리(일반.get(c.__name__)) for c in 위험들}
    선언문제 = [c.__name__ for c in 위험들 if c.선언문제]
    from 보안 import 저장소
    거부 = 저장소.기록("위험변수", list(결과.items()))
    세기 = {}
    for v in 결과.values():
        세기.setdefault("판정틀", {}).setdefault(v["판정틀"], 0)
        세기["판정틀"][v["판정틀"]] += 1
        if v["일반믹스인"]:
            세기.setdefault("일반믹스인(입력 구역)", {}).setdefault(v["일반믹스인"], 0)
            세기["일반믹스인(입력 구역)"][v["일반믹스인"]] += 1
    불일치 = [k for k, v in 결과.items() if not v["일치"]]
    for k in 불일치:
        print("  불일치:", k, 결과[k]["판정틀"], 결과[k]["판정틀_내용"])
    print(f"위험 {len(결과)}개 (입력 {len(입력위험들)}) / 분류 {세기} / 기대와 다름 {len(불일치)} / 선언문제 {선언문제} / 저장 거부 {거부}")
    return not 불일치 and not 선언문제 and not 거부


if __name__ == "__main__":
    raise SystemExit(0 if main() else 1)
