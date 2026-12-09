"""문서틀 — 문서 점수 매기기. 판정틀과 같은 엔진, 다른 칸

    function 점수매기기(문서):
        검문(문서)                       # 입구: 글자열, 길이 상한
        for 토큰:                        # 정규화를 넣는다            ← 정규화(사슬)
            …
        if 거르기:                       # 남길 토큰(구간)을 낳는다    ← 허용(교집합)
            …
        try:
            return 점수                  # 결과는 값                   ← 점수(하나), 관찰(모두)
        except 판정예외:                 # 실패도 값 (남은 토큰 없음 → 기각)

엔진이 그대로 주는 것: 정의 검사(바이트코드·잠금·공유는 기억표), 하나 칸 겹침 거부, 사슬 차례(숫자 + 앞/뒤),
교집합 AND, 관찰 격리, 칸 출력 계약 → 칸오류, 판정 재정의 되돌림, 복제·스냅샷.
"""
import numpy as np

from 틀.결과 import 기각, 입력거부, 조합거부, 칸오류, 판정예외
from 틀.엔진 import 칸틀, 패턴기반

칸들 = {"정규화": ("사슬", ("토큰들",)), "허용": ("교집합", ("토큰들",)), "점수": ("하나", ("토큰들", "허용")),
      "관찰": ("모두", ("기록",))}


class 계약:
    @staticmethod
    def 정규화(v, 틀, *_):
        return tuple(v) if isinstance(v, (list, tuple)) and len(v) <= 틀.최대토큰 \
            and all(isinstance(t, str) and len(t) <= 64 for t in v) else None

    @staticmethod
    def 허용(v, 틀, 토큰들, *_):
        return v if isinstance(v, np.ndarray) and v.dtype == bool and v.shape == (len(토큰들),) else None

    @staticmethod
    def 점수(v, 틀, *_):
        return float(v) if isinstance(v, (int, float, np.floating)) and not isinstance(v, bool) and np.isfinite(v) else None


class 문서패턴(패턴기반):
    _칸표 = 칸들


class 문서틀(칸틀):
    칸표 = 칸들
    패턴기반 = 문서패턴
    계약 = 계약
    틀메서드 = ("점수매기기", "복제", "스냅샷", "복원", "패턴")
    최대글자 = 100_000
    최대토큰 = 20_000

    def _부름(self, 칸, P, *인자):
        return 칸틀._부름(self, 칸, P, *인자, 칸오류=칸오류, 판정예외=판정예외)

    def 점수매기기(self, 문서):
        결과 = self._문제값(조합거부)
        if 결과 is None:
            if not (isinstance(문서, str) and 0 < len(문서) <= self.최대글자):
                결과 = 입력거부("문서", f"1~{self.최대글자} 글자의 글자열이어야 함")
            else:
                try:
                    토큰들 = tuple(문서.split())[:self.최대토큰]
                    for P in type(self)._차례["정규화"]:                 # for 토큰: 정규화를 넣는다
                        토큰들 = self._부름("정규화", P, 토큰들)
                    허용 = np.ones(len(토큰들), dtype=bool)
                    for P in type(self)._차례["허용"]:                   # if 거르기: 남길 토큰을 낳는다
                        허용 = 허용 & self._부름("허용", P, 토큰들)
                    if not 허용.any():
                        raise 기각("토큰", "남은 토큰이 없음")
                    P = self._하나("점수")                               # try: return 점수
                    결과 = self._부름("점수", P, 토큰들, 허용) if P else float(허용.mean())
                except 판정예외 as e:                                   # except: 실패도 값
                    결과 = e
                self._알림("관찰", (문서[:40], 결과))
        return 결과

    def 복원(self, 떠둔):
        return None if self._복원(떠둔) else 조합거부("스냅샷", "이 클래스의 스냅샷이 아님")


# ═══ 문서 패턴들 ═══
class 소문자(문서패턴):
    순서 = 10

    def 정규화(나, 토큰들):
        return tuple(t.lower() for t in 토큰들)

    def 명세_소문자(나):
        """모든 토큰을 소문자로"""
        return 나.정규화(("Ab", "CD")) == ("ab", "cd")


class 구두점제거(문서패턴):
    뒤 = ("소문자",)                                    # 순서 숫자 대신 관계로: 소문자 다음

    def 정규화(나, 토큰들):
        return tuple("".join(c for c in t if c.isalnum()) for t in 토큰들)

    def 명세_구두점(나):
        """글자와 숫자만 남긴다"""
        return 나.정규화(("a,b!", "c.")) == ("ab", "c")


class 불용어(문서패턴):
    def 허용(나, 토큰들):
        return np.array([t not in ("the", "a", "an", "of", "은", "는", "이", "가") for t in 토큰들], dtype=bool)

    def 명세_불용어(나):
        """불용어만 거른다"""
        return list(나.허용(("the", "cat"))) == [False, True]


class 짧은말제외(문서패턴):
    def 허용(나, 토큰들):
        return np.array([len(t) >= 2 for t in 토큰들], dtype=bool)

    def 명세_길이(나):
        """두 글자 미만을 거른다"""
        return list(나.허용(("x", "xy"))) == [False, True]


class 고유비율(문서패턴):
    """남은 토큰 가운데 서로 다른 토큰의 비율"""
    def 점수(나, 토큰들, 허용):
        남은 = [t for t, h in zip(토큰들, 허용) if h]
        return len(set(남은)) / len(남은)

    def 명세_비율(나):
        """[a, a, b] → 2/3"""
        return 나.점수(("a", "a", "b"), np.ones(3, dtype=bool)) == 2 / 3


class 평균길이(문서패턴):
    def 점수(나, 토큰들, 허용):
        return float(np.mean([len(t) for t, h in zip(토큰들, 허용) if h]))

    def 명세_평균(나):
        """남은 토큰 길이의 평균"""
        return 나.점수(("ab", "abcd", "x"), np.array([True, True, False])) == 3.0


class 문서관찰(문서패턴):
    성질 = "투명"
    상태 = {"점수들": list}

    def 관찰(나, 기록):
        나.점수들.append(기록[1])


표준 = (소문자, 구두점제거, 불용어, 짧은말제외, 고유비율, 평균길이, 문서관찰)


def 조합(*패턴들):
    return type("문서판정기_" + "_".join(P.이름 for P in 패턴들), (문서틀,), {"패턴들": tuple(패턴들)})


def 시연():
    import itertools
    글 = "The Cat, the cat; A dog of the house!"
    d = 조합(구두점제거, 소문자, 불용어, 고유비율, 문서관찰)()
    v = d.점수매기기(글)
    assert v == 0.75                                     # 불용어(the·a·of) 뒤 cat cat dog house → 서로 다른 3 / 4
    값들 = {조합(*순)().점수매기기(글) for 순 in itertools.permutations((구두점제거, 소문자, 불용어, 고유비율))}
    assert len(값들) == 1                                 # 적는 순서와 무관
    assert isinstance(조합(고유비율, 평균길이)().점수매기기(글), 조합거부)            # 하나 칸 겹침
    assert isinstance(d.점수매기기(""), 입력거부) and isinstance(조합(짧은말제외)().점수매기기("a b c"), 기각)
    return {"점수": v, "관찰": d.패턴(문서관찰).점수들}
