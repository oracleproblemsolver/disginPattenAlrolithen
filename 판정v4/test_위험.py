"""위험 타입을 병렬로 실행하고 판정.db에 key → value로 저장한다.

  key   = 위험.<분류>.<구역>.<타입이름>      (예외 상속 경로)
  value = 변수, 값, 증상, 원인, 막는법, 결함 여부, 선언 분류, 실측 분류, 실측 내용

통과 조건: 실측 분류 == 선언 분류 (상속으로 선언한 위험이 실제로도 그렇게 동작하는가)
  - 코드를 고쳐 조용한오답이 경계정상으로 바뀌면 '불일치'로 드러난다 → 타입의 분류를 옮기면 된다.

실행: python test_위험.py
"""
import json
import os
import sqlite3
import sys
import time
import warnings
from concurrent.futures import ProcessPoolExecutor

여기 = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, 여기)

import 위험  # noqa: E402


def 하나(경로):
    warnings.filterwarnings("ignore")                      # overflow 경고는 탐침의 정상 부산물
    t = time.perf_counter()
    값 = 위험.찾기(경로).처리()
    값["ms"] = round((time.perf_counter() - t) * 1e3, 2)
    값["pid"] = os.getpid()
    return 경로, 값


def main():
    경로들 = [c.경로() for c in 위험.모든_위험()]
    t = time.perf_counter()
    with ProcessPoolExecutor() as 풀:
        결과 = dict(풀.map(하나, 경로들))
    걸림 = (time.perf_counter() - t) * 1e3

    db = sqlite3.connect(os.path.join(여기, "판정.db"))
    db.execute("CREATE TABLE IF NOT EXISTS 위험변수 (key TEXT PRIMARY KEY, value TEXT NOT NULL)")
    db.execute("DELETE FROM 위험변수")
    db.executemany("INSERT INTO 위험변수 VALUES (?, ?)",
                   [(k, json.dumps(v, ensure_ascii=False)) for k, v in 결과.items()])
    db.commit()

    for k, v in 결과.items():
        표시 = "일치" if v["일치"] else "불일치"
        print(f"[{표시}] {k:44s} {v['실측분류']:5s} {'⚠결함' if v['결함'] else ''}")
    from collections import Counter
    print("\n선언 분류:", dict(Counter(v["선언분류"] for v in 결과.values())))
    print("결함:", sum(v["결함"] for v in 결과.values()), "개")
    일치 = sum(v["일치"] for v in 결과.values())
    print(f"{일치}/{len(결과)} 일치, 프로세스 {len({v['pid'] for v in 결과.values()})}개, 총 {걸림:.0f} ms")
    return 일치 == len(결과)


if __name__ == "__main__":
    raise SystemExit(0 if main() else 1)
