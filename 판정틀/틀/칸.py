"""칸 — 패턴이 채울 수 있는 자리, 칸마다 합치는 규칙, 패턴의 정의 규칙, 칸 출력 계약

    단계            칸        규칙     여러 패턴이 채우면                         대표 패턴
    입구            입력      사슬     선언한 순서대로 날 입력을 변환               어댑터·인터프리터·팩토리 메서드·컴포지트
                    캐시      하나     한 패턴만. 키는 틀이 만든다(설정 포함)       프록시
    for 미분연산자  연산자    사슬     선언한 순서대로 (가중, z) 목록을 변환        컴포지트·데코레이터
                    차수      하나                                                 상태·추상 팩토리
    if 독립시행     분포      하나                                                 브리지·싱글턴·추상 팩토리·전략
                    허용      교집합   모든 마스크를 AND (기본: 서로소)             인터프리터·플라이웨이트·템플릿 메서드
    try 종속변수    집계      하나                                                 전략·템플릿 메서드
                    관찰      모두     모두에게 읽기 전용 기록, 실패는 격리          옵저버·커맨드·메멘토·중재자
    except          기각처리  사슬     선언한 순서대로, 처음 값을 낸 패턴이 처리     책임 연쇄
    여러 판정       실행      하나     일괄 판정을 어떤 차례로 돌릴지 (결과는 입력 순서)   작업자 풀·생산자-소비자·액터·리액터

보조 칸 (집계를 채운 패턴만): 인증집계(인증구간 — 길이 하나를 고르는 집계가 고른 N)
"""
import math

import numpy as np

from 틀.결과 import 판정예외
from 틀.엔진 import 패턴기반

칸들 = {
    "입력": ("사슬", ("입력",)),
    "캐시": ("하나", ("키", "계산")),
    "연산자": ("사슬", ("쌍들",)),
    "차수": ("하나", ()),
    "분포": ("하나", ("n", "p")),
    "허용": ("교집합", ("N", "기준")),
    "집계": ("하나", ("가중", "해")),
    "관찰": ("모두", ("기록",)),
    "기각처리": ("사슬", ("기각", "다시")),
    "실행": ("하나", ("항목들", "판정")),
}
보조칸 = {"인증집계": ("집계", ("가중",))}


class 패턴(패턴기반):
    """판정틀의 패턴. 칸 이름의 메서드를 정의하면 그 칸을 채운다. 첫 인자는 패턴 자신('나').

    순서·앞·뒤  사슬 칸에서의 차례 (숫자, 또는 '이 패턴 뒤에/앞에' 관계). 차례가 하나로 정해지지 않으면 조합 거부
    상태        {이름: 만드는 함수} — 판정기마다(상태범위 '세션') 또는 판정마다('판정') 틀이 새로 만든다.
                선언하지 않은 속성은 쓸 수 없다 (잠금)
    성질        값 / 투명(결과를 바꾸지 않음) / 상태적(앞 판정이 뒤 판정을 바꿈)
    필요        판정기를 만들 때 주입받아야 할 것의 이름 (예: ("중재자",))
    공유        {이름: 기억표를 만드는 함수} — 프로세스에 하나 (싱글턴·플라이웨이트). 기억표만 허용
    병렬        실행 칸 패턴이 실제 스레드로 판정을 돌리는가 (틀이 안전 조건을 강제한다)
    명세_무엇   패턴의 의도 (지키면 True) — 틀.명세확인(패턴) 이 돌린다
    """
    _칸표 = 칸들
    _보조칸 = 보조칸


# ═══ 칸 출력 계약: 칸이 낸 값이 다음 단계로 가도 되는가. 어기면 None ═══
def 실수(v):
    return isinstance(v, (int, float, np.integer, np.floating)) and not isinstance(v, (bool, np.bool_))


def 수(v):
    return 실수(v) or isinstance(v, (complex, np.complexfloating))


def 유한(v):
    z = complex(v)
    return math.isfinite(z.real) and math.isfinite(z.imag)


def 정수(v):
    return isinstance(v, (int, np.integer)) and not isinstance(v, (bool, np.bool_))


def 결과값(v):
    return isinstance(v, 판정예외) or (isinstance(v, float) and math.isfinite(v))


class 계약:
    @staticmethod
    def 입력(v, 틀, *_):
        return v if isinstance(v, tuple) and len(v) == 4 else None

    @staticmethod
    def 캐시(v, 틀, *_):
        from 틀.봉인 import 봉투
        return v if isinstance(v, 봉투) else None             # 틀이 봉인한 봉투만 (여는 것은 틀이)

    @staticmethod
    def 연산자(v, 틀, *_):
        if not isinstance(v, (list, tuple)) or not 0 < len(v) <= 4 * 틀.최대연산자:
            return None
        나온 = []
        for 쌍 in v:
            if not (isinstance(쌍, tuple) and len(쌍) == 2 and 실수(쌍[0]) and 수(쌍[1]) and 유한(쌍[0]) and 유한(쌍[1])):
                return None
            나온.append((float(쌍[0]), complex(쌍[1])))
        return 나온

    @staticmethod
    def 차수(v, 틀, *_):
        return int(v) if 정수(v) and 1 <= v <= 틀.최대차수 else None

    @staticmethod
    def 분포(v, 틀, n, *_):
        a = np.asarray(v, dtype=float) if isinstance(v, (list, tuple, np.ndarray)) else None
        if a is None or a.shape != (n + 1,) or not np.all(np.isfinite(a)) or np.any(a < 0) or a.sum() <= 0:
            return None
        return a                                           # 정규화는 종속변수가 허용 마스크를 곱한 뒤 한 번만

    @staticmethod
    def 허용(v, 틀, N, *_):
        if not (isinstance(v, np.ndarray) and v.dtype == bool and v.shape == N.shape):
            return None
        return v

    @staticmethod
    def 집계(v, 틀, *_):
        return float(v) if 실수(v) and math.isfinite(v) else None

    @staticmethod
    def 인증집계(v, 틀, 가중, *_):
        return int(v) if 정수(v) and 0 <= v < len(가중) else None

    @staticmethod
    def 기각처리(v, 틀, *_):
        return v if v is None or 결과값(v) else 계약                     # 계약 자체를 '위반' 표지로

    @staticmethod
    def 실행(v, 틀, 항목들, *_):
        if not (isinstance(v, list) and len(v) == len(항목들)):
            return None
        return v if all(결과값(x) or x is None for x in v) else None
