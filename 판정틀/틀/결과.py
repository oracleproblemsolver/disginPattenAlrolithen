"""결과 — 판정이 돌려주는 값의 타입. 갈래는 타입이 정한다 (상태 코드·본문·방문 처리는 부모에서 물려받는다)

    float                         통과 (200)
    판정예외                      500  ─ 칸오류        패턴이 칸 계약을 어김 (사유: 칸·패턴·예외 타입 이름만)
     ├ 기각                       200  ─ 서로소아님    기준과 서로소인 길이가 없음
     │  └ 입력거부                422  ─ 연산자거부 · 횟수거부 · 확률거부 · 기준거부 · 사건거부
     ├ 조합거부                   400  패턴 정의·조합·주입이 틀의 규칙을 어김
     ├ 자원초과                   503  격리 판정이 시간·메모리 상한을 넘음
     └ 인증결과                   200  ─ 증명 · 반례(식반례 · 해반례) · 미결    (부수 확인: 인증구간)
"""
from collections import namedtuple


class 판정예외(Exception):
    상태코드 = 500
    판정 = "오류"

    def __init__(self, 항목, 사유, **자료):
        super().__init__(항목, 사유)
        self.항목, self.사유, self.자료 = 항목, 사유, 자료

    def 본문(self):
        return {"판정": self.판정, "종류": type(self).__name__, "항목": self.항목, "사유": self.사유}

    def 복사(self):
        return type(self)(self.항목, self.사유, **dict(self.자료))

    def __reduce__(self):                                  # 프로세스 사이로 옮길 때 자료까지
        return _되살리기, (type(self), self.항목, self.사유, dict(self.자료))

    @classmethod
    def 경로(cls):
        """상속 경로 (예: 판정예외.기각.입력거부.확률거부) — 예외목록 DB의 key"""
        return ".".join(c.__name__ for c in reversed(cls.__mro__) if issubclass(c, 판정예외))

    def __eq__(self, 다른):
        return type(self) is type(다른) and self.args == 다른.args

    def __hash__(self):
        return hash((type(self), self.args))

    def __repr__(self):
        return f"{type(self).__name__}({self.항목}: {self.사유})"

    __str__ = __repr__


class 기각(판정예외):            # 계산은 맞게 끝났지만 답을 낼 수 없음
    상태코드 = 200
    판정 = "기각"


class 서로소아님(기각):
    pass


class 입력거부(기각):
    상태코드 = 422
    판정 = "거부"


class 연산자거부(입력거부):
    pass


class 횟수거부(입력거부):
    pass


class 확률거부(입력거부):
    pass


class 기준거부(입력거부):
    pass


class 사건거부(입력거부):         # 일괄 판정에 사건이 있는데 처리할 실행 패턴이 없음
    pass


class 조합거부(판정예외):
    상태코드 = 400
    판정 = "거부"


class 칸오류(판정예외):
    pass


class 자원초과(판정예외):          # 격리 판정이 시간·메모리 상한을 넘음 (무한 루프·메모리 폭주)
    상태코드 = 503
    판정 = "거부"


class 인증결과(판정예외):          # 부수 확인(인증구간)의 결과 — 구간을 함께 담는다
    상태코드 = 200

    def 본문(self):
        구간 = [x if x == x and abs(x) != float("inf") else None for x in self.자료.get("구간", ())]   # ±∞ → null (JSON)
        return dict(super().본문(), 구간=구간, 층=self.자료.get("층"))


class 증명(인증결과):
    판정 = "증명"


class 반례(인증결과):
    판정 = "반례"


class 식반례(반례):               # 의도한 식(파데 점화식)의 참값이 허용범위 밖
    pass


class 해반례(반례):               # 미분방정식의 해가 허용범위 밖
    pass


class 미결(인증결과):
    판정 = "미결"


def _되살리기(타입, 항목, 사유, 자료):
    return 타입(항목, 사유, **자료)


판정기록 = namedtuple("판정기록", "연산자 횟수 확률 기준 결과")      # 관찰자가 받는 읽기 전용 기록
사건 = namedtuple("사건", "종류 값")                                  # 일괄 판정 중의 바깥 사건 (리액터)


def 방문(결과, 방문자):
    """비지터: 결과 타입의 상속 경로를 따라 가장 가까운 방문_<타입이름> 을 부른다 (실수 → 방문_통과, None → 방문_사건)"""
    if 결과 is None:
        return 방문자.방문_사건(결과)
    if isinstance(결과, float):
        return 방문자.방문_통과(결과)
    for c in type(결과).__mro__:
        f = getattr(방문자, "방문_" + c.__name__, None)
        if f is not None:
            return f(결과)
    return 방문자.방문_기타(결과)


def 모든타입():
    """판정예외 계층 전체 (예외목록 DB용)"""
    나온, 쌓기 = [], [판정예외]
    while 쌓기:
        c = 쌓기.pop()
        나온.append(c)
        쌓기.extend(c.__subclasses__())
    return sorted(set(나온), key=lambda c: c.경로())
