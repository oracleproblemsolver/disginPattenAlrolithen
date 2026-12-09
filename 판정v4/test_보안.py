"""보안 조각 검증 (v4: 핵심.판정틀에 보안 칸이 기본 탑재) → 판정.db 보안검증 (보안/저장소.py 로 저장)

  1. 검문   : 위험 타입 중 입력·설정 구역 29개를 보안판정틀로 다시 실행 → 조용한 오답·raise 0
  2. 경계   : 예외를 던지는 구독자가 결과를 바꾸거나 판정을 멈추지 못함
  3. 생성검사: 조합 222개(+보안 칸) 생성 소스 전부 통과, 주입 공격 소스는 전부 거부되고 훅 경로로 후퇴
  4. 저장소 : 키 형식·테이블 허용 목록·JSON 전용·읽기 전용 연결
  5. 일괄   : 보안 칸을 얹어도 특수화+일괄 결과 = 순차 결과, 일괄 경로도 검문을 거침
  6. 비용   : 보안판정틀의 판정 1회 추가 시간, 정상·거부 경로 raise 수
병렬: 1·3·5 는 프로세스 풀로 나눠 돈다.
실행: python test_보안.py
"""
import itertools
import math
import os
import sqlite3
import statistics
import sys
import time
import warnings
from concurrent.futures import ProcessPoolExecutor

여기 = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, 여기)

import 가속  # noqa: E402
import 위험  # noqa: E402
import 핵심 as H  # noqa: E402
from 보안 import 생성검사, 저장소  # noqa: E402
from 보안.검문 import 검문M, 기준거부, 설정거부, 연산자거부, 입력거부, 확률거부, 횟수거부  # noqa: E402
from 보안.경계 import 경계M  # noqa: E402

# ── 1. 검문: 기대 결과 ('거부', 타입) / ('같음', 정규형 입력) / ('기대',) = 위험 타입의 기대 조건
기대표 = {
    "연산자_증가극점": ("거부", 연산자거부), "연산자_nan": ("거부", 연산자거부), "횟수_음수": ("거부", 횟수거부),
    "확률_음수": ("거부", 확률거부), "확률_nan": ("거부", 확률거부), "확률_길이불일치": ("거부", 확률거부),
    "기준_영": ("거부", 기준거부), "연산자_파데분모근": ("거부", 연산자거부),
    "연산자_numpy배열": ("같음", ([2j, 3j], 100, 0.3, 7)), "횟수_음수_확률1": ("거부", 횟수거부),
    "횟수_float_확률1": ("같음", (2j, 2000, 1.0, 7)), "확률_1초과": ("거부", 확률거부),
    "확률_list": ("같음", (2j, 100, 0.3, 7)), "확률_numpy배열": ("같음", (2j, 100, 0.3, 7)),
    "확률_tuple_기본전략": ("같음", (2j, 100, 0.3, 7)), "기준_float": ("같음", (2j, 100, 0.3, 6)),
    "차수_영": ("거부", 설정거부), "차수_음수": ("거부", 설정거부), "분포전략_None": ("거부", 설정거부),
}


def _보안판(*a, **kw):
    return H.판정틀(**kw).판정(*a)


def _보안필드(이름, 값, 횟수=100):
    d = H.판정틀()
    setattr(d, 이름, 값)
    return d.판정(2j, 횟수, 0.3, 7)


def 검문하나(경로):
    warnings.filterwarnings("ignore")
    위험.판, 위험.필드판정 = _보안판, _보안필드              # 위험 탐침을 보안판정틀로
    c = 위험.찾기(경로)
    기대 = 기대표.get(c.__name__, ("기대",))
    try:
        r = c.탐침()
    except Exception as e:  # noqa: BLE001
        return 경로, {"통과": False, "결과": f"raise {type(e).__name__}", "원래분류": c.분류명}
    if 기대[0] == "거부":
        ok = isinstance(r, 기대[1])
    elif 기대[0] == "같음":
        정답 = H.골격틀().판정(*기대[1])
        ok = isinstance(r, float) and abs(r - 정답) < 1e-12
    else:
        ok = bool(c.기대(r))
    return 경로, {"통과": ok, "결과": repr(r)[:120], "원래분류": c.분류명, "기대": 기대[0]}


# ── 2. 경계
def 경계검사():
    class _판정예외구독(H.기각):
        pass

    def 판정예외구독자(v):
        raise _판정예외구독(1, 1)

    정상값 = H.골격틀().판정(2j, 100, 0.3, 7)
    결과 = {}
    for 이름, 구독자 in (("판정예외", 판정예외구독자), ("일반예외", lambda v: 1 / 0)):
        받음 = []
        d = H.판정틀(구독자들=[구독자, 받음.append])
        r = d.판정(2j, 100, 0.3, 7)
        결과[이름] = {"통과": r == 정상값 and len(d.격리기록) == 1 and 받음 == [정상값],
                    "격리기록": d.격리기록, "결과": r}
    return 결과


# ── 3. 생성검사
def _조합들():
    from test_조합 import 기능
    from 조합 import 믹스인 as V
    목록 = [c for k in (1, 2, 3) for c in itertools.combinations(기능, k)] + [tuple(f for f in 기능 if f != "소수")]
    return [c for c in 목록 if not V.충돌(list(c))]


def 생성하나(기능들):
    from 조합 import 믹스인 as V
    결과 = {}
    for 이름, 기반 in (("골격", H.골격틀), ("보안", H.판정틀)):
        믹스인들 = tuple(V.믹스인[f] for f in 기능들 if f in V.믹스인)
        if 이름 == "골격":                                # 보안 칸 없는 골격 위 조합 (비교용)
            cls = type("조합_" + "_".join(기능들) + "_골격", (H.골격틀,), {k: v for m in reversed(믹스인들)
                                                                     for k, v in vars(m).items() if not k.startswith("__")})
        else:
            cls = type("조합_" + "_".join(기능들), 믹스인들 or (H.판정틀,), {})
        결과[이름] = 생성검사.검사(가속.생성소스(cls))
    return "+".join(기능들), 결과


공격들 = {
    "모듈임포트": "__import__('os').system('id')",
    "파일열기": "open('/etc/passwd')",
    "eval": "eval(N)",
    "클래스탈출": "self.__class__.__bases__",
    "전역접근": "globals()",
    "람다": "(lambda: 0)()",
}


def 공격검사():
    cls = type("공격대상", (H.판정틀,), {})
    원래 = 가속.생성소스(cls)
    결과 = {}
    for 이름, 코드 in 공격들.items():
        변조 = 원래.replace("_np.cos(N * φ)", 코드)
        위반 = 생성검사.검사(변조)
        결과[이름] = {"거부": bool(위반), "위반": 위반[:3]}
    # 특수화 단계에서 실제로 exec 을 막고 훅 경로로 후퇴하는가
    진짜 = 가속.생성소스
    가속.생성소스 = lambda c: 진짜(c).replace("_np.cos(N * φ)", 공격들["모듈임포트"])
    가속._특수캐시.clear()
    대상 = type("후퇴확인", (H.판정틀,), {})
    결과물 = 가속.특수화(대상)
    가속.생성소스 = 진짜
    가속._특수캐시.clear()
    결과["특수화_후퇴"] = {"거부": 결과물 is 대상 and bool(가속.검사기록.get("후퇴확인")),
                       "판정값_정상": 결과물().판정(2j, 2000, 0.3, 6) == H.판정틀().판정(2j, 2000, 0.3, 6)}
    return 결과


# ── 4. 저장소
def 저장소검사(경로):
    db = 저장소.열기(경로)
    거부 = 저장소.저장(db, "보안검증", [("정상.키:1", {"a": 1}), ("x'); DROP TABLE 보안검증;--", 1),
                                       ("nan값", float("nan")), ("객체값", object())])
    테이블거부 = 저장소.저장(db, "sqlite_master", [("a", 1)])
    읽힘 = 저장소.읽기(db, "보안검증", "정상.키:1")
    주입읽기 = 저장소.읽기(db, "보안검증", "' OR '1'='1")
    ro = 저장소.열기(경로, 읽기전용=True)
    try:
        ro.execute("INSERT INTO 보안검증 VALUES ('쓰기시도', '1')")
        ro.commit()
        읽기전용 = False
    except sqlite3.OperationalError:
        읽기전용 = True
    db.execute("DELETE FROM 보안검증 WHERE key = '정상.키:1'")
    db.commit()
    return {"주입키_거부": any("DROP" in str(k) for k, _ in 거부), "nan_거부": any(k == "nan값" for k, _ in 거부),
            "객체_거부": any(k == "객체값" for k, _ in 거부), "테이블_거부": bool(테이블거부),
            "정상_읽기": 읽힘 == {"a": 1}, "주입_읽기_거부": 주입읽기 is None, "읽기전용_쓰기차단": 읽기전용}


# ── 5. 일괄 + 보안
def 일괄하나(기능들):
    warnings.filterwarnings("ignore")
    from test_조합 import 같음, 작업목록
    from 조합 import 믹스인 as V
    섞인작업 = list(작업목록) + [(2j, -1, 0.3, 7), (2j, 100, 1.5, 7), (complex("nan"), 100, 0.3, 7)]
    기준 = V.실행(list(기능들), 섞인작업)
    빠른 = V.실행(list(기능들), 섞인작업, 변환=가속.특수화, 일괄=True)
    거부수 = sum(isinstance(x, 입력거부) for x in 빠른)
    return "+".join(기능들), {"일치": all(같음(a, b) for a, b in zip(기준, 빠른)), "거부수": 거부수}


# ── 6. 비용
def 비용():
    d0, d1 = H.골격틀(), H.판정틀()
    값 = {}
    for 이름, f in (("골격", lambda: d0.판정(2j, 2000, 0.3, 6)), ("보안", lambda: d1.판정(2j, 2000, 0.3, 6)),
                   ("골격_기각", lambda: d0.판정(2j, 10, 1.0, 10)), ("보안_기각", lambda: d1.판정(2j, 10, 1.0, 10)),
                   ("보안_입력거부", lambda: d1.판정(2j, -1, 0.3, 7))):
        r = []
        for _ in range(7):
            t = time.perf_counter()
            for _ in range(2000):
                f()
            r.append((time.perf_counter() - t) / 2000 * 1e6)
        값[이름 + "_us"] = round(statistics.median(r), 2)
    if hasattr(sys, "monitoring"):
        M, n = sys.monitoring, [0]
        M.use_tool_id(5, "세기")
        M.register_callback(5, M.events.RAISE, lambda *a: n.__setitem__(0, n[0] + 1))
        M.set_events(5, M.events.RAISE)
        for _ in range(100):
            d1.판정(2j, 2000, 0.3, 6)
            d1.판정(2j, 10, 1.0, 10)
            d1.판정(2j, -1, 0.3, 7)
            d1.판정(complex("nan"), 100, 0.3, 7)
        M.set_events(5, 0)
        M.free_tool_id(5)
        값["raise_정상·기각·거부_400회"] = n[0]
    return 값


def main():
    입력위험 = [c.경로() for c in 위험.모든_위험() if c.구역명 in ("입력", "필드") and "구독자" not in c.__name__
               and "허용훅" not in c.__name__]
    조합들 = _조합들()
    with ProcessPoolExecutor() as 풀:
        검문결과 = dict(풀.map(검문하나, 입력위험))
        생성결과 = dict(풀.map(생성하나, 조합들, chunksize=8))
        일괄결과 = dict(풀.map(일괄하나, 조합들, chunksize=8))
    경계결과 = 경계검사()
    공격결과 = 공격검사()
    db경로 = os.path.join(여기, "판정.db")
    저장결과 = 저장소검사(db경로)
    비용결과 = 비용()

    거대 = H.판정틀().판정(2j, 10 ** 7, 0.3, 7)                # 자원: 거대 횟수는 분포를 만들기 전에 거부
    검문결과["자원_횟수상한"] = {"통과": isinstance(거대, 횟수거부), "결과": repr(거대)[:120], "원래분류": "조용한오답"}
    행 = [(f"검문.{k}", v) for k, v in 검문결과.items()]
    행 += [(f"경계.{k}", {"통과": v["통과"], "격리기록": v["격리기록"]}) for k, v in 경계결과.items()]
    생성통과 = {k: not v["골격"] and not v["보안"] for k, v in 생성결과.items()}
    행 += [("생성검사.조합", {"통과": all(생성통과.values()), "검사한_소스": 2 * len(생성결과),
                           "위반_소스": [k for k, ok in 생성통과.items() if not ok]})]
    행 += [(f"생성검사.공격.{k}", v) for k, v in 공격결과.items()]
    행 += [("저장소", 저장결과)]
    일괄통과 = all(v["일치"] and v["거부수"] == 3 for v in 일괄결과.values())
    행 += [("일괄.보안칸", {"통과": 일괄통과, "조합수": len(일괄결과),
                         "불일치": [k for k, v in 일괄결과.items() if not v["일치"]]})]
    행 += [("비용", 비용결과)]
    db = 저장소.열기(db경로)
    거부 = 저장소.저장(db, "보안검증", 행, 비우기=True)

    print("1. 검문:", sum(v["통과"] for v in 검문결과.values()), "/", len(검문결과))
    for k, v in 검문결과.items():
        if not v["통과"]:
            print("   실패", k, v)
    print("2. 경계:", {k: v["통과"] for k, v in 경계결과.items()})
    print("3. 생성검사: 조합 소스", 2 * len(생성결과), "개 통과" if all(생성통과.values()) else "개 중 위반 있음",
          "| 공격 거부", sum(v.get("거부", False) for v in 공격결과.values()), "/", len(공격결과))
    print("4. 저장소:", 저장결과)
    print("5. 일괄+보안: 조합", len(일괄결과), "일치" if 일괄통과 else "불일치 있음")
    print("6. 비용:", 비용결과)
    print("저장 거부:", 거부)
    모두 = (all(v["통과"] for v in 검문결과.values()) and all(v["통과"] for v in 경계결과.values())
          and all(생성통과.values()) and all(v.get("거부", False) for v in 공격결과.values())
          and all(저장결과.values()) and 일괄통과 and not 거부 and 비용결과.get("raise_정상·기각·거부_400회", 0) == 0)
    return 모두


if __name__ == "__main__":
    raise SystemExit(0 if main() else 1)
