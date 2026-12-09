"""호환성 테스트

  python test_호환.py            여러 Python·NumPy 환경에서 병렬 실행 → 판정.db 호환검증 테이블
  python test_호환.py --하나     현재 환경에서만 실행하고 JSON 출력 (드라이버가 부름)

검사 항목
  환경     : 핵심 판정값, 패턴 27개 시연, 위험 47개 분류 일치, 정상 경로 raise 0 (3.12+)
  직렬화   : 기각 pickle 왕복, 판정틀 pickle·deepcopy, 결과 JSON
  실행모델 : 스레드(무상태·상태), 프로세스 풀
  기존코드 : 기존식 try/except 호출부와 연동, 기존 예외가 삼켜지지 않음
  패턴간   : 11개 기능 쌍 호환 행렬 (판정.db 조합검증에서)
"""
import copy
import importlib
import json
import os
import pickle
import pkgutil
import platform
import sqlite3
import subprocess
import sys
import threading
import warnings
from concurrent.futures import ProcessPoolExecutor, ThreadPoolExecutor

여기 = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, 여기)

기준판정값 = 0.36205371034211775
환경들 = {                                     # 이름: 파이썬 경로 (없으면 건너뜀)
    "py3.10·np1.26": "/home/claude/envs/v3.10/bin/python",
    "py3.11·np1.26": "/home/claude/envs/v3.11/bin/python",
    "py3.12·np2.0": "/home/claude/envs/v3.12/bin/python",
    "py3.13·np2.5": "/home/claude/envs/v3.13/bin/python",
    "py3.14·np2.5": "/home/claude/envs/v3.14/bin/python",
}


# ═══ 검사들 (각각 (통과, 내용)) ═══
def 핵심_판정값():
    import 핵심 as H
    v = H.판정틀().판정(2j, 2000, 0.3, 6)
    return abs(v - 기준판정값) < 1e-12, f"{v!r} (차이 {abs(v - 기준판정값):.1e})"


def 비트동일():
    import 핵심 as H
    v = H.판정틀().판정(2j, 2000, 0.3, 6)
    if v == 기준판정값:
        return True, "기준 환경(py3.13·np2.5)과 비트 단위로 같음"
    return None, f"마지막 자리 차이 {abs(v - 기준판정값):.1e} — 환경 간 결과를 == 로 비교하거나 DB에 공유하면 불일치"


def 패턴_시연():
    import 패턴
    실패 = []
    for m in sorted(x.name for x in pkgutil.iter_modules(패턴.__path__)):
        try:
            importlib.import_module("패턴." + m).시연()
        except Exception as e:  # noqa: BLE001
            실패.append(f"{m}: {type(e).__name__}")
    return not 실패, f"27개 중 실패 {len(실패)}" + (f" {실패[:3]}" if 실패 else "")


def 위험_분류():
    import 위험
    불일치 = [c.경로() for c in 위험.모든_위험() if not c.처리()["일치"]]
    return not 불일치, f"47개 중 불일치 {len(불일치)}" + (f" {불일치[:3]}" if 불일치 else "")


def 정상경로_raise():
    import 핵심 as H
    if not hasattr(sys, "monitoring"):
        return None, "해당 없음 (sys.monitoring은 3.12+)"
    M, n = sys.monitoring, [0]
    M.use_tool_id(5, "세기")
    M.register_callback(5, M.events.RAISE, lambda *a: n.__setitem__(0, n[0] + 1))
    M.set_events(5, M.events.RAISE)
    d = H.판정틀()
    for _ in range(50):
        d.판정(2j, 2000, 0.3, 6)
        d.판정(2j, 10, 1.0, 10)
    M.set_events(5, 0)
    M.free_tool_id(5)
    return n[0] == 0, f"판정 100회 raise {n[0]}"


def 기각_pickle():
    import 핵심 as H
    a = H.서로소아님(6, 10)
    b = pickle.loads(pickle.dumps(a))
    return type(b) is type(a) and b == a, repr(b)


def 판정틀_pickle_deepcopy():
    import 핵심 as H
    d = H.판정틀()
    d.차수 = 3
    p = pickle.loads(pickle.dumps(d))
    c = copy.deepcopy(d)
    c.차수 = 1
    ok = p.판정(2j, 500, 0.3, 7) == d.판정(2j, 500, 0.3, 7) and d.차수 == 3
    return ok, "pickle 결과 동일, deepcopy 독립"


def 결과_json():
    import 핵심 as H
    d = H.판정틀()
    s = json.dumps({"값": d.판정(2j, 2000, 0.3, 6), "기각": repr(d.판정(2j, 10, 1.0, 10))}, ensure_ascii=False)
    return json.loads(s)["값"] == d.판정(2j, 2000, 0.3, 6), s[:80]


def _순차(d, 일들):
    return [d.판정(*일) for 일 in 일들]


_일들 = [(2j, 2000, 0.05 * (i % 19 + 1), 6 + i % 2) for i in range(80)]


def 스레드_무상태():
    import 핵심 as H
    기준 = _순차(H.판정틀(), _일들)
    d = H.판정틀()
    with ThreadPoolExecutor(4) as 풀:
        r = list(풀.map(lambda 일: d.판정(*일), _일들))
    return r == 기준, "4 스레드가 판정틀 하나 공유, 순차와 동일"


def 스레드_상태():
    from 패턴.행동20_상태 import 적응판정기
    결과들 = set()
    for _ in range(5):
        d = 적응판정기()
        with ThreadPoolExecutor(4) as 풀:
            결과들.add(tuple(풀.map(lambda 일: d.판정(*일), _일들)))
    return None, f"5회 실행 중 서로 다른 결과 {len(결과들)}가지 (상태 패턴은 스레드 공유 불가 → 단계 스케줄러 사용)"


def _프로세스_판정(일):
    import 핵심 as H
    return H.판정틀().판정(*일)


def 프로세스풀():
    import 핵심 as H
    기준 = _순차(H.판정틀(), _일들)
    with ProcessPoolExecutor(2) as 풀:
        r = list(풀.map(_프로세스_판정, _일들))
    기각r = None
    with ProcessPoolExecutor(1) as 풀:
        기각r = 풀.submit(_프로세스_판정, (2j, 10, 1.0, 10)).result()
    return r == 기준 and isinstance(기각r, H.서로소아님), "결과·기각 객체 모두 프로세스 경계 통과"


def 기존코드_연동():
    """기존 방식 호출부(try/except)가 v4를 그대로 쓸 수 있는가: 기각은 Exception 하위라 raise 가능"""
    import 핵심 as H

    def 기존식(d, *일):
        v = d.판정(*일)
        if isinstance(v, H.기각):
            raise v
        return v

    d = H.판정틀()
    try:
        기존식(d, 2j, 10, 1.0, 10)
        잡힘 = False
    except H.서로소아님 as e:
        잡힘 = (e.기준, e.길이) == (10, 10)
    return 잡힘 and abs(기존식(d, 2j, 2000, 0.3, 6) - 기준판정값) < 1e-12, "기존 try/except 호출부에서 v4 기각을 예외로 받음"


def 기존예외_전파():
    import 핵심 as H

    class 나쁜(H.판정틀):
        def 허용(self, N, 기준):
            raise KeyError("기존 코드의 예외")

    try:
        나쁜().판정(2j, 100, 0.3, 7)
    except KeyError:
        return True, "판정예외가 아닌 기존 예외는 except 칸에서 삼키지 않고 전파"
    return False, "삼켜짐"


검사들 = [핵심_판정값, 비트동일, 패턴_시연, 위험_분류, 정상경로_raise, 기각_pickle, 판정틀_pickle_deepcopy, 결과_json,
         스레드_무상태, 스레드_상태, 프로세스풀, 기존코드_연동, 기존예외_전파]


def 하나():
    warnings.filterwarnings("ignore")
    import numpy
    결과 = {"환경": {"python": platform.python_version(), "numpy": numpy.__version__}}
    for f in 검사들:
        try:
            통과, 내용 = f()
        except Exception as e:  # noqa: BLE001 — 호환성 검사의 목적이 실패 수집
            통과, 내용 = False, f"{type(e).__name__}: {str(e)[:100]}"
        결과[f.__name__] = {"통과": 통과, "내용": 내용}
    return 결과


def _환경실행(항목):
    이름, 경로 = 항목
    if not os.path.exists(경로):
        return 이름, {"건너뜀": "인터프리터 없음"}
    r = subprocess.run([경로, os.path.abspath(__file__), "--하나"], capture_output=True, text=True, timeout=600,
                       cwd=여기)
    if r.returncode != 0:
        return 이름, {"실행실패": r.stderr[-300:]}
    return 이름, json.loads(r.stdout)


def 패턴간_호환행렬():
    db = sqlite3.connect(os.path.join(여기, "판정.db"))
    행 = db.execute("SELECT key, value FROM 조합검증").fetchall()
    표 = {}
    for k, v in 행:
        v = json.loads(v)
        if v["크기"] != 2:
            continue
        a, b = k.split("+")
        if v["충돌"]:
            표[(a, b)] = "충돌"
        elif not v["v4_일치"]:
            표[(a, b)] = "불일치"
        elif v["서로다른결과_5회"]["v4"] > 1:
            표[(a, b)] = "비결정"
        else:
            표[(a, b)] = "호환"
    return 표


def main():
    with ThreadPoolExecutor(len(환경들)) as 풀:                       # 환경별 프로세스를 병렬로
        결과 = dict(풀.map(_환경실행, 환경들.items()))

    db = sqlite3.connect(os.path.join(여기, "판정.db"))
    db.execute("CREATE TABLE IF NOT EXISTS 호환검증 (key TEXT PRIMARY KEY, value TEXT NOT NULL)")
    db.execute("DELETE FROM 호환검증")
    행들 = []
    for 환경, r in 결과.items():
        for 검사, v in r.items():
            if 검사 != "환경":
                행들.append((f"환경.{환경}.{검사}", json.dumps(v, ensure_ascii=False)))
    행렬 = 패턴간_호환행렬()
    for (a, b), 판 in 행렬.items():
        행들.append((f"패턴간.{a}+{b}", json.dumps({"판정": 판}, ensure_ascii=False)))
    db.executemany("INSERT INTO 호환검증 VALUES (?, ?)", 행들)
    db.commit()

    이름들 = [f.__name__ for f in 검사들]
    print(f"{'검사':22s}" + "".join(f"{e:>15s}" for e in 결과))
    for 검사 in 이름들:
        칸 = []
        for 환경, r in 결과.items():
            v = r.get(검사, {})
            칸.append("—" if "통과" not in v else ("주의" if v["통과"] is None else ("통과" if v["통과"] else "실패")))
        print(f"{검사:22s}" + "".join(f"{c:>15s}" for c in 칸))
    from collections import Counter
    print("\n패턴간 (2개 조합 55쌍):", dict(Counter(행렬.values())))
    실패 = [(e, k) for e, r in 결과.items() for k, v in r.items() if k != "환경" and isinstance(v, dict) and v.get("통과") is False]
    for e, k in 실패:
        print("실패:", e, k, 결과[e][k]["내용"])
    with open(os.path.join(여기, "호환_결과.json"), "w") as f:
        json.dump({"환경": 결과, "패턴간": {f"{a}+{b}": v for (a, b), v in 행렬.items()}}, f, ensure_ascii=False, indent=1)
    return not 실패


if __name__ == "__main__":
    if "--하나" in sys.argv:
        print(json.dumps(하나(), ensure_ascii=False))
    else:
        raise SystemExit(0 if main() else 1)
