"""try/except 목록을 DB key → value로 저장한다.

두 종류의 행을 `판정.db`의 `예외목록` 테이블에 넣는다.
  1) 예외 타입   key = 상속 경로 (예: 판정예외.기각.서로소아님, 위험.오류.입력.확률_1초과)
                 value = 종류, 추상 여부, 처리기(상속 출처), 상속됨, 처리기 소스 위치, 모듈
  2) try 문     key = try.<파일>:<줄>
                 value = 잡는 예외 타입, 역할, 상속으로 재사용되는 범위

각 구체 예외 타입은 병렬로 검사한다: 처리기가 실제로 해석되는가, 경로가 겹치지 않는가.
실행: python test_예외목록.py
"""
import ast
import glob
import importlib
import inspect
import json
import os
import pkgutil
import sqlite3
import sys
from concurrent.futures import ProcessPoolExecutor

여기 = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, 여기)


def 전부_불러오기():
    import 가속  # noqa: F401
    import 위험  # noqa: F401
    import 골격  # noqa: F401
    import 구간판정  # noqa: F401
    import 합의  # noqa: F401
    import 보안.검문  # noqa: F401
    import 보안.경계  # noqa: F401
    import 백엔드.컨트롤러  # noqa: F401
    import 백엔드.서버  # noqa: F401
    import 패턴
    from 조합 import 믹스인  # noqa: F401
    for m in pkgutil.iter_modules(패턴.__path__):
        importlib.import_module("패턴." + m.name)
    import 핵심
    return 핵심


def 모든_타입():
    H = 전부_불러오기()
    결과, 쌓기 = [], [H.판정예외]
    while 쌓기:
        c = 쌓기.pop()
        if c not in 결과:
            결과.append(c)
            쌓기.extend(c.__subclasses__())
    return 결과


def 타입정보(c):
    H = sys.modules["핵심"]
    출처 = next(k for k in c.__mro__ if "처리" in k.__dict__)
    함수 = 출처.__dict__["처리"]
    함수 = getattr(함수, "__func__", 함수)
    try:
        파일 = os.path.relpath(inspect.getsourcefile(함수), 여기)
        줄 = inspect.getsourcelines(함수)[1]
    except (TypeError, OSError):
        파일, 줄 = "?", 0
    import 위험
    종류 = ("위험" if issubclass(c, 위험.위험) else "효과" if issubclass(c, H.효과)
          else "기각" if issubclass(c, H.기각) else "기반")
    return {"종류": 종류, "추상": bool(c.__dict__.get("추상", False)) if "추상" in c.__dict__ else False,
            "처리기": f"{출처.__name__}.처리", "상속됨": 출처 is not c, "처리기위치": f"{파일}:{줄}",
            "모듈": c.__module__, "재개": 종류 == "효과"}


def 검사(경로):
    """병렬 작업: 경로로 타입을 다시 찾아 처리기가 해석되는지 확인"""
    for c in 모든_타입():
        if 키(c) == 경로:
            info = 타입정보(c)
            info["처리기_해석"] = callable(getattr(c, "처리", None))
            return 경로, info
    return 경로, {"오류": "타입을 찾지 못함"}


def 키(c):
    return c.경로()


def try목록():
    행들 = []
    for 파일 in sorted(glob.glob(os.path.join(여기, "**", "*.py"), recursive=True)):
        상대 = os.path.relpath(파일, 여기)
        if 상대.startswith(("test_", "기존방식", "조합/기존조합", "비교_", "자동변이", "퍼징", "실제코드측정")):
            continue                                       # 측정·비교용 코드는 제외 (제품 코드만)
        for n in ast.walk(ast.parse(open(파일).read())):
            if isinstance(n, ast.Try):
                잡음 = [ast.unparse(h.type) if h.type is not None else "모두" for h in n.handlers]
                역할 = {"골격.py": "판정틀의 except 칸 — 모든 패턴·조합이 상속",
                      "위험.py": "위험 타입 탐침 — 모든 위험 타입이 상속",
                      "보안/경계.py": "보안 경계 — 구독자 실패를 판정 결과와 격리 (격리통지를 상속한 모든 판정틀)",
                      "보안/생성검사.py": "보안 — 생성 소스 구문 오류를 위반 사유로 바꿈",
                      "보안/저장소.py": "보안 — JSON으로 못 바꾸는 값을 저장 거부로 바꿈",
                      "백엔드/컨트롤러.py": "백엔드 형식 경계 — 잘못된 JSON 을 형식거부 값으로",
                      "백엔드/서버.py": "백엔드 경계 — 예상 못 한 오류만 500 으로, 스택 비노출",
                      "백엔드/모델.py": "백엔드 — DB 연결 닫기 보장 (try/finally, 예외를 잡지 않음)",
                      "패턴키트.py": "패턴키트 검증 — 검사 대상 패턴이 던진 예외를 보고서 항목으로 (판정 경로 밖)"}.get(상대, "기타")
                행들.append((f"try.{상대}:{n.lineno}", {"잡는예외": 잡음, "역할": 역할}))
    if os.path.exists(os.path.join(여기, "가속.py")):          # 문자열로 생성되는 try (조합마다 한 번)
        행들.append(("try.가속.py:생성소스", {"잡는예외": ["판정예외"],
                    "역할": "특수화된 판정의 except 칸 — 핵심의 except 칸과 같은 형식으로 조합마다 한 번 생성"}))
    return 행들


def main():
    타입들 = 모든_타입()
    경로들 = [키(c) for c in 타입들]
    중복 = sorted({p for p in 경로들 if 경로들.count(p) > 1})
    with ProcessPoolExecutor() as 풀:
        행 = dict(풀.map(검사, 경로들, chunksize=8))
    try행 = try목록()

    db = sqlite3.connect(os.path.join(여기, "판정.db"))
    db.execute("CREATE TABLE IF NOT EXISTS 예외목록 (key TEXT PRIMARY KEY, value TEXT NOT NULL)")
    db.execute("DELETE FROM 예외목록")
    db.executemany("INSERT OR REPLACE INTO 예외목록 VALUES (?, ?)",
                   [(k, json.dumps(v, ensure_ascii=False)) for k, v in list(행.items()) + try행])
    db.commit()

    from collections import Counter
    print("예외 타입", len(행), "개:", dict(Counter(v.get("종류") for v in 행.values())))
    print("처리기를 상속받은 타입:", sum(v.get("상속됨", False) for v in 행.values()))
    print("try 문:", [k for k, _ in try행])
    print("경로 중복:", 중복)
    실패 = [k for k, v in 행.items() if "오류" in v or not v.get("처리기_해석")]
    print("처리기 해석 실패:", 실패)
    return not 실패 and not 중복


if __name__ == "__main__":
    raise SystemExit(0 if main() else 1)
