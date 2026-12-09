"""생성검사 — 조합 시점 코드 생성(가속.특수화)의 보안 조각

가속.py 는 조합마다 4단 형식 판정 함수의 소스를 만들어 exec 한다. exec 은 위험한 호출이므로
생성된 소스가 정해진 모양에서 벗어나지 않았는지 AST로 검사하고, 통과한 경우에만 exec 한다.
검사에 걸리면 raise 하지 않고 특수화를 포기한다(원래 훅 경로로 동작 — 결과는 같고 조금 느릴 뿐).

허용 목록
  · 최상위: 함수 정의 '판정' 하나
  · 이름: 매개변수, 함수 안에서 대입한 지역 변수, 아래 전역 이름
  · 금지: import, global/nonlocal, lambda, 클래스 정의, with, del, 이중 밑줄(__x__) 속성(self.__dict__ 읽기만 허용),
          eval/exec/compile/open/getattr/setattr/__import__ 호출, 문자열 상수(주석 외 텍스트 주입 차단)
"""
import ast

허용_전역 = frozenset({
    "_슬롯", "_일반", "_파데", "_고정구간", "_격자", "_서로소_마스크", "_np", "_판정예외",
    "isinstance", "list", "tuple", "float", "len", "None", "True", "False",
})
금지_호출 = frozenset({"eval", "exec", "compile", "open", "getattr", "setattr", "delattr", "__import__",
                     "globals", "locals", "vars", "breakpoint", "input"})
금지_노드 = (ast.Import, ast.ImportFrom, ast.Global, ast.Nonlocal, ast.Lambda, ast.ClassDef, ast.With,
           ast.AsyncFunctionDef, ast.Delete, ast.Await, ast.Yield, ast.YieldFrom)


def 검사(소스):
    """위반 목록을 반환한다(빈 목록이면 통과). 예외를 던지지 않는다."""
    위반 = []
    try:
        트리 = ast.parse(소스)
    except SyntaxError as e:                      # 생성기 결함 — 통과시키지 않고 사유로 남김
        return [f"구문 오류: {e.msg}"]
    if len(트리.body) != 1 or not isinstance(트리.body[0], ast.FunctionDef) or 트리.body[0].name != "판정":
        return ["최상위는 함수 '판정' 하나여야 함"]
    함수 = 트리.body[0]
    지역 = {a.arg for a in 함수.args.args}
    for n in ast.walk(함수):
        if isinstance(n, ast.Name) and isinstance(n.ctx, ast.Store):
            지역.add(n.id)
        elif isinstance(n, ast.ExceptHandler) and n.name:
            지역.add(n.name)
    for n in ast.walk(함수):
        if isinstance(n, 금지_노드):
            위반.append(f"금지 구문 {type(n).__name__} (줄 {n.lineno})")
        elif isinstance(n, ast.Name) and isinstance(n.ctx, ast.Load) and n.id not in 지역 and n.id not in 허용_전역:
            위반.append(f"허용되지 않은 이름 {n.id} (줄 {n.lineno})")
        elif (isinstance(n, ast.Attribute) and n.attr.startswith("__")
              and not (n.attr == "__dict__" and isinstance(n.value, ast.Name) and n.value.id == "self")):
            위반.append(f"이중 밑줄 속성 {n.attr} (줄 {n.lineno})")
        elif isinstance(n, ast.Call) and isinstance(n.func, ast.Name) and n.func.id in 금지_호출:
            위반.append(f"금지 호출 {n.func.id} (줄 {n.lineno})")
        elif isinstance(n, ast.Constant) and isinstance(n.value, (str, bytes)):
            위반.append(f"문자열 상수 (줄 {n.lineno})")
    if 함수 is not None and any(isinstance(n, ast.FunctionDef) and n is not 함수 for n in ast.walk(함수)):
        위반.append("중첩 함수 정의")
    return 위반
