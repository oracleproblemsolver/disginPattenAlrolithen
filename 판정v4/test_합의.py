"""병렬 판정 → 재귀 행렬 합의 → 표준편차 측정, 판정.db 합의검증 테이블에 저장

표준편차 세 가지를 구분해서 잰다.
  ① 작업자 간  : 한 번의 병렬 실행에서 작업자 P개 값의 퍼짐        → 행렬로 0이 되는가?
  ② 반복 간    : 병렬 실행을 R번 반복했을 때 합의값의 퍼짐(통계 오차) → 행렬로 줄어드는가?
  ③ 참값 대비  : 합의값 − 닫힌 꼴 정답                              → 행렬로 줄어드는가?

작업자는 (a) 기존 방식 몬테카를로(시드가 다름), (b) v4 닫힌 꼴 두 종류.
실행: python test_합의.py
"""
import json
import os
import sqlite3
import statistics
import sys
import time
from concurrent.futures import ProcessPoolExecutor

import numpy as np

여기 = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, 여기)

import 기존방식 as K  # noqa: E402
import 핵심 as H  # noqa: E402
from 합의 import 나비행렬열, 재귀평균행렬, 합의, 합의요청  # noqa: E402

정답 = H.판정틀().판정(2j, 2000, 0.3, 6)
P, R, 표본 = 8, 12, 60


def 몬테카를로(seed):
    return K.판정_표본(2j, 2000, 0.3, 6, 표본=표본, seed=seed)


def v4작업(seed):
    return H.판정틀().판정(2j, 2000, 0.3, 6)


def 한번(작업, 시작seed, 방식):
    with ProcessPoolExecutor(2) as 풀:                      # 병렬 연산
        x = list(풀.map(작업, range(시작seed, 시작seed + P)))
    합의값, 기록 = 합의(x, 방식, 허용=1e-15)
    return x, 합의값, 기록


def main():
    결과 = {}
    # 재귀 행렬 자체 검증: 나비 곱 == 크로네커 재귀 평균 행렬
    곱 = np.eye(P)
    for B in 나비행렬열(P):
        곱 = B @ 곱
    결과["행렬검증"] = {"나비곱_재귀평균_최대차": float(np.max(np.abs(곱 - 재귀평균행렬(P)))),
                     "이중확률": bool(np.allclose(곱.sum(0), 1) and np.allclose(곱.sum(1), 1))}

    for 이름, 작업 in (("몬테카를로", 몬테카를로), ("v4닫힌꼴", v4작업)):
        for 방식 in ("나비", "고리"):
            합의값들, 작업자간_전, 작업자간_후, 단계수, 원시평균들, 행렬만 = [], [], [], [], [], []
            t = time.perf_counter()
            for r in range(R):
                x, y, 기록 = 한번(작업, 1000 * r, 방식)
                작업자간_전.append(기록[0])
                작업자간_후.append(기록[-1])
                행렬만.append(기록[-2] if 방식 == "나비" and len(기록) > 1 else 기록[-1])
                단계수.append(len(기록) - 1)
                합의값들.append(float(y[0]))
                원시평균들.append(float(np.mean(x)))
            키 = f"{이름}.{방식}"
            결과[키] = {
                "①작업자간_표준편차_합의전_중앙": statistics.median(작업자간_전),
                "①작업자간_표준편차_합의후_최대": max(작업자간_후),
                "①행렬곱만으로_남은_표준편차_최대": max(행렬만),
                "합의_단계수": statistics.median(단계수),
                "②반복간_표준편차_합의값": statistics.pstdev(합의값들),
                "②반복간_표준편차_단순평균": statistics.pstdev(원시평균들),
                "③참값대비_오차_평균": abs(statistics.mean(합의값들) - 정답),
                "합의값_단순평균과_같음": all(abs(a - b) < 1e-12 for a, b in zip(합의값들, 원시평균들)),
                "ms": round((time.perf_counter() - t) * 1e3, 1),
            }
    # 판정틀 안에서 효과로 부르기
    d = H.판정틀()
    결과["효과호출"] = {"합의요청": float(d.요청(합의요청, [1.0, 2.0, 3.0, 6.0])[0])}

    db = sqlite3.connect(os.path.join(여기, "판정.db"))
    db.execute("CREATE TABLE IF NOT EXISTS 합의검증 (key TEXT PRIMARY KEY, value TEXT NOT NULL)")
    db.execute("DELETE FROM 합의검증")
    db.executemany("INSERT INTO 합의검증 VALUES (?, ?)", [(k, json.dumps(v, ensure_ascii=False)) for k, v in 결과.items()])
    db.commit()
    print(json.dumps(결과, ensure_ascii=False, indent=1))
    return 결과["몬테카를로.나비"]["①작업자간_표준편차_합의후_최대"] == 0.0


if __name__ == "__main__":
    raise SystemExit(0 if main() else 1)
