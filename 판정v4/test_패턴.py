"""패턴 27개를 병렬로 검증하고 결과를 DB(key → value)에 저장한다.

검사 항목 (패턴마다)
  1. 시연()의 자체 assert 통과
  2. 정상 경로 raise 0회 (sys.monitoring RAISE 이벤트로 셈)
     - 이 프로젝트 코드에서 일어난 raise가 0이어야 통과
     - 라이브러리 내부에서 스스로 잡고 끝나는 raise(sqlite 연결 생성 등)는 따로 세어 보고만 한다
  3. 재현성: 두 번 돌린 결과가 같다
  + 공통: 처리기 없는 구체 효과는 정의 시점에 거부된다

실행: python test_패턴.py      (판정.db 생성)
"""
import importlib
import json
import os
import pkgutil
import sqlite3
import sys
import time
from concurrent.futures import ProcessPoolExecutor

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import 패턴  # noqa: E402


여기 = os.path.dirname(os.path.abspath(__file__))


def raise_세기(f):
    M, 번호, n = sys.monitoring, 5, [0, 0]           # [우리 코드, 라이브러리]

    def 셈(code, offset, exc):
        n[0 if code.co_filename.startswith(여기) else 1] += 1

    M.use_tool_id(번호, "raise계수")
    M.register_callback(번호, M.events.RAISE, 셈)
    M.set_events(번호, M.events.RAISE)
    try:
        값 = f()
    finally:
        M.set_events(번호, 0)
        M.free_tool_id(번호)
    return 값, (n[0], n[1])


def 직렬화(v):
    return json.loads(json.dumps(v, ensure_ascii=False, default=str))


def 하나(이름):
    모듈 = importlib.import_module("패턴." + 이름)
    t = time.perf_counter()
    try:
        값1, (횟수, 라이브러리) = raise_세기(모듈.시연)
        ms = (time.perf_counter() - t) * 1e3
        값2 = 모듈.시연()
        재현 = 직렬화(값1) == 직렬화(값2)
        상태 = "통과" if 횟수 == 0 and 재현 else "실패"
        return 이름, {"상태": 상태, "raise": 횟수, "라이브러리raise": 라이브러리, "재현": 재현, "ms": round(ms, 2),
                     "pid": os.getpid(), "결과": 직렬화(값1)}
    except AssertionError as e:
        return 이름, {"상태": "실패", "사유": repr(e), "pid": os.getpid()}


def 정적검사():
    from 핵심 import 행동효과  # noqa
    try:
        type("미정의효과", (행동효과,), {})
    except TypeError as e:
        return {"상태": "통과", "결과": str(e)}
    return {"상태": "실패", "사유": "처리기 없는 효과가 정의됨"}


def main():
    이름들 = sorted(m.name for m in pkgutil.iter_modules(패턴.__path__))
    t = time.perf_counter()
    with ProcessPoolExecutor() as 풀:
        결과 = dict(풀.map(하나, 이름들))
    결과["정적검사_처리기없는효과"] = 정적검사()
    걸림 = (time.perf_counter() - t) * 1e3

    db = sqlite3.connect(os.path.join(os.path.dirname(os.path.abspath(__file__)), "판정.db"))
    db.execute("CREATE TABLE IF NOT EXISTS 패턴검증 (key TEXT PRIMARY KEY, value TEXT NOT NULL)")
    db.executemany("INSERT OR REPLACE INTO 패턴검증 VALUES (?, ?)",
                   [(k, json.dumps(v, ensure_ascii=False)) for k, v in 결과.items()])
    db.commit()

    for k, v in 결과.items():
        print(f"[{v['상태']}] {k:24s} raise={v.get('raise', '-')} (lib {v.get('라이브러리raise', '-')}) 재현={v.get('재현', '-')} {v.get('ms', '')} ms"
              + (f"  {v['사유']}" if "사유" in v else ""))
    통과 = sum(v["상태"] == "통과" for v in 결과.values())
    print(f"\n{통과}/{len(결과)} 통과, 프로세스 {len({v.get('pid') for v in 결과.values()} - {None})}개, 총 {걸림:.0f} ms")
    return 통과 == len(결과)


if __name__ == "__main__":
    raise SystemExit(0 if main() else 1)
