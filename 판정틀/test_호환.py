"""호환 — Python 3.10~3.14 (3.14t: GIL 없는 빌드 포함) · NumPy 1.26~2.5, 여섯 환경에서 같은 결과가 나오는가

환경마다 별도 프로세스로 아래를 돌리고 JSON으로 받아 비교한다.
    판정값 12개 (패턴 조합 6개 × 입력 2개), 일괄 = 순차, 패턴 27개 시연, 인증구간 증명, 나쁜 입력 10개의 거부 타입
환경 경로는 `환경들`에서 고친다 (없는 환경은 건너뛰고 '없음'으로 기록).
결과: 판정.db 호환검증
"""
import json
import os
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor

여기 = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, 여기)

환경들 = {
    "py3.10·np1.26": "/home/claude/envs/v3.10/bin/python",
    "py3.11·np1.26": "/home/claude/envs/v3.11/bin/python",
    "py3.12·np2.0": "/home/claude/envs/v3.12/bin/python",
    "py3.13·np2.3": "/home/claude/envs/v3.13/bin/python",
    "py3.14·np2.3": "/home/claude/envs/v3.14/bin/python",
    "py3.14t(GIL 없음)·np2.5": "/home/claude/envs/v3.14t/bin/python",
}

검사스크립트 = r'''
import importlib, json, sys
sys.path.insert(0, sys.argv[1])
import numpy, 틀, 인증구간, 패턴들
from 패턴들 import 등록부 as T
조합들 = [(), ("최빈", "홀수"), ("켤레평균", "주파수이동", "완화"), ("정밀군",), ("홀수이상2", "중앙값"), ("푸리에분포",)]
입력들 = [(2j, 2000, 0.3, 7), (1 + 3j, 400, tuple(i / 401 for i in range(1, 401)), 6)]
값 = {"+".join(c) or "기본": [repr(틀.조합(*(T[x] for x in c))().판정(*일)) for 일 in 입력들] for c in 조합들}
항목들 = [(2j, 300, p / 10, k) for p in range(1, 10) for k in (6, 7)]
일괄 = all(틀.조합(*(T[x] for x in c))().일괄판정(항목들) == [틀.조합(*(T[x] for x in c))().판정(*x) for x in 항목들] for c in 조합들)
시연 = 0
for f in 패턴들.파일들:
    try:
        importlib.import_module("패턴들." + f).시연(); 시연 += 1
    except Exception:
        pass
d = 틀.판정틀(); v = d.판정(-1.0, 20, 1.0, 1)
나쁜 = [(float("nan"), 10, .5, 7), ("x", 10, .5, 7), (2j, 0, .5, 7), (2j, 10.0, .5, 7), (2j, 10, 1.5, 7), (2j, 10, 1j, 7),
       (2j, 10, .5, 0), (2j, 10, .5, 2 ** 63), (1000.0, 1000, .5, 7), ([], 10, .5, 7)]
print(json.dumps({"환경": f"{sys.version.split()[0]} / numpy {numpy.__version__}", "값": 값, "일괄=순차": 일괄, "시연": 시연,
                  "인증": type(인증구간.인증(d, (-1.0, 20, 1.0, 1), (v - 1e-9, v + 1e-9), ("식",))).__name__,
                  "거부": [type(d.판정(*x)).__name__ for x in 나쁜]}, ensure_ascii=False))
'''


def 실행(항목):
    이름, 파이썬 = 항목
    if not os.path.exists(파이썬):
        return 이름, None
    r = subprocess.run([파이썬, "-c", 검사스크립트, 여기], capture_output=True, text=True, timeout=600)
    return 이름, (json.loads(r.stdout) if r.returncode == 0 else {"오류": r.stderr[-300:]})


def main():
    with ThreadPoolExecutor(len(환경들)) as 풀:
        결과 = dict(풀.map(실행, 환경들.items()))
    있는 = {k: v for k, v in 결과.items() if v and "오류" not in v}
    for k, v in 결과.items():
        print(f"  {k:15} {'없음' if v is None else (v.get('환경') or v.get('오류'))}")
    기준 = next(iter(있는.values()), None)
    최대차 = 0.0
    같음 = 기준 is not None
    for v in 있는.values():
        for 조합, 값들 in v["값"].items():
            for a, b in zip(값들, 기준["값"][조합]):
                if a.replace(".", "").replace("-", "").replace("e", "").isdigit() or a[0] in "-0123456789":
                    최대차 = max(최대차, abs(float(a) - float(b)) / max(1.0, abs(float(b))))
                else:
                    같음 &= a == b
        같음 &= v["일괄=순차"] and v["시연"] == 27 and v["인증"] == "증명" and v["거부"] == 기준["거부"]
    print(f"환경 {len(있는)}/{len(환경들)} / 판정값 최대 상대 차이 {최대차:.1e} / 일괄=순차·시연 27·인증·거부 타입 모두 같음: {같음}")
    from 보안 import 저장소
    거부 = 저장소.기록("호환검증", [(f"환경.{k.replace('·', '_').replace(' ', '')}", v if v is not None else "없음") for k, v in 결과.items()]
              + [("요약", {"환경수": len(있는), "최대상대차이": 최대차, "같음": 같음})])
    return 같음 and len(있는) == len(환경들) and 최대차 < 1e-13 and not 거부


if __name__ == "__main__":
    raise SystemExit(0 if main() else 1)
