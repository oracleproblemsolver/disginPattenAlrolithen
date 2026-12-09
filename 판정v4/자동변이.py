"""자동 변이 시험 — 사람이 고른 오류 9개(test_조합오류)를 넘어, 패턴 소스에 기계적으로 오류를 심어 검출률을 잰다

    for 패턴 소스 (조합/믹스인.py, 키트패턴/중앙값.py) 의 각 패턴 클래스:
        for 변이 연산자 × 적용 위치:                  # 한 변이 = 한 곳만 바꾼 소스
            변이 모듈을 파일로 쓰고 가져온다           # 소스를 읽을 수 있어야 형제가림이 실제 코드처럼 본다
            무기준 ← 정의검사 + 키트 검증(사전·사후)  # 원래 구현을 모르고도 잡는가
            기준   ← 원래 구현과 결과·기록 비교      # 원래 구현이 있으면 잡는가 (상한선)
    살아남은 변이는 원래와 결과가 같은지(동치 변이) 따로 본다

변이 연산자
    슈퍼제거    super().멤버(…) 호출문을 지운다                  (협력 깨짐)
    클래스속성  __init__ 의 self.x = 값 을 클래스 몸체로 올린다   (공유 상태)
    초기화제거  self.x = 값 대입문을 지운다                      (판정마다 초기화 누락)
    상수변경    수 상수를 바꾼다 (정수 +1, 실수 ×1.5)            (잘못된 매개변수)
    비교뒤집기  비교 연산자를 반대로 (<↔>=, ==↔!=)              (잘못된 조건)
    산술바꾸기  + ↔ −, * ↔ /, // ↔ %                            (잘못된 식)
결과는 판정.db 의 자동변이 테이블과 자동변이_결과.json 에 남긴다.
"""
import ast
import copy
import importlib.util
import json
import os
import sys
import tempfile
import time

여기 = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, 여기)

import 패턴키트 as K  # noqa: E402
from 보안 import 저장소  # noqa: E402
from 조합 import 믹스인 as V  # noqa: E402
from 키트패턴.중앙값 import 중앙값M  # noqa: E402

원본들 = dict(V.믹스인, 중앙값=중앙값M)
소스들 = {os.path.join(여기, "조합", "믹스인.py"): {c.__name__: f for f, c in V.믹스인.items()},
        os.path.join(여기, "키트패턴", "중앙값.py"): {"중앙값M": "중앙값"}}
# 완화기각R은 완화M의 기각효과 — 완화 패턴의 일부로 변이한다
소스들[os.path.join(여기, "조합", "믹스인.py")]["완화기각R"] = "완화"
작업 = K.기본작업
_반대비교 = {ast.Lt: ast.GtE, ast.GtE: ast.Lt, ast.Gt: ast.LtE, ast.LtE: ast.Gt, ast.Eq: ast.NotEq, ast.NotEq: ast.Eq}
_반대산술 = {ast.Add: ast.Sub, ast.Sub: ast.Add, ast.Mult: ast.Div, ast.Div: ast.Mult, ast.FloorDiv: ast.Mod,
          ast.Mod: ast.FloorDiv}


def _super호출(n):
    return (isinstance(n, ast.Call) and isinstance(n.func, ast.Attribute) and isinstance(n.func.value, ast.Call)
            and isinstance(n.func.value.func, ast.Name) and n.func.value.func.id == "super")


def _self대입(st):
    return (isinstance(st, ast.Assign) and len(st.targets) == 1 and isinstance(st.targets[0], ast.Attribute)
            and isinstance(st.targets[0].value, ast.Name) and st.targets[0].value.id == "self")


def 후보(클래스):
    """(연산자, 노드 경로 설명, 적용 함수) 목록. 적용 함수는 복사된 클래스 노드를 바꾼다."""
    나온 = []
    for mi, m in enumerate(클래스.body):
        if not isinstance(m, ast.FunctionDef) or m.name.startswith("명세_"):   # 명세는 시험 쪽이라 변이하지 않는다
            continue
        for si, st in enumerate(m.body):
            if isinstance(st, ast.Expr) and _super호출(st.value):
                나온.append(("슈퍼제거", f"{m.name}: {ast.unparse(st)}", ("문지움", mi, si)))
            if _self대입(st):
                나온.append(("초기화제거", f"{m.name}: {ast.unparse(st)}", ("문지움", mi, si)))
                if m.name == "__init__":
                    나온.append(("클래스속성", f"{m.name}: {ast.unparse(st)}", ("올림", mi, si)))
        for k, n in enumerate(ast.walk(m)):
            if isinstance(n, ast.Constant) and type(n.value) in (int, float):
                나온.append(("상수변경", f"{m.name}: {n.value!r} (줄 {n.lineno})", ("노드", mi, k)))
            elif isinstance(n, ast.Compare) and type(n.ops[0]) in _반대비교:
                나온.append(("비교뒤집기", f"{m.name}: {ast.unparse(n)}", ("노드", mi, k)))
            elif isinstance(n, ast.BinOp) and type(n.op) in _반대산술:
                나온.append(("산술바꾸기", f"{m.name}: {ast.unparse(n)}", ("노드", mi, k)))
    return 나온


def 적용(클래스, 연산자, 위치):
    c = copy.deepcopy(클래스)
    종류, mi, x = 위치
    m = c.body[mi]
    if 종류 == "문지움":
        m.body[x] = ast.Pass()
    elif 종류 == "올림":
        st = m.body[x]
        m.body[x] = ast.Pass()
        c.body.insert(0, ast.Assign(targets=[ast.Name(st.targets[0].attr, ast.Store())], value=st.value, lineno=0))
    else:
        n = list(ast.walk(m))[x]
        if 연산자 == "상수변경":
            n.value = n.value + 1 if isinstance(n.value, int) else n.value * 1.5
        elif 연산자 == "비교뒤집기":
            n.ops = [_반대비교[type(o)]() for o in n.ops]
        else:
            n.op = _반대산술[type(n.op)]()
    return c


_임시 = tempfile.mkdtemp(prefix="자동변이_")
_번호 = [0]


def 가져오기(트리):
    _번호[0] += 1
    이름 = f"변이_{_번호[0]}"
    경로 = os.path.join(_임시, 이름 + ".py")
    with open(경로, "w", encoding="utf-8") as f:
        f.write(ast.unparse(ast.fix_missing_locations(트리)))
    spec = importlib.util.spec_from_file_location(이름, 경로)
    모듈 = importlib.util.module_from_spec(spec)
    sys.modules[이름] = 모듈
    spec.loader.exec_module(모듈)
    return 모듈


def _돌림(클래스들):
    결과, d = K._실행(클래스들, 작업)
    return 결과, K._근사지문(d)


def 기준비교(이름, 변이클래스):
    """원래 구현과 비교: 단독과 (원래 같이 쓸 수 있던) 짝 조합에서 결과·기록이 다르면 검출"""
    원 = 원본들[이름]
    for Q in [None] + [q for f, q in 원본들.items() if f != 이름]:
        짝 = () if Q is None else (Q,)
        if Q is not None and K.충돌((원, Q)):
            continue
        try:
            a = _돌림((원,) + 짝)
            b = _돌림((변이클래스,) + 짝)
        except Exception as e:                              # noqa: BLE001 — 실행 중 예외도 검출로 센다
            return f"실행 오류 {type(e).__name__}"
        if not K._모두같음(a[0], b[0]):
            return "결과 다름" + ("" if Q is None else f" (+{Q.이름})")
        if a[1] != b[1]:
            return "기록 다름" + ("" if Q is None else f" (+{Q.이름})")
    return None


def 무기준(이름, 변이클래스):
    """(명세를 뺀 키트 검출, 명세까지 포함한 키트 검출) — 각각 사유 또는 None"""
    if 변이클래스.정의문제:
        return ("정의: " + 변이클래스.정의문제[0],) * 2
    짝들 = [q for f, q in 원본들.items() if f != 이름]
    try:
        보고 = K.검증(변이클래스, 짝들=짝들)
    except Exception as e:                                  # noqa: BLE001
        return (f"검증 중 예외 {type(e).__name__}",) * 2
    원보고 = K.검증(원본들[이름], 짝들=짝들) if 이름 not in _원같이 else None
    if 원보고 is not None:
        _원같이[이름] = set(원보고["같이쓸수없음"])
    조합검사 = [x for x in 보고["사후"] if x["검사"] != "명세"]
    명세 = [x for x in 보고["사후"] if x["검사"] == "명세"]
    새충돌 = set(보고["같이쓸수없음"]) - _원같이[이름]       # 새 충돌: 사전 검사가 조합을 거부하게 됨
    if 조합검사:
        a = f"사후 {조합검사[0]['검사']} ({조합검사[0]['조합']})"
    elif 새충돌:
        a = "사전 충돌 " + ", ".join(sorted(새충돌))
    else:
        a = None
    return a, a or (f"명세 {명세[0]['내용'].split(':')[0]}" if 명세 else None)


_원같이 = {}


def main():
    시작 = time.perf_counter()
    줄들 = []
    for 경로, 대상 in 소스들.items():
        트리 = ast.parse(open(경로, encoding="utf-8").read())
        for ci, 노드 in enumerate(트리.body):
            if not (isinstance(노드, ast.ClassDef) and 노드.name in 대상):
                continue
            이름 = 대상[노드.name]
            for 연산자, 설명, 위치 in 후보(노드):
                새트리 = copy.deepcopy(트리)
                새트리.body[ci] = 적용(노드, 연산자, 위치)
                try:
                    모듈 = 가져오기(새트리)
                    변이 = getattr(모듈, "믹스인", {}).get(이름) or getattr(모듈, "중앙값M")
                except Exception as e:                      # noqa: BLE001 — 정의하다 죽는 변이
                    사유 = f"정의 중 예외 {type(e).__name__}"
                    줄들.append({"패턴": 이름, "연산자": 연산자, "위치": 설명, "조합검사": 사유, "무기준": 사유, "기준": 사유})
                    continue
                a, b = 무기준(이름, 변이)
                줄들.append({"패턴": 이름, "연산자": 연산자, "위치": 설명, "조합검사": a, "무기준": b,
                           "기준": 기준비교(이름, 변이)})
    걸림 = lambda 키: sum(x[키] is not None for x in 줄들)  # noqa: E731
    살아남음 = [x for x in 줄들 if x["무기준"] is None]
    요약 = {"변이": len(줄들), "조합검사만_검출": 걸림("조합검사"), "무기준_검출": 걸림("무기준"), "기준_검출": 걸림("기준"),
          "둘다_못잡음(동치 후보)": sum(x["무기준"] is None and x["기준"] is None for x in 줄들),
          "기준만_잡음": [x for x in 살아남음 if x["기준"] is not None],
          "무기준만_잡음": sum(x["무기준"] is not None and x["기준"] is None for x in 줄들),
          "연산자별": {}, "시간_s": round(time.perf_counter() - 시작, 1)}
    for x in 줄들:
        o = 요약["연산자별"].setdefault(x["연산자"], [0, 0, 0, 0])
        o[0] += 1
        o[1] += x["조합검사"] is not None
        o[2] += x["무기준"] is not None
        o[3] += x["기준"] is not None
    with open(os.path.join(여기, "자동변이_결과.json"), "w", encoding="utf-8") as f:
        json.dump({"요약": 요약, "변이들": 줄들}, f, ensure_ascii=False, indent=1)
    db = 저장소.열기(os.path.join(여기, "판정.db"))
    try:
        저장소.저장(db, "자동변이", [(f"{x['패턴']}|{x['연산자']}|{x['위치']}", f"{x['조합검사']} / {x['무기준']} / {x['기준']}")
                                for x in 줄들], 비우기=True)
    finally:
        db.close()
    print(f"변이 {요약['변이']}개 — 키트 조합검사만 {요약['조합검사만_검출']}, 키트+명세 {요약['무기준_검출']}, "
          f"기준 비교 {요약['기준_검출']}, 둘 다 못 잡음 {요약['둘다_못잡음(동치 후보)']}  ({요약['시간_s']} s)")
    print("연산자별 [변이, 조합검사, 키트+명세, 기준]:", 요약["연산자별"])
    for x in 요약["기준만_잡음"]:
        print(f"  키트가 놓침: {x['패턴']} {x['연산자']} {x['위치']} → 기준: {x['기준']}")
    for x in 줄들:
        if x["무기준"] is None and x["기준"] is None:
            print(f"  둘 다 못 잡음: {x['패턴']} {x['연산자']} {x['위치']}")
    구조 = [x for x in 줄들 if x["연산자"] in ("슈퍼제거", "클래스속성", "초기화제거")]
    요약["구조오류_모두_검출"] = all(x["무기준"] is not None for x in 구조)
    print(f"구조 오류(슈퍼제거·클래스속성·초기화제거) {len(구조)}개 키트 검출: {요약['구조오류_모두_검출']} / "
          f"키트+명세 {요약['무기준_검출']}/{요약['변이']}, 기준 비교 {요약['기준_검출']}/{요약['변이']}")
    return 요약


if __name__ == "__main__":
    raise SystemExit(0 if main()["구조오류_모두_검출"] else 1)
