"""디자인 패턴 27개 — 파일마다 시연()을 두 번 (서로 다른 프로세스에서) 돌린다

  1 시연()의 자체 assert 통과 (각 패턴이 약속한 일 + 틀이 막는 조합)
  2 판정 밖으로 나온 예외 0 (시연이 끝까지 돎)
  3 재현: 두 번 돌린 결과가 같다
  4 패턴 클래스 31개 모두 정의 문제 없음, 표준 칸 표와 파일 머리 주석이 맞음
결과: 판정.db 패턴검증 (key = 파일 이름)
"""
import importlib
import json
import os
import sys
import time
from concurrent.futures import ProcessPoolExecutor

여기 = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, 여기)

import 패턴들  # noqa: E402
from 보안 import 저장소  # noqa: E402


def 하나(이름):
    sys.path.insert(0, 여기)
    모듈 = importlib.import_module("패턴들." + 이름)
    t = time.perf_counter()
    try:
        값 = 모듈.시연()
        return 이름, {"상태": "통과", "ms": round((time.perf_counter() - t) * 1e3, 2),
                    "값": json.loads(json.dumps(값, ensure_ascii=False, default=repr))}
    except Exception as e:                                   # noqa: BLE001 — 시험 결과로 기록
        return 이름, {"상태": "실패", "오류": f"{type(e).__name__}: {e}"[:200]}


def main():
    with ProcessPoolExecutor(2) as 풀:
        첫째 = dict(풀.map(하나, 패턴들.파일들))
    with ProcessPoolExecutor(2) as 풀:
        둘째 = dict(풀.map(하나, 패턴들.파일들))
    결과 = {}
    for 이름 in 패턴들.파일들:
        a, b = 첫째[이름], 둘째[이름]
        재현 = a.get("값") == b.get("값")
        결과[이름] = dict(a, 재현=재현, 상태="통과" if a["상태"] == b["상태"] == "통과" and 재현 else "실패")
        if 결과[이름]["상태"] != "통과":
            print("  실패:", 이름, a.get("오류") or b.get("오류") or "재현 안 됨")
    정의 = {P.이름: list(P.정의문제) for P in 패턴들.표준}
    결과["패턴클래스.정의"] = {"개수": len(정의), "문제": {k: v for k, v in 정의.items() if v}}
    통과 = sum(v["상태"] == "통과" for k, v in 결과.items() if k in 패턴들.파일들)
    거부 = 저장소.기록("패턴검증", list(결과.items()))
    ok = 통과 == 27 and not 결과["패턴클래스.정의"]["문제"] and not 거부
    print(f"{통과}/27 통과, 패턴 클래스 {len(정의)}개 정의 문제 {len(결과['패턴클래스.정의']['문제'])}개")
    return ok


if __name__ == "__main__":
    raise SystemExit(0 if main() else 1)
