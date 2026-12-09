"""전체 검증 — 모든 테스트를 돌리고 결과를 판정.db 전체검증 테이블에 key → value로 남긴다.

  1단(병렬)  시간을 재지 않는 테스트를 동시에: 패턴, 위험, 합의, 예외목록, 구간판정, 인증구간
  2단(순서)  시간을 재는 테스트는 서로 간섭하지 않게 하나씩: 조합, 가속, 보안, 보안비교, 백엔드, 비교_기존, 조합오류
  3단        호환(환경 5개를 내부에서 병렬로, 조합검증 결과를 읽으므로 마지막)

실행: python 전체검증.py
"""
import os
import subprocess
import sys
import time
from concurrent.futures import ThreadPoolExecutor

여기 = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, 여기)

from 보안 import 저장소  # noqa: E402

단계 = [
    ("병렬", ["test_패턴.py", "test_위험.py", "test_합의.py", "test_예외목록.py", "test_구간판정.py", "test_인증구간.py",
             "test_패턴키트.py"]),
    ("순서", ["test_조합.py", "test_가속.py", "test_보안.py", "test_보안비교.py", "test_백엔드.py", "비교_기존.py",
             "test_조합오류.py", "자동변이.py", "퍼징.py"]),
    ("순서", ["test_호환.py"]),
]


def 실행(파일):
    t = time.perf_counter()
    r = subprocess.run([sys.executable, os.path.join(여기, 파일)], capture_output=True, text=True, cwd=여기,
                       timeout=3600)
    줄 = [l for l in r.stdout.strip().splitlines() if l.strip()]
    return 파일, {"통과": r.returncode == 0, "초": round(time.perf_counter() - t, 1),
                  "마지막줄": 줄[-1][:200] if 줄 else "", "오류": r.stderr.strip().splitlines()[-1][:200] if r.returncode and r.stderr.strip() else ""}


def main():
    결과 = {}
    for 방식, 파일들 in 단계:
        if 방식 == "병렬":
            with ThreadPoolExecutor(len(파일들)) as 풀:
                결과.update(풀.map(실행, 파일들))
        else:
            for f in 파일들:
                k, v = 실행(f)
                결과[k] = v
        for f in 파일들:
            v = 결과[f]
            print(f"[{'통과' if v['통과'] else '실패'}] {f:18s} {v['초']:6.1f}s  {v['마지막줄'] or v['오류']}")
    db = 저장소.열기(os.path.join(여기, "판정.db"))
    저장소.저장(db, "전체검증", [(k.replace(".py", ""), v) for k, v in 결과.items()], 비우기=True)
    통과 = sum(v["통과"] for v in 결과.values())
    print(f"\n{통과}/{len(결과)} 통과")
    return 통과 == len(결과)


if __name__ == "__main__":
    raise SystemExit(0 if main() else 1)
