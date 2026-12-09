"""구간판정 검증 — 믹스인을 붙여도 기존 판정이 그대로이고, 네 갈래가 타입으로 나뉘는지 본다.

  · 허용범위가 없으면 기존 판정틀과 같은 값 (여러 입력, 기각 포함)
  · 구간 ⊂ 허용범위 → 증명(값 그대로), 구간 ∩ 허용범위 = ∅ → 반례, 경계에 걸침 → 미결
  · 검문의 거부(입력거부)와 골격의 기각은 분류를 거치지 않고 그대로 돌아온다
  · 새 결과 타입은 기각을 상속해 HTTP 상태 200을 물려받는다
  · 판정은 raise 없이 값만 돌려준다
결과는 판정.db 의 구간판정검증 테이블에 key → value로 남긴다.
"""
import os
import sys

여기 = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, 여기)

import 구간판정 as G  # noqa: E402
import 핵심 as H  # noqa: E402
from 백엔드 import 뷰 as V  # noqa: E402
from 보안 import 저장소  # noqa: E402


class 틀(G.구간판정M, H.판정틀):
    pass


def 범위틀(범위):
    t = 틀()
    t.허용범위 = 범위
    return t


def main():
    결과 = []

    def 검사(이름, 조건):
        결과.append((이름, bool(조건)))
        print(f"[{'통과' if 조건 else '실패'}] {이름}")

    입력들 = [([0, 2], 2000, 0.3, 6), ([0.5], 100, 0.5, 7), ([0, 1, 2], 500, (0.2, 0.3), 10), ([0], 10, 1.0, 1),
           ([1j], 300, 0.4, 3)]
    기존 = [H.판정틀().판정(*일) for 일 in 입력들]
    검사("허용범위 없음: 기존 판정틀과 같은 결과 (입력 5개)", [틀().판정(*일) for 일 in 입력들] == 기존)

    일 = 입력들[0]
    v = 기존[0]
    검사("구간 ⊂ 허용범위 → 증명, 값 그대로", 범위틀((v - 1, v + 1)).판정(*일) == v)
    r = 범위틀((v + 1, v + 2)).판정(*일)
    검사("구간 ∩ 허용범위 = ∅ → 반례", type(r) is G.반례 and r.구간[1] < r.범위[0])
    r = 범위틀((v, v + 1)).판정(*일)
    검사("경계에 걸침 → 미결 (판정할 수 없음도 값)", type(r) is G.미결 and r.구간[0] < r.범위[0] < r.구간[1])
    r = 범위틀((v - 1, v)).판정(*일)
    검사("위쪽 경계에 걸침 → 미결", type(r) is G.미결)

    r = 범위틀((0, 1)).판정([0, 2], 100, 1.5, 7)
    검사("검문 거부는 분류를 거치지 않음 (확률거부)", type(r).__name__ == "확률거부" and not isinstance(r, G.구간결과))
    기각 = next(x for x in 기존 if isinstance(x, H.기각))
    i = 기존.index(기각)
    검사("골격의 기각도 그대로", 범위틀((0, 1)).판정(*입력들[i]) == 기각)

    검사("반례·미결은 기각을 상속 → HTTP 200", V.상태코드(G.반례) == 200 and V.상태코드(G.미결) == 200)
    검사("증명은 그대로의 처리기를 상속", G.증명.처리.__func__ is G.그대로.처리.__func__)
    검사("반례·미결은 구간결과의 처리기를 상속",
         G.반례.처리.__func__ is G.구간결과.처리.__func__ is G.미결.처리.__func__)

    raise_횟수 = 0
    if hasattr(sys, "monitoring"):                          # Python 3.12+: raise 계수
        도구 = sys.monitoring.PROFILER_ID
        sys.monitoring.use_tool_id(도구, "구간판정")

        def 셈(*_):
            nonlocal raise_횟수
            raise_횟수 += 1

        sys.monitoring.register_callback(도구, sys.monitoring.events.RAISE, 셈)
        sys.monitoring.set_events(도구, sys.monitoring.events.RAISE)
    for 범위 in ((v - 1, v + 1), (v + 1, v + 2), (v, v + 1), None):
        for 일 in 입력들:
            범위틀(범위).판정(*일)
        범위틀(범위).판정([0, 2], 100, 1.5, 7)
    if hasattr(sys, "monitoring"):
        sys.monitoring.set_events(도구, 0)
        sys.monitoring.free_tool_id(도구)
    검사("증명·반례·미결·기각·거부 24회 판정 동안 raise 0회", raise_횟수 == 0)

    db = 저장소.열기(os.path.join(여기, "판정.db"))
    try:
        저장소.저장(db, "구간판정검증", [(이름, 통과) for 이름, 통과 in 결과], 비우기=True)
    finally:
        db.close()
    통과 = sum(t for _, t in 결과)
    print(f"{통과}/{len(결과)} 통과")
    return 통과 == len(결과)


if __name__ == "__main__":
    raise SystemExit(0 if main() else 1)
