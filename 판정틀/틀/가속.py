"""가속 — 일괄 판정을 조합 시점에 만든 코드로

    1) 조합 시점 코드 생성 (`특수화`)
       판정기 클래스마다 한 번, 그 조합에 맞춘 '_일괄핵심' 함수의 소스를 만든다.
       채우지 않은 칸(허용·집계)은 기본 코드를 본문에 펼치고, 채운 칸만 틀의 칸 부르기(계약 검사 포함)로 부른다.
       집계 칸도 행마다 그 칸을 그대로 부른다 — 묶음용 집계를 따로 두지 않으므로 순차와 같다는 것이 구조로 보장된다.
       소스는 생성검사(AST 허용 목록)를 통과해야만 exec 한다. 걸리면 순차 경로로 돌아간다.
    2) 묶어서 계산 (`일괄`)
       같은 (점화식, 횟수, 기준)인 판정을 묶어 해 R^N 과 허용 마스크를 한 번만 계산하고 분포 행마다 값을 낸다.
       행마다의 연산은 순차 판정과 같은 순서·같은 함수라 값이 마지막 자리까지 같다.

가속 조건 (판정틀.가속가능): 상태적 패턴·판정 범위 상태·실행·캐시가 없음.
관찰은 묶음 계산이 끝난 뒤 입력 순서대로 알린다 (가속 가능한 조합의 관찰자는 결과에 영향을 주지 않으므로 순서만 지키면 같다).
"""
from collections import defaultdict

import numpy as np

import 계산
from 틀 import 생성검사
from 틀.결과 import 사건, 사건거부, 서로소아님, 판정예외
from 틀.판정틀 import 읽기전용

검사기록 = {}                                         # 판정기 클래스 이름 → 생성검사 위반 (빈 목록이면 통과)


def 생성소스(cls):
    허용칸 = bool(cls._차례["허용"])
    집계칸 = bool(cls._차례["집계"])
    줄 = ["def _일괄핵심(self, 점화, 분포들, n, k):",
          "    해 = _읽기전용(_해(self, 점화, n))                  # for 미분연산자: R^N 을 묶음에 한 번",
          "    허용 = _구간(self, n, k)" if 허용칸 else "    허용 = _서로소(_np.arange(n + 1), k)",
          "    값들 = []",
          "    for 분포 in 분포들:                                 # if 독립시행: 분포 행마다 (순차와 같은 연산 순서)",
          "        가중 = 분포 * 허용",
          "        합 = 가중.sum()",
          "        if 합 <= 0:",
          "            값들.append(None)",
          "            continue",
          "        가중 = 가중 / 합",
          "        값들.append(_집계(self, _읽기전용(가중), 해))" if 집계칸 else "        값들.append(float(가중 @ 해))",
          "    return 값들"]
    return "\n".join(줄)


def 특수화(cls):
    """판정기 클래스마다 한 번: (함수 또는 None, 소스, 위반)"""
    if cls._생성 is None:
        소스 = 생성소스(cls)
        위반 = 생성검사.검사(소스)
        검사기록[cls.__name__] = 위반
        함수 = None
        if not 위반:
            집계P = cls._차례["집계"][0] if cls._차례["집계"] else None
            이름공간 = {"_np": np, "_서로소": 계산.서로소, "_구간": lambda self, n, k: self._구간(n, k),
                    "_해": lambda self, 점화, n: self._해(점화, n), "_읽기전용": 읽기전용,
                    "_집계": (lambda self, g, 해: self._부름("집계", 집계P, g, 해)) if 집계P else None}
            exec(compile(소스, f"<가속:{cls.__name__}>", "exec"), 이름공간)
            함수 = 이름공간["_일괄핵심"]
        cls._생성 = (함수, 소스, 위반)
    return cls._생성


def 일괄(판정기, 항목들):
    cls = type(판정기)
    함수, _, _ = 특수화(cls)
    if 함수 is None:
        return [판정기._한항목(x) for x in 항목들]
    결과, 검사들, 묶음 = [None] * len(항목들), [None] * len(항목들), defaultdict(list)
    for i, x in enumerate(항목들):
        if isinstance(x, 사건):
            결과[i] = 사건거부("사건", f"사건 '{x.종류}' 를 처리할 실행 패턴이 없음")
            continue
        검사 = 판정기._입구(x if isinstance(x, tuple) else (x, None, None, None))
        검사들[i] = 검사
        if isinstance(검사, 판정예외):
            결과[i] = 검사
            continue
        _, n, p, k = 검사
        try:
            점화, 분포, _, _ = 판정기._준비(*검사)
        except 판정예외 as e:
            결과[i] = 판정기._기각처리(e, None, None, n, [판정기.최대다시])
            continue
        묶음[(tuple(점화), n, k)].append((i, 분포))
    for (점화, n, k), 원소들 in 묶음.items():
        try:
            값들 = 함수(판정기, list(점화), [분포 for _, 분포 in 원소들], n, k)
        except 판정예외:                                     # 칸이 묶음에서 실패하면 그 묶음은 순차 경로로 (결과가 같도록)
            for i, _ in 원소들:
                결과[i] = 판정기._실행(*검사들[i])
            continue
        for (i, 분포), v in zip(원소들, 값들):
            if v is None:
                e = 서로소아님("기준", f"기준 {k} 과 서로소인 길이 없음", 기준=k, 횟수=n)
                결과[i] = 판정기._기각처리(e, list(점화), 분포, n, [판정기.최대다시])
            else:
                결과[i] = v
    for i in range(len(항목들)):                               # 관찰: 입력 순서대로
        판정기._판정알림(검사들[i], 결과[i])
    return 결과
