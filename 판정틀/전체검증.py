"""전체검증 — 테스트·근거·확인을 모두 돌리고 판정.db 전체검증 테이블에 남긴다

    시간을 재지 않는 것은 병렬로:   test_틀 · test_패턴 · test_예외목록 · 위험 · 확인
    시간을 재는 것은 하나씩:         test_가속 · 비교실험 · 자동변이 · 측정_병렬 · test_백엔드 · 퍼징 · test_호환
"""
import os
import subprocess
import sys
import time
from concurrent.futures import ThreadPoolExecutor

여기 = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, 여기)
단계 = [("병렬", ["test_틀.py", "test_패턴.py", "test_예외목록.py", "위험.py", "확인.py"]),
      ("순서", ["test_가속.py", "비교실험.py", "자동변이.py", "측정_병렬.py", "test_백엔드.py", "퍼징.py",
                "test_호환.py"])]


def 하나(f):
    t = time.perf_counter()
    r = subprocess.run([sys.executable, os.path.join(여기, f)], capture_output=True, text=True, cwd=여기)
    줄 = (r.stdout.strip().splitlines() or [r.stderr.strip()[-200:]])[-1]
    return f, r.returncode == 0, round(time.perf_counter() - t, 1), 줄


def main():
    결과 = []
    for 방식, 목록 in 단계:
        if 방식 == "병렬":
            with ThreadPoolExecutor(3) as 풀:
                결과 += list(풀.map(하나, 목록))
        else:
            결과 += [하나(f) for f in 목록]
    for f, ok, s, 줄 in 결과:
        print(f"[{'통과' if ok else '실패'}] {f:16} {s:6.1f}s  {줄[:140]}")
    통과 = sum(ok for _, ok, _, _ in 결과)
    from 보안 import 저장소
    저장소.기록("전체검증", [(f.replace(".py", ""), {"통과": ok, "초": s, "요약": 줄[:300]}) for f, ok, s, 줄 in 결과])
    print(f"\n{통과}/{len(결과)} 통과")
    return 통과 == len(결과)


if __name__ == "__main__":
    raise SystemExit(0 if main() else 1)
