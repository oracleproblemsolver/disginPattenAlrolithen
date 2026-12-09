"""자동 변이 비교 — 사람이 고른 실수(비교실험) 대신, 두 구현의 같은 패턴 11개에 기계적으로 오류를 심는다

    for 구현 in (일반 믹스인, 판정틀):
        for 패턴 11개, 변이 연산자 × 적용 위치:            # 한 변이 = 한 곳만 바꾼 소스
            변이 모듈을 파일로 써서 가져온다
            그 패턴 단독 + 다른 패턴과의 짝(같은 조합 목록)으로 같은 작업을 돌린다
            원래 구현의 결과·관찰 상태와 비교해 나눈다
                드러남        조합거부·칸오류 값, 정의 문제, 관찰실패 기록 — 결과가 '문제 있음'을 스스로 말함
                예외로 중단   예외가 판정 밖으로 나옴
                조용히 틀림   결과나 관찰 상태가 원래와 다른데 아무 신호가 없음
                같음          이 작업으로는 차이가 없음 (동치 변이이거나 작업이 건드리지 않음)
        판정틀은 추가로: 조용히 틀린 변이를 그 패턴의 명세_ 가 잡는가

변이 연산자 (두 구현에 같은 규칙으로)
    상수변경 · 비교뒤집기 · 산술바꾸기 · 반환지움(return x → return None) · 문장지움(대입·호출문 하나)
    이름오타(메서드 이름 끝에 _) · 예외삽입(메서드 첫 줄에 raise) · 클래스로올림(인스턴스 상태를 클래스 몸체로)
결과: 자동변이_결과.json, 판정.db 비교실험 테이블 (key 자동변이.*)
"""
import ast
import copy
import importlib.util
import json
import os
import sys
import tempfile
import warnings

여기 = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, 여기)

import 틀  # noqa: E402
from 비교 import 일반믹스인 as G  # noqa: E402
from 패턴들 import 등록부 as T  # noqa: E402

이름들 = ["켤레평균", "주파수이동", "홀수", "소수", "최빈", "중앙값", "균등분포", "적응차수", "완화", "관찰", "기록"]
틀파일 = {"켤레평균": "구조08_컴포지트", "주파수이동": "구조09_데코레이터", "홀수": "구조11_플라이웨이트",
       "소수": "행동22_템플릿메서드", "최빈": "행동21_전략", "중앙값": "행동21_전략", "균등분포": "행동21_전략",
       "적응차수": "행동20_상태", "완화": "행동13_책임연쇄", "관찰": "행동19_옵저버", "기록": "행동18_메멘토"}
작업 = [(2j, 300, p, k) for p in (0.1, 0.5, 0.9) for k in (6, 7)] + [(2j, 10, 1.0, 10), (1 + 2j, 200, 0.3, 5)]
_반대비교 = {ast.Lt: ast.GtE, ast.GtE: ast.Lt, ast.Gt: ast.LtE, ast.LtE: ast.Gt, ast.Eq: ast.NotEq, ast.NotEq: ast.Eq}
_반대산술 = {ast.Add: ast.Sub, ast.Sub: ast.Add, ast.Mult: ast.Div, ast.Div: ast.Mult, ast.FloorDiv: ast.Mod,
          ast.Mod: ast.FloorDiv}


# ═══ 변이 ═══
def 후보(클래스):
    나온 = []
    for mi, m in enumerate(클래스.body):
        if not isinstance(m, ast.FunctionDef) or m.name.startswith("명세_"):
            continue
        if m.name != "__init__":
            나온.append(("이름오타", f"{m.name}", ("이름", mi, None)))
            나온.append(("예외삽입", f"{m.name}", ("예외", mi, None)))
        for si, st in enumerate(m.body):
            if isinstance(st, (ast.Assign, ast.AugAssign, ast.Expr)) and not (isinstance(st, ast.Expr)
                                                                             and isinstance(st.value, ast.Constant)):
                나온.append(("문장지움", f"{m.name}: {ast.unparse(st)[:50]}", ("문지움", mi, si)))
        for k, n in enumerate(ast.walk(m)):
            if isinstance(n, ast.Return) and n.value is not None:
                나온.append(("반환지움", f"{m.name}: {ast.unparse(n)[:50]}", ("노드", mi, k)))
            elif isinstance(n, ast.Constant) and type(n.value) in (int, float):
                나온.append(("상수변경", f"{m.name}: {n.value!r}", ("노드", mi, k)))
            elif isinstance(n, ast.Compare) and type(n.ops[0]) in _반대비교:
                나온.append(("비교뒤집기", f"{m.name}: {ast.unparse(n)[:50]}", ("노드", mi, k)))
            elif isinstance(n, ast.BinOp) and type(n.op) in _반대산술:
                나온.append(("산술바꾸기", f"{m.name}: {ast.unparse(n)[:50]}", ("노드", mi, k)))
        if m.name == "__init__":                              # 일반 믹스인: self.x = 값 을 클래스 몸체로
            for si, st in enumerate(m.body):
                if (isinstance(st, ast.Assign) and len(st.targets) == 1 and isinstance(st.targets[0], ast.Attribute)
                        and isinstance(st.targets[0].value, ast.Name) and st.targets[0].value.id == "self"):
                    나온.append(("클래스로올림", f"__init__: {ast.unparse(st)[:50]}", ("올림", mi, si)))
    for bi, st in enumerate(클래스.body):                    # 판정틀: 상태 = {"x": 만들기} 를 클래스 몸체의 x = 만들기() 로
        if isinstance(st, ast.Assign) and isinstance(st.targets[0], ast.Name) and st.targets[0].id == "상태" \
                and isinstance(st.value, ast.Dict):
            for ki, k in enumerate(st.value.keys):
                나온.append(("클래스로올림", f"상태: {ast.unparse(k)}", ("상태올림", bi, ki)))
    return 나온


def 적용(클래스, 연산자, 위치):
    c = copy.deepcopy(클래스)
    종류, i, x = 위치
    if 종류 == "이름":
        c.body[i].name += "_"
    elif 종류 == "예외":
        c.body[i].body.insert(0, ast.parse("raise ValueError('변이')").body[0])
    elif 종류 == "문지움":
        c.body[i].body[x] = ast.Pass()
    elif 종류 == "올림":
        st = c.body[i].body[x]
        c.body[i].body[x] = ast.Pass()
        c.body.insert(0, ast.Assign(targets=[ast.Name(st.targets[0].attr, ast.Store())], value=st.value, lineno=0))
    elif 종류 == "상태올림":
        st = c.body[i]
        k, f = st.value.keys.pop(x), st.value.values.pop(x)
        c.body.insert(0, ast.Assign(targets=[ast.Name(k.value, ast.Store())], value=ast.Call(f, [], []), lineno=0))
    else:
        n = list(ast.walk(c.body[i]))[x]
        if 연산자 == "반환지움":
            n.value = ast.Constant(None)
        elif 연산자 == "상수변경":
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


# ═══ 실행과 분류 ═══
def 짝들(x):
    """x 단독 + 판정틀에서 함께 쓸 수 있는 짝 (두 구현에 같은 조합 목록)"""
    return [(x,)] + [(x, y) for y in 이름들 if y != x and not 틀.조합(T[x], T[y]).조합문제]


def 상태(d, 구현, 클래스들):
    if 구현 == "일반":
        return (list(getattr(d, "값들", [])) if hasattr(d, "값들") else None,
                [repr(v) for v in getattr(d, "이력", [])] if hasattr(d, "이력") else None)
    값 = 이력 = None
    for P in 클래스들:
        나 = d.패턴(P)
        if 나 is not None and P.이름 == "관찰":
            값 = list(나.값들)
        if 나 is not None and P.이름 == "기록":
            이력 = [repr(v.결과) for v in 나.이력]
    return 값, 이력


def 돌림(구현, 클래스들):
    """(결과들, 관찰 상태, 신호) — 신호: 드러남 / 예외 / None"""
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        try:
            if 구현 == "일반":
                d = type("변이조합", tuple(클래스들), {})()
            else:
                d = 틀.조합(*클래스들)()
            결과 = [d.판정(*일) for 일 in 작업]
        except Exception as e:                              # noqa: BLE001 — 실험: 예외도 결과로
            return None, None, f"예외 {type(e).__name__}"
    신호 = None
    if 구현 == "틀" and (any(isinstance(r, (틀.조합거부, 틀.칸오류)) for r in 결과) or d.관찰실패):
        신호 = "드러남"
    return [repr(r) for r in 결과], 상태(d, 구현, 클래스들), 신호


def 원래(구현, x, 묶음):
    if 구현 == "일반":
        return 돌림("일반", _일반차례(묶음, G.표준))
    return 돌림("틀", [T[y] for y in 묶음])


def _일반차례(묶음, 표):
    차례 = sorted(묶음, key=lambda y: -T[y].순서)             # 사슬 칸: MRO 앞쪽이 바깥 → 나중에 적용 (뜻 보존과 같은 규칙)
    return [표[y] for y in 차례] + [G.기본판정]


def 분류(구현, x, 변이클래스, 원래들, 모듈=None):
    나온 = []
    for 묶음, 기준 in 원래들:
        if 구현 == "일반":                                  # 변이 모듈의 패턴들끼리 (같은 기본판정을 상속하도록)
            표 = dict(모듈.표준, **{x: 변이클래스})
            r = 돌림("일반", _일반차례(묶음, 표)[:-1] + [모듈.기본판정])
        else:
            r = 돌림("틀", [변이클래스 if y == x else T[y] for y in 묶음])
        나온.append((r, 기준))
    if any(r[2] and r[2].startswith("예외") for r, _ in 나온):
        return "예외로 중단"
    if any(r[2] == "드러남" for r, _ in 나온):
        return "드러남"
    if any((r[0], r[1]) != (기준[0], 기준[1]) for r, 기준 in 나온):
        return "조용히 틀림"
    return "같음"


def 구현변이(구현):
    줄들 = []
    if 구현 == "일반":
        경로들 = {x: os.path.join(여기, "비교", "일반믹스인.py") for x in 이름들}
        클래스이름 = {x: G.표준[x].__name__ for x in 이름들}
    else:
        경로들 = {x: os.path.join(여기, "패턴들", 틀파일[x] + ".py") for x in 이름들}
        클래스이름 = {x: x for x in 이름들}
    for x in 이름들:
        원래들 = [(묶음, 원래(구현, x, 묶음)) for 묶음 in 짝들(x)]
        트리 = ast.parse(open(경로들[x], encoding="utf-8").read())
        ci = next(i for i, n in enumerate(트리.body) if isinstance(n, ast.ClassDef) and n.name == 클래스이름[x])
        for 연산자, 설명, 위치 in 후보(트리.body[ci]):
            새트리 = copy.deepcopy(트리)
            새트리.body[ci] = 적용(트리.body[ci], 연산자, 위치)
            try:
                모듈 = 가져오기(새트리)
                변이 = getattr(모듈, 클래스이름[x])
            except Exception as e:                          # noqa: BLE001 — 정의하다 죽는 변이
                줄들.append({"패턴": x, "연산자": 연산자, "위치": 설명, "분류": f"예외로 중단", "명세": None,
                           "비고": f"정의 중 {type(e).__name__}"})
                continue
            결과 = 분류(구현, x, 변이, 원래들, 모듈)
            명세 = None
            if 구현 == "틀" and 결과 in ("조용히 틀림", "같음"):
                명세 = bool(틀.명세확인(변이)) if not 변이.정의문제 else True
            줄들.append({"패턴": x, "연산자": 연산자, "위치": 설명, "분류": 결과, "명세": 명세})
    return 줄들


def 세기(줄들, 열="분류"):
    나온 = {}
    for x in 줄들:
        o = 나온.setdefault(x["연산자"], {})
        o[x[열]] = o.get(x[열], 0) + 1
    전체 = {}
    for x in 줄들:
        전체[x[열]] = 전체.get(x[열], 0) + 1
    return 나온, 전체


def main():
    일반, 판정 = 구현변이("일반"), 구현변이("틀")
    for 줄 in 판정:                                         # 명세까지 쳤을 때의 분류
        줄["명세포함"] = "드러남(명세)" if 줄["분류"] == "조용히 틀림" and 줄["명세"] else 줄["분류"]
    요약 = {"일반 믹스인": 세기(일반)[1], "판정틀": 세기(판정)[1], "판정틀+명세": 세기(판정, "명세포함")[1],
          "연산자별_일반": 세기(일반)[0], "연산자별_판정틀": 세기(판정)[0]}
    for k in ("일반 믹스인", "판정틀", "판정틀+명세"):
        print(f"{k:10} 변이 {sum(요약[k].values()):3}개  {요약[k]}")
    남은 = [x for x in 판정 if x["명세포함"] == "조용히 틀림"]
    for x in 남은[:12]:
        print(f"  판정틀에서 조용히 틀림: {x['패턴']} {x['연산자']} {x['위치']}")
    with open(os.path.join(여기, "자동변이_결과.json"), "w", encoding="utf-8") as f:
        json.dump({"요약": 요약, "일반": 일반, "판정틀": 판정}, f, ensure_ascii=False, indent=1)
    from 보안 import 저장소
    저장소.기록("비교실험", [("자동변이.요약", 요약), ("자동변이.판정틀_남은", 남은)], 비우기=False)
    return 요약["판정틀"].get("예외로 중단", 0) == 0


if __name__ == "__main__":
    raise SystemExit(0 if main() else 1)
