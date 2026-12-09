"""인증구간 검증 — 두 층(식·해)의 인증 구간이 참값을 감싸는지, 그리고 한 결과로 바르게 합쳐지는지 본다.

  · 기본 입력: 두 층 모두 범위 안 → 증명. 식 층 폭은 반올림 수준이고, 계산값과 의도한 식의 차이는 반올림 오차뿐
  · 해 층: 미분방정식의 해(부동소수로 따로 계산)가 인증 구간 안
  · 걸음이 큰 조합: 선언한 폭(구간판정M)은 '증명'을 내지만 참값은 범위 밖 → 해반례
                    참값 근처로 물으면 계산값(의도한 식)이 범위 밖 → 식반례
                    두 값을 모두 담는 범위 → 증명, 경계에 걸치면 미결, 해 층만 보면 증명
  · 인증할 수 없는 조합(집계를 바꾼 최빈)은 (−∞, ∞) → 미결, 허용을 바꾼 조합(해석)은 그 마스크로 인증
  · 검문 거부·기각은 그대로, 반례 두 종류는 반례를 상속(HTTP 200), 판정은 raise 없이 값만 돌려준다
결과는 판정.db 의 인증구간검증 테이블에 key → value로 남긴다.
"""
import math
import os
import sys

여기 = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, 여기)

import 골격  # noqa: E402
import 구간판정 as G  # noqa: E402
import 인증구간 as C  # noqa: E402
import 핵심 as H  # noqa: E402
from 백엔드 import 뷰 as V2  # noqa: E402
from 보안 import 저장소  # noqa: E402
from 조합 import 믹스인 as V  # noqa: E402


class 인증틀(C.인증구간M, H.판정틀):
    pass


class 해석인증틀(C.인증구간M, V.해석M):
    pass


class 최빈인증틀(C.인증구간M, V.최빈M):
    pass


class 큰걸음(H.판정틀):                       # 걸음을 크게, 파데(1,1)(크랭크–니콜슨)로: 절단 오차가 커진다
    h = 0.05
    차수 = 1


class 큰걸음_선언(G.구간판정M, 큰걸음):
    pass


class 큰걸음_인증(C.인증구간M, 큰걸음):
    pass


class 큰걸음_해만(C.인증구간M, 큰걸음):
    층들 = ("해",)


def 범위(틀, 범위값):
    t = 틀()
    t.허용범위 = 범위값
    return t


def 참값(입력, h=1e-3):
    """미분방정식 해의 가중 평균을 부동소수로 따로 계산 (비교용, 인증 아님)"""
    연산자들, 횟수, 확률, 기준 = 입력
    d = H.판정틀()
    쌍 = d.연산자열(연산자들)
    구간 = d.분포전략(횟수, 확률) if d.독립시행(확률) else 골격.고정구간(횟수)
    n = len(구간) - 1
    마스크 = d.허용(골격.격자(n), 기준)
    합 = 분자 = 0.0
    for N in range(n + 1):
        if 마스크[N] and 구간[N] > 0:
            t = sum(w * math.exp(complex(z).real * h * N) * math.cos(complex(z).imag * h * N) for w, z in 쌍)
            합 += 구간[N]
            분자 += 구간[N] * t
    return 분자 / 합


def main():
    결과 = []

    def 검사(이름, 조건):
        결과.append((이름, bool(조건)))
        print(f"[{'통과' if 조건 else '실패'}] {이름}")

    입력들 = [([0, 2], 2000, 0.3, 6), ([0.5], 100, 0.5, 7), ([0, 1, 2], 500, 0.2, 10), ([1j], 300, 0.4, 3),
           ([-1, 0.5j], 1000, 0.25, 9)]
    기존 = [H.판정틀().판정(*일) for 일 in 입력들]

    # 기본 입력: 두 층 모두 증명
    ok, 최대폭, 최대차, 해안 = True, 0.0, 0.0, True
    for 일, v in zip(입력들, 기존):
        t = 범위(인증틀, (v - 1e-6, v + 1e-6))
        ok &= t.판정(*일) == v
        (lo, hi), (lo2, hi2) = t.층구간("식"), t.층구간("해")
        최대폭 = max(최대폭, (hi - lo) / max(1.0, abs(v)), (hi2 - lo2) / max(1.0, abs(v)))
        최대차 = max(최대차, max(lo - v, v - hi, 0.0) / max(1.0, abs(v)))   # 계산값이 의도한 식에서 벗어난 반올림 오차
        u = 참값(일)
        해안 &= lo2 - 1e-12 <= u <= hi2 + 1e-12                         # u도 부동소수라 반올림 여유를 둔다
    검사(f"기본 입력 5개: 두 층 모두 범위 안 → 증명, 구간 상대 폭 최대 {최대폭:.1e}", ok and 최대폭 < 1e-13)
    검사(f"식 층: 계산값과 의도한 식의 차이(반올림 오차) 상대 {최대차:.1e} ≤ 1e−12", 최대차 <= 1e-12)
    검사("해 층: 미분방정식 해 5개가 모두 인증 구간 안", 해안)

    # 걸음이 큰 조합
    일 = ([-1], 40, 0.5, 1)
    v = 큰걸음().판정(*일)
    u = 참값(일, h=0.05)
    print(f"      계산값 {v:.12f}, 참값 {u:.12f}, 차이 {abs(v - u):.1e}")
    선언 = 범위(큰걸음_선언, (v - 1e-9, v + 1e-9)).판정(*일)
    t = 범위(큰걸음_인증, (v - 1e-9, v + 1e-9))
    r = t.판정(*일)
    검사("큰 걸음, 계산값 근처: 선언한 폭은 증명, 인증은 해반례 (해가 범위 밖)",
         선언 == v and type(r) is C.해반례 and r.구간 == t.층구간("해"))
    lo2, hi2 = t.층구간("해")
    검사("큰 걸음: 해 층 구간이 참값을 감쌈 (참값 계산의 반올림 여유 1e−12)", lo2 - 1e-12 <= u <= hi2 + 1e-12)
    r = 범위(큰걸음_인증, (u - 1e-9, u + 1e-9)).판정(*일)
    검사("큰 걸음, 참값 근처: 의도한 식이 범위 밖 → 식반례 (앞 층 우선)", type(r) is C.식반례)
    r = 범위(큰걸음_인증, (min(u, v) - 1e-9, max(u, v) + 1e-9)).판정(*일)
    검사("큰 걸음, 두 값을 모두 담는 범위 → 증명", r == v)
    r = 범위(큰걸음_인증, (lo2 - 1, lo2)).판정(*일)                     # 위 끝이 해 구간 아래 끝과 같음 → 걸침
    검사("해 층이 경계에 걸치면 미결", lo2 < hi2 and type(r) is G.미결)
    r = 범위(큰걸음_해만, (u - 1e-9, u + 1e-9)).판정(*일)
    검사("층들 = (해,): 참값 근처 → 증명", r == v)

    # 허용 칸을 바꾼 조합은 인증, 집계를 바꾼 조합은 인증하지 않음
    일 = 입력들[0]
    v = V.해석M().판정(*일)
    t = 범위(해석인증틀, (v - 1e-6, v + 1e-6))
    검사("허용을 바꾼 조합(해석): 그 마스크로 두 층 인증 → 증명", t.판정(*일) == v)
    r = 범위(최빈인증틀, (-1e9, 1e9)).판정(*일)
    검사("집계를 바꾼 조합(최빈): 인증하지 않음 → (−∞, ∞) 미결", type(r) is G.미결 and r.구간 == C.인증구간M.인증불가)

    # 거부·기각·타입
    r = 범위(인증틀, (0, 1)).판정([0, 2], 100, 1.5, 7)
    검사("검문 거부는 그대로 (확률거부)", type(r).__name__ == "확률거부")
    r = 범위(인증틀, (0, 1)).판정([0, 2], 3, 1.0, 6)
    검사("골격의 기각은 그대로", isinstance(r, H.기각) and not isinstance(r, G.구간결과))
    검사("식반례·해반례는 반례를 상속 (HTTP 200, 처리기 상속)",
         issubclass(C.식반례, G.반례) and issubclass(C.해반례, G.반례)
         and V2.상태코드(C.식반례) == 200 and C.해반례.처리.__func__ is G.구간결과.처리.__func__)

    # raise 계수
    raise_횟수 = 0
    if hasattr(sys, "monitoring"):
        도구 = sys.monitoring.PROFILER_ID
        sys.monitoring.use_tool_id(도구, "인증구간")

        def 셈(*_):
            nonlocal raise_횟수
            raise_횟수 += 1

        sys.monitoring.register_callback(도구, sys.monitoring.events.RAISE, 셈)
        sys.monitoring.set_events(도구, sys.monitoring.events.RAISE)
    for 일, v in zip(입력들, 기존):
        범위(인증틀, (v - 1e-6, v + 1e-6)).판정(*일)
    for 범위값 in ((0.3725, 0.3726), (0.3724, 0.37243), (0.0, 1.0)):
        범위(큰걸음_인증, 범위값).판정([-1], 40, 0.5, 1)
    범위(인증틀, (0, 1)).판정([0, 2], 100, 1.5, 7)
    if hasattr(sys, "monitoring"):
        sys.monitoring.set_events(도구, 0)
        sys.monitoring.free_tool_id(도구)
    검사("증명·반례·미결·거부 9회 판정 동안 raise 0회", raise_횟수 == 0)

    db = 저장소.열기(os.path.join(여기, "판정.db"))
    try:
        저장소.저장(db, "인증구간검증", [(이름, 통과) for 이름, 통과 in 결과], 비우기=True)
    finally:
        db.close()
    통과 = sum(t for _, t in 결과)
    print(f"{통과}/{len(결과)} 통과")
    return 통과 == len(결과)


if __name__ == "__main__":
    raise SystemExit(0 if main() else 1)
