"""패턴키트 — 판정틀 위에 새 디자인 패턴을 안전하게 '구현'하는 토대

판별(조합이 틀렸는가)을 넘어, 패턴을 만드는 쪽에 같은 규칙을 걸어 둔다. 패턴은 네 단계로 만든다.

    1 선언    칸(판정틀의 어느 자리를 바꾸나), 성질(값을 바꾸나·판정 사이 상태를 갖나), 협력(super로 이어야 하는 멤버)
    2 정의    class 내패턴M(패턴M): …  → 정의하는 순간 정의검사가 돈다 (raise 없음, cls.정의문제에 남김)
                · 선언 누락: 판정틀의 멤버를 재정의했는데 그 멤버의 칸을 선언하지 않음
                · 협력 깨짐: 협력 멤버(__init__, 판정, 기반이 지정한 멤버)를 재정의하면서 super()로 잇지 않음
                · 공유 상태: 클래스 몸체의 가변 값 (공유_허용으로 일부러 나눠 쓰는 것만 허용)
                · 알 수 없는 칸·성질
    3 등록    @패턴("이름")  → 정의문제가 없으면 등록부에 넣고, 있으면 cls.등록거부에 사유를 남긴다
    4 검증    검증(내패턴M)  → 등록된 다른 패턴과 짝지어 사전·사후 검사를 한 번에 돌린 보고서
                사전  충돌: 같은 칸(협력형 칸 제외) 또는 형제가림
                사후  기준 구현 없이 돌리는 검사 — 결과가 '어떠해야 하는지'를 선언(성질)에서 끌어낸다
                      재현      같은 작업을 두 번 돌리면 같다
                      순서 불변 충돌하지 않는 짝은 상속 순서를 바꿔도 결과와 기록이 같다
                      세션 독립 상태적이 아닌 조합은 세션 중간의 판정이 새 인스턴스의 판정과 같다
                      입구 계약 검문을 통과하는 여러 모양의 입력·거부해야 할 입력에도 raise 없이 값(실수·판정예외)
                      가속 일치 일괄 경로(일괄집계·생성 코드)가 순차 판정과 결과·기록이 같다
                      투명성    투명한 패턴은 빼도 결과가 같다
                      격리      앞 요청이 다음 요청의 초기 상태를 바꾸지 않는다 (조합/격리.py)
                      인증      계산값이 의도한 식의 참값과 맞다 (인증구간.py, 인증할 수 있을 때)
                명세  패턴이 스스로 약속한 의도 — `def 명세_무엇(self)` 메서드 (독스트링 = 설명, 지키면 True)
                      조합 성질(위 사후 검사)은 기준 없이 볼 수 있지만, 패턴 하나의 의도(홀수만 허용, 반으로 완화…)는
                      선언에서 끌어낼 수 없다. 명세_가 없으면 값을 바꾸는 패턴에 경고를 남긴다.

성질
    투명    값을 바꾸지 않는다 (관찰·기록·녹화처럼 보기만 하는 패턴)
    무상태  값을 바꾸지만 판정 사이에 상태를 남기지 않는다 (최빈·해석·합성·완화…)
    상태적  판정 결과가 다음 판정에 영향을 주도록 의도했다 (상태)

새 패턴의 뼈대는 `python 새패턴.py 이름 --칸 집계 --성질 무상태`로 만든다.
"""
import math
import re
from collections import deque

import numpy as np

import 핵심 as H
from 조합 import 격리, 형제가림

# ═══ 선언의 어휘 ═══
칸표 = {                                                   # 칸 → 그 칸에 속하는 판정틀 멤버
    "연산자열": {"연산자열", "연산자모양"}, "점화식": {"점화식효과"}, "차수": {"차수"}, "걸음": {"h"},
    "독립시행": {"독립시행"}, "시행": {"시행효과"}, "종속변수": {"종속변수"}, "허용": {"허용"}, "해": {"해"},
    "집계": {"집계", "일괄집계", "인증집계"}, "통지": {"통지효과"}, "구독자": set(), "요청": {"요청", "효과기록"},
    "기각": {"기각효과"}, "예외처리": {"예외처리"}, "검문": {"검문", "최대지수", "최대차수", "최대횟수"},
}
협력형칸 = {"요청", "구독자"}                              # 여럿이 함께 바꿔도 되는 칸 (super로 잇는 것이 전제)
성질들 = ("투명", "무상태", "상태적")
메타 = {"칸", "성질", "협력", "정의문제", "이름", "등록거부", "공유_허용", "격리_제외"}
_기본 = tuple(H.판정틀.__mro__)
_기본멤버 = {k for c in _기본 if c is not object for k in vars(c) if not k.startswith("__")}
_칸역 = {m: 칸 for 칸, ms in 칸표.items() for m in ms}
_가변 = (list, dict, set, bytearray, deque)


# ═══ 2 정의 ═══
def 정의검사(cls):
    """패턴 클래스 하나의 선언과 실제 정의가 맞는가. 반환: 문제 문장 목록 (빈 목록이면 통과)"""
    문제 = []
    for 칸 in cls.칸:
        if 칸 not in 칸표:
            문제.append(f"알 수 없는 칸 '{칸}' (쓸 수 있는 칸: {', '.join(칸표)})")
    if cls.성질 not in 성질들:
        문제.append(f"알 수 없는 성질 '{cls.성질}' (투명·무상태·상태적)")
    덮음 = set().union(*(칸표.get(칸, set()) for 칸 in cls.칸))
    협력멤버 = set().union(*(vars(c).get("협력", ()) for c in cls.__mro__))
    허용 = set(vars(cls).get("공유_허용", ()))
    for k, v in vars(cls).items():
        if k in 메타 or (k.startswith("__") and k not in 협력멤버):
            continue
        f = 형제가림._함수(v)
        의도 = f is not None and getattr(f, "의도된_재정의", False)
        if k in 협력멤버:
            위에도있음 = any(k in vars(c) for c in cls.__mro__[1:])     # 처음 만드는 클래스는 이을 super가 없다
            if 위에도있음 and f is not None and not 의도 and not 형제가림._super로_잇는가(f, k):
                문제.append(f"협력 깨짐: '{k}'는 협력 멤버인데 super().{k}(…)로 잇지 않음")
            continue
        if k in _기본멤버 and k not in 덮음 and not 의도:
            문제.append(f"선언 누락: '{k}'를 재정의했는데 칸 '{_칸역.get(k, '?')}'을(를) 선언하지 않음")
        if isinstance(v, _가변) and k not in 허용:
            문제.append(f"공유 상태: '{k}'는 클래스 몸체의 가변 값이라 모든 인스턴스가 나눠 씀 (일부러면 공유_허용에 적기)")
    return 문제


class 패턴M(H.판정틀):
    """모든 패턴의 기반. 실행 동작은 판정틀 그대로이고, 정의하는 순간 정의검사를 남긴다."""
    칸 = ()
    성질 = "무상태"
    협력 = ("__init__", "판정")
    정의문제 = ()

    def __init_subclass__(cls, **kw):
        super().__init_subclass__(**kw)
        cls.정의문제 = tuple(정의검사(cls))


# ═══ 3 등록 ═══
등록부 = {}


def 패턴(이름):
    """@패턴("이름") — 정의문제가 없으면 등록, 있으면 등록거부에 사유를 남긴다 (raise 없음)"""
    def 붙이기(cls):
        cls.이름 = 이름
        if cls.정의문제:
            cls.등록거부 = f"{이름}: " + " / ".join(cls.정의문제)
        elif 이름 in 등록부 and 등록부[이름] is not cls:
            cls.등록거부 = f"{이름}: 같은 이름이 이미 등록됨 ({등록부[이름].__qualname__})"
        else:
            cls.등록거부 = None
            등록부[이름] = cls
        return cls
    return 붙이기


# ═══ 4 검증 ═══
기본작업 = [(2j, 10, 1.0, 10) if i % 20 == 19 else (2j, 2000, ([0.1 * k for k in range(1, 10)] + [0.95])[i % 10],
                                                    6 if i % 2 else 7) for i in range(60)]


# 입구 계약: 검문을 통과하는 모양(수 목록·시행별 확률·배열)과 검문이 거부해야 하는 값을 섞은 고정 입력.
# 패턴의 칸은 검사된 입력만 받지만, '수 하나'만 가정하는 칸(목록을 못 받는 연산자열 등)은 여기서 드러난다.
이상입력 = [([1j, 2j], 100, 0.5, 7), ((0.5 + 1j, -1 + 0j), 10, (0.5,) * 10, 3), (np.array([1j, 0.5]), 10, 0.5, 7),
         (2j, 10, [0.25] * 10, 7), (2j, 0, 0.5, 7), (2j, 1, 1.0, 1), (2j, 10, 0.5, -6), (2j, 2000.0, 0.5, 7.0),
         ([], 10, 0.5, 7), ("2j", 10, 0.5, 7), (None, 10, 0.5, 7), (2j, 10, 1j, 7), (2j, -1, 0.5, 7),
         (1e300, 10, 0.5, 7), (2j, 10, 0.5, 2 ** 63), (2j, 10, float("nan"), 7), ([2j, "x"], 10, 0.5, 7),
         (2j, 10, ["x"] * 10, 7), (2j, True, 0.5, 7), (float("inf"), 10, 0.5, 7)]


def _같음(a, b):
    if isinstance(a, float) and isinstance(b, float):
        return (math.isnan(a) and math.isnan(b)) or abs(a - b) <= 1e-9 * max(1.0, abs(a))
    if isinstance(a, float) or isinstance(b, float):
        return False
    return (type(a).__name__, getattr(a, "기준", None), getattr(a, "길이", None)) == \
           (type(b).__name__, getattr(b, "기준", None), getattr(b, "길이", None))


def _모두같음(xs, ys):
    return len(xs) == len(ys) and all(_같음(a, b) for a, b in zip(xs, ys))


def 충돌(클래스들):
    """같이 쓸 수 없는 사유 (없으면 None): 같은 칸(협력형 제외) 또는 형제가림"""
    본 = {}
    for c in 클래스들:
        for 칸 in c.칸:
            if 칸 in 협력형칸:
                continue
            if 칸 in 본:
                return f"{본[칸]}·{getattr(c, '이름', c.__name__)} → '{칸}' 칸"
            본[칸] = getattr(c, "이름", c.__name__)
    문제 = 형제가림.검사(type("충돌검사", tuple(클래스들), {}), _기본, 무시=메타)
    if 문제:
        종류, 이름, 이긴, 가려진 = 문제[0]
        return f"{이긴} → '{이름}' {'가림' if 종류 == '가림' else '공유 상태'}"
    return None


def _실행(클래스들, 작업들):
    d = type("검증_" + "_".join(c.__name__ for c in 클래스들), tuple(클래스들), {})()
    return [d.판정(*일) for 일 in 작업들], d


def _기록지문(d):
    """인스턴스 속성의 가변 값 지문. 상속 순서마다 이름이 다른 조합 클래스 이름은 지우고,
    함수만 담긴 목록(구독자 목록)은 등록 순서가 상속 순서를 따르므로 순서 없이 비교한다."""
    이름 = type(d).__name__
    본 = {}
    for k, v in vars(d).items():
        if isinstance(v, _가변):
            if v and isinstance(v, (list, deque)) and all(callable(x) for x in v):
                본[k] = repr(sorted(격리._표기(x).replace(이름, "조합") for x in v))
            else:
                본[k] = 격리._표기(v).replace(이름, "조합")
    return 본


_실수 = re.compile(r"-?\d+\.\d+(?:e[-+]?\d+)?")


def _근사지문(d):
    """기록 지문의 실수를 9자리로 맞춘다 (일괄 경로는 행렬 곱이라 마지막 자리 반올림이 순차와 다를 수 있다)"""
    return {k: _실수.sub(lambda m: format(float(m.group()), ".9g"), v) for k, v in _기록지문(d).items()}


def 검증(패턴클래스, 짝들=None, 작업들=None):
    """등록된 다른 패턴(또는 짝들)과 짝지어 사전·사후 검사를 돌린 보고서. 통과 = 정의문제·사후 문제가 없음.
    충돌하는 짝은 '같이 쓸 수 없음'으로 보고만 한다 (그 짝을 조합하면 사전 검사가 거부하므로)."""
    import 가속
    import 인증구간 as C
    작업들 = 작업들 or 기본작업
    짝들 = [q for q in (짝들 if 짝들 is not None else 등록부.values()) if q is not 패턴클래스]
    P = 패턴클래스
    보고 = {"이름": getattr(P, "이름", P.__name__), "정의": list(P.정의문제), "같이쓸수없음": {}, "사후": [], "경고": []}

    def 사후(종류, 조합, 내용):
        보고["사후"].append({"검사": 종류, "조합": "+".join(getattr(c, "이름", c.__name__) for c in 조합), "내용": 내용})

    조합들 = [(P,)]
    for Q in 짝들:
        사유 = 충돌((P, Q))
        if 사유:
            보고["같이쓸수없음"][getattr(Q, "이름", Q.__name__)] = 사유
        else:
            조합들.append((P, Q))
    for 조합 in 조합들:
        결과, d = _실행(조합, 작업들)
        if not _모두같음(결과, _실행(조합, 작업들)[0]):
            사후("재현", 조합, "같은 작업을 두 번 돌린 결과가 다름")
        if len(조합) == 2:
            반대, d2 = _실행(조합[::-1], 작업들)
            if not _모두같음(결과, 반대) or _기록지문(d) != _기록지문(d2):
                사후("순서 불변", 조합, "상속 순서를 바꾸면 결과나 기록이 달라짐 (한쪽이 조용히 가려짐)")
        if all(c.성질 != "상태적" for c in 조합):
            for i in range(0, len(작업들), 7):
                if not _같음(결과[i], _실행(조합, [작업들[i]])[0][0]):
                    사후("세션 독립", 조합, f"{i}번째 판정이 새 인스턴스의 판정과 다름 (판정 사이에 상태가 남음)")
                    break
        d가속 = 가속.특수화(type("가속_" + P.__name__, 조합, {}))()
        일괄 = 가속.일괄판정(d가속, 작업들)
        if 일괄 is not None and (not _모두같음(결과, 일괄) or _근사지문(d) != _근사지문(d가속)):
            사후("가속 일치", 조합, "일괄 경로(일괄집계·생성 코드)의 결과나 기록이 순차 판정과 다름")
        d계약 = type("계약_" + P.__name__, 조합, {})()
        for 일 in 이상입력:
            try:
                r = d계약.판정(*일)
            except Exception as e:                              # noqa: BLE001 — 계약 위반을 보고로
                사후("입구 계약", 조합, f"{일!r:.60} → raise {type(e).__name__}: {e}"[:160])
                break
            if not isinstance(r, (float, H.판정예외)):
                사후("입구 계약", 조합, f"{일!r:.60} → 결과 타입 {type(r).__name__}")
                break
        for 투명 in [c for c in 조합 if c.성질 == "투명"]:
            나머지 = tuple(c for c in 조합 if c is not 투명) or (H.판정틀,)
            if not _모두같음(결과, _실행(나머지, 작업들)[0]):
                사후("투명성", 조합, f"투명하다고 선언한 '{getattr(투명, '이름', 투명.__name__)}'를 빼면 결과가 달라짐")
        새음 = 격리.격리검사(type("격리_" + P.__name__, 조합, {}), 작업들[:20])
        if 새음:
            사후("격리", 조합, f"앞 요청이 다음 요청의 초기 상태를 바꿈: {새음}")
        인증 = type("인증_" + P.__name__, (C.인증구간M,) + 조합, {"층들": ("식",)})
        보통, i인증 = type("보통_" + P.__name__, 조합, {})(), 인증()
        for i, 일 in enumerate(작업들):
            v = 보통.판정(*일)
            i인증.허용범위 = ((v - 1e-9 * max(1.0, abs(v)), v + 1e-9 * max(1.0, abs(v)))
                          if i % 15 == 0 and isinstance(v, float) else None)
            r = i인증.판정(*일)
            if isinstance(r, C.식반례):
                사후("인증", 조합, f"{i}번째 계산값 {v!r}이 의도한 식의 참값 구간 {r.구간} 밖")
                break
    명세들 = sorted(k for k in dir(P) if k.startswith("명세_") and callable(getattr(P, k)))
    for k in 명세들:
        try:
            맞음 = getattr(P(), k)() is True
        except Exception as e:                                  # noqa: BLE001 — 명세 중 예외도 위반으로 보고
            맞음, k = False, f"{k} (예외 {type(e).__name__})"
        if not 맞음:
            사후("명세", (P,), f"{k}: {(getattr(P, k.split(' ')[0]).__doc__ or '').strip()}")
    if not 명세들 and P.성질 != "투명":
        보고["경고"].append("명세 없음: 값을 바꾸는 패턴의 의도(무엇을 바꾸려 했나)는 명세_ 메서드 없이는 확인되지 않음")
    보고["통과"] = not 보고["정의"] and not 보고["사후"]
    return 보고


def 보고서글(보고):
    줄 = [f"[{'통과' if 보고['통과'] else '문제'}] 패턴 '{보고['이름']}'"]
    줄 += [f"  정의  {m}" for m in 보고["정의"]]
    줄 += [f"  같이 쓸 수 없음  {k}: {v}" for k, v in 보고["같이쓸수없음"].items()]
    줄 += [f"  사후  {x['검사']} · {x['조합']}: {x['내용']}" for x in 보고["사후"]]
    줄 += [f"  경고  {m}" for m in 보고.get("경고", [])]
    return "\n".join(줄)

