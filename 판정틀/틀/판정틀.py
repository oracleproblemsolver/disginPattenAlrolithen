"""판정틀 — 디자인 패턴 조합의 구현 틀 (엔진 위의 한 도메인: 미분방정식의 점화식 판정)

    function 판정(입력):
        입력 칸(사슬) → 검문             # 입구: 칸은 검사된 입력만 받는다         ← 어댑터·인터프리터·팩토리 메서드
        캐시 칸(하나)                    # 키는 틀이 만들고, 값은 틀이 봉인한다    ← 프록시
        for 미분연산자:                  # 점화식을 넣는다                        ← 연산자(사슬), 차수(하나)
            …
        if 독립시행:                     # 매개변수(적분구간)를 낳는다             ← 분포(하나), 허용(교집합)
            …
        try:
            return 종속변수              # 결과는 값                              ← 집계(하나), 관찰(모두)
        except 판정예외:                 # 실패도 값                              ← 기각처리(사슬)
            …

    function 일괄판정(항목들):           # 여러 판정 — 결과는 언제나 입력 순서     ← 실행(하나) 또는 가속(조합 시점 코드 생성)

판정기 = 판정틀 + 패턴들. 틀 자체가 맡는 패턴
    빌더 빌더().패턴(…).설정(…).만들기() · 프로토타입 복제() · 메멘토 스냅샷()/복원() · 이터레이터 차례로()
    비지터 방문(결과, 방문자) · 템플릿 메서드 판정 자체 (판정기는 판정을 고칠 수 없다 — 고치면 되돌리고 조합 거부)
"""
import math
import threading
from collections import Counter

import numpy as np

import 계산
from 틀 import 봉인
from 틀.결과 import (기각, 기준거부, 사건, 사건거부, 서로소아님, 연산자거부, 입력거부, 조합거부, 칸오류, 판정기록,
                   판정예외, 확률거부, 횟수거부)
from 틀.엔진 import 칸틀
from 틀.칸 import 계약, 보조칸, 실수, 유한, 정수, 칸들, 패턴, 수

_정수설정 = {"기본차수": (1, 24), "최대차수": (1, 24), "최대횟수": (1, 10 ** 7), "최대연산자": (1, 1024), "최대다시": (0, 10),
         "최대시행별": (1, 10 ** 5), "최대기준": (1, 2 ** 62)}
_실수설정 = {"최대연산자크기": (1.0, 1e12), "최대지수": (1.0, 709.0)}


def _상수들(P):
    본 = {}
    for c in reversed(P.__mro__):
        if c is object or not issubclass(c, 패턴) or c is 패턴:
            continue
        for k, v in vars(c).items():
            if not k.startswith("_") and k not in ("이름", "칸구현", "정의문제", "경고") and k not in 칸들 \
                    and k not in 보조칸 and not callable(v):
                본[k] = repr(v)
    return tuple(sorted(본.items()))


def 읽기전용(a):
    a.flags.writeable = False
    return a


class 판정틀(칸틀):
    """판정기 = 판정틀 + 패턴들.  class 내판정기(판정틀): 패턴들 = (최빈, 홀수, 관찰)"""
    칸표 = 칸들
    패턴기반 = 패턴
    계약 = 계약
    틀메서드 = ("판정", "일괄판정", "차례로", "복제", "스냅샷", "복원", "해부", "패턴")
    없음허용 = frozenset({"기각처리"})
    기본차수 = 2
    최대차수 = 12
    최대횟수 = 1_000_000
    최대연산자 = 64
    최대연산자크기 = 1e6
    최대기준 = 2 ** 62
    최대다시 = 3
    최대지수 = 700.0                     # |R|ᴺ 의 자연로그 상한 (float 범위)
    최대시행별 = 5000                    # 시행마다 확률이 다를 때의 횟수 상한 (분포 점화식이 n² 이므로)

    def __init_subclass__(cls, **kw):
        super().__init_subclass__(**kw)
        cls.지문 = (tuple((P.이름, P.순서, P.앞, P.뒤, _상수들(P)) for P in sorted(cls.패턴들, key=lambda P: getattr(P, "이름", "")))
                  if not cls.조합문제 else ()) + tuple((k, getattr(cls, k)) for k in list(_정수설정) + list(_실수설정))
        cls.가속가능 = (not cls.조합문제 and not any(P.성질 == "상태적" or P.상태범위 == "판정" for P in cls.패턴들)
                     and not cls._차례["실행"] and not cls._차례["캐시"])
        cls._생성 = None

    @classmethod
    def _도메인검사(cls):
        문제 = []
        패턴들 = cls.패턴들
        if any("캐시" in P.칸구현 for P in 패턴들) and any(P.성질 == "상태적" for P in 패턴들):
            문제.append("캐시와 상태적 패턴은 함께 쓸 수 없음 — 같은 입력의 값이 앞 판정에 따라 달라짐")
        병렬 = [P for P in 패턴들 if P.병렬]
        if 병렬 and any(P.성질 == "상태적" or P.상태범위 == "판정" or "캐시" in P.칸구현 for P in 패턴들):
            문제.append(f"병렬 실행({병렬[0].이름})은 상태적 패턴·판정 범위 상태·캐시와 함께 쓸 수 없음 — 판정끼리 상태를 나누게 됨")
        if any(P.병렬 and "실행" not in P.칸구현 for P in 패턴들):
            문제.append("병렬은 실행 칸을 채운 패턴만 선언")
        for k, (lo, hi) in _정수설정.items():
            v = getattr(cls, k)
            if not (정수(v) and lo <= v <= hi):
                문제.append(f"설정 {k} 는 {lo}~{hi} 의 정수 (받은 값 {v!r})")
        for k, (lo, hi) in _실수설정.items():
            v = getattr(cls, k)
            if not (실수(v) and lo <= v <= hi):
                문제.append(f"설정 {k} 는 {lo:g}~{hi:g} 의 실수 (받은 값 {v!r})")
        if 정수(cls.기본차수) and 정수(cls.최대차수) and cls.기본차수 > cls.최대차수:
            문제.append("기본차수가 최대차수보다 큼")
        return 문제

    def __init__(self, **주입):
        super().__init__(**주입)
        self._자물쇠 = threading.Lock()

    def _문제(self):
        return self._문제값(조합거부)

    def _부름(self, 칸, P, *인자):
        return 칸틀._부름(self, 칸, P, *인자, 칸오류=칸오류, 판정예외=판정예외)

    # ═══ 판정 한 번: 틀이 정한다 ═══
    def 판정(self, 연산자들, 횟수=None, 확률=None, 기준=None):
        검사 = 결과 = self._문제()
        if 결과 is None:
            검사, 결과 = self._계산((연산자들, 횟수, 확률, 기준))
            self._판정알림(검사, 결과)
        return 결과

    def _계산(self, 입력):
        """알림 없이 (검사, 결과) — 병렬 실행이 쓰는 부분 (상태를 바꾸는 패턴이 없는 조합에서만 병렬)"""
        for 나 in self._인스턴스.values():
            self._상태채우기(나, "판정")
        검사 = self._입구(입력)
        if isinstance(검사, 판정예외):
            return 검사, 검사
        캐시 = self._하나("캐시")
        return 검사, (self._캐시(캐시, 검사) if 캐시 else self._실행(*검사))

    # ── 입구 ──
    def _입구(self, 입력):
        try:
            for P in type(self)._차례["입력"]:
                입력 = self._부름("입력", P, 입력)
        except 판정예외 as e:
            return e
        return self._검문(*입력)

    def _검문(self, 연산자들, 횟수, 확률, 기준):
        if isinstance(연산자들, np.ndarray):
            연산자들 = tuple(연산자들.ravel()) if 연산자들.dtype.kind in "iufc" else ("배열",)
        목록 = list(연산자들) if isinstance(연산자들, (list, tuple)) else [연산자들]     # (가중, 수) 쌍은 목록 안에서만
        쌍들 = []
        for x in 목록:
            w, z = x if _가중쌍(x) else (1.0, x)
            if not (실수(w) and 수(z) and 유한(w) and 유한(z)):
                return 연산자거부("연산자", "유한한 수, (가중, 수) 쌍, 또는 그 목록이어야 함")
            쌍들.append((float(w), complex(z)))
        if not 0 < len(쌍들) <= self.최대연산자:
            return 연산자거부("연산자", f"연산자는 1~{self.최대연산자}개")
        if any(abs(z) > self.최대연산자크기 for _, z in 쌍들):
            return 연산자거부("연산자", f"크기가 {self.최대연산자크기:g} 를 넘음")
        if not (정수(횟수) and 1 <= 횟수 <= self.최대횟수):
            return 횟수거부("횟수", f"1 이상 {self.최대횟수} 이하의 정수여야 함")
        n = int(횟수)
        if isinstance(확률, np.ndarray):
            확률 = tuple(확률.ravel()) if 확률.dtype.kind in "iuf" else ("배열",)
        elif isinstance(확률, list):
            확률 = tuple(확률)
        if isinstance(확률, tuple):
            if len(확률) != n:
                return 확률거부("확률", f"시행별 확률은 횟수({n})만큼이어야 함 (받은 개수 {len(확률)})")
            if n > self.최대시행별:
                return 확률거부("확률", f"시행별 확률은 횟수 {self.최대시행별} 까지")
            if not all(실수(p) and math.isfinite(p) and 0 <= p <= 1 for p in 확률):
                return 확률거부("확률", "시행별 확률은 모두 0~1 사이의 실수여야 함")
            확률 = tuple(float(p) for p in 확률)
            if len(set(확률)) == 1:
                확률 = 확률[0]
        elif not (실수(확률) and math.isfinite(확률) and 0 <= 확률 <= 1):
            return 확률거부("확률", "0~1 사이의 실수 또는 시행별 확률 목록이어야 함")
        else:
            확률 = float(확률)
        if not (정수(기준) and 0 < abs(기준) <= self.최대기준):
            return 기준거부("기준", f"절댓값 1~{self.최대기준} 의 정수여야 함")
        return 쌍들, n, 확률, abs(int(기준))

    # ── 캐시: 키는 틀이 만들고, 값은 틀이 봉인한다 (적중마다 확인) ──
    def _캐시(self, P, 검사):
        쌍들, n, p, k = 검사
        키 = (type(self).지문, tuple(쌍들), n, p, k)

        def 계산하기():
            return 봉인._봉인(키, self._실행(*검사))
        try:
            봉 = self._부름("캐시", P, 키, 계산하기)
        except 판정예외 as e:
            return e
        결과 = 봉인._열기(봉, 키)
        if 결과 is None:
            return 칸오류("캐시", f"패턴 {P.이름}: 봉인이 맞지 않음 (다른 키의 값이거나 바뀐 값)", 패턴=P.이름)
        return 결과

    # ── 4단 ──
    def _준비(self, 쌍들, n, p, k):
        """for 미분연산자 + if 독립시행 — (점화, 분포, 차수, 쌍들). 실패는 판정예외 (부르는 쪽의 except 칸이 값으로)"""
        for P in type(self)._차례["연산자"]:
            쌍들 = self._부름("연산자", P, tuple(쌍들))            # 칸에는 튜플로 (제자리 수정 불가)
        if any(abs(z) > self.최대연산자크기 for _, z in 쌍들):
            raise 연산자거부("연산자", f"변환한 연산자의 크기가 {self.최대연산자크기:g} 를 넘음")
        P = self._하나("차수")
        m = self._부름("차수", P) if P else self.기본차수
        점화 = []
        for w, z in 쌍들:                                   # for 미분연산자: 점화식을 넣는다
            r, 분모 = 계산.파데(z / n, m)
            if abs(분모) < 1e-12 or not 유한(r):
                raise 연산자거부("연산자", f"z/n = {z / n:.3g} 가 파데({m},{m}) 분모의 근에 너무 가까움")
            if abs(r) > 1 and n * math.log(abs(r)) > self.최대지수:
                raise 연산자거부("연산자", "R(z/n)ᴺ 이 float 범위를 넘음")
            점화.append((w, r))
        if isinstance(p, tuple) or 0 < p < 1:                # if 독립시행: 매개변수(적분구간)를 낳는다
            P = self._하나("분포")
            분포 = self._부름("분포", P, n, p) if P else (계산.포아송이항(p) if isinstance(p, tuple) else 계산.이항(n, p))
        else:
            분포 = 계산.한점(n, round(p * n))
        return 점화, 분포, m, 쌍들

    def _실행(self, 쌍들, n, p, k):
        점화 = 분포 = None
        try:
            점화, 분포, _, _ = self._준비(쌍들, n, p, k)
            결과 = self._종속변수(점화, 분포, n, k)          # try: return 종속변수
        except 판정예외 as e:                                 # except 판정예외: 실패도 값
            결과 = e
        except Exception as e:                                # noqa: BLE001 — 틀 자체의 결함도 밖으로 던지지 않는다
            결과 = 칸오류("틀", f"틀 내부: {type(e).__name__}")
        return self._기각처리(결과, 점화, 분포, n, [self.최대다시])

    def _구간(self, n, k):
        N = 읽기전용(np.arange(n + 1))                      # 칸에 넘기는 배열은 읽기 전용
        허용 = 계산.서로소(N, k)
        for P in type(self)._차례["허용"]:
            허용 = 허용 & self._부름("허용", P, N, k)
        return 허용

    def _해(self, 점화, n):
        N = np.arange(n + 1)
        return sum(w * np.power(r, N).real for w, r in 점화)

    def _행값(self, 분포, 허용, 해, k, n):
        """분포 한 행 → 값. 순차와 가속이 같은 함수를 쓰므로 값이 마지막 자리까지 같다."""
        가중 = 분포 * 허용
        합 = 가중.sum()
        if 합 <= 0:
            raise 서로소아님("기준", f"기준 {k} 과 서로소인 길이 없음", 기준=k, 횟수=n)
        가중 = 가중 / 합
        P = self._하나("집계")
        return self._부름("집계", P, 읽기전용(가중), 해) if P else float(가중 @ 해)

    def _종속변수(self, 점화, 분포, n, k):
        return self._행값(분포, self._구간(n, k), 읽기전용(self._해(점화, n)), k, n)

    def _기각처리(self, 결과, 점화, 분포, n, 남은):
        if not isinstance(결과, 기각) or isinstance(결과, 입력거부):
            return 결과

        def 다시(새기준):                                    # 틀이 횟수를 센다 (판정마다 새 예산)
            if not (정수(새기준) and 0 < 새기준 <= self.최대기준):
                return 기준거부("기준", "다시 판정할 기준이 1 이상의 정수가 아님")
            if 남은[0] <= 0 or 점화 is None:
                return 결과
            남은[0] -= 1
            try:
                r = self._종속변수(점화, 분포, n, int(새기준))
            except 판정예외 as e:
                r = e
            return self._기각처리(r, 점화, 분포, n, 남은)

        for P in type(self)._차례["기각처리"]:
            try:
                v = self._부름("기각처리", P, 결과.복사(), 다시)
            except 판정예외 as e:
                return e
            if v is not None:
                return v
        return 결과

    def _판정알림(self, 검사, 결과):
        if 검사 is None or isinstance(검사, 판정예외):
            return
        쌍들, n, p, k = 검사
        self._알림("관찰", 판정기록(tuple(쌍들), n, p, k, 결과.복사() if isinstance(결과, 판정예외) else 결과))

    # ═══ 여러 판정 ═══
    def _한항목(self, x):
        if isinstance(x, 사건):
            return 사건거부("사건", f"사건 '{x.종류}' 를 처리할 실행 패턴이 없음")
        return self.판정(*x) if isinstance(x, tuple) else self.판정(x)

    def 일괄판정(self, 항목들, 프로세스=1):
        """항목들: (연산자, 횟수, 확률, 기준) 튜플 · 날 입력 하나 · 사건. 결과는 입력 순서 그대로.
        프로세스 > 1 이고 가속 가능한 조합이면 프로세스 병렬 (GIL 밖)."""
        항목들 = list(항목들)
        문제 = self._문제()
        if 문제 is not None:
            return [문제.복사() for _ in 항목들]
        if 정수(프로세스) and 프로세스 > 1 and type(self).가속가능:
            from 틀 import 격리
            return 격리.병렬일괄(self, 항목들, int(프로세스))
        P = self._하나("실행")
        if P is not None:
            return self._실행패턴(P, 항목들)
        if type(self).가속가능:
            from 틀 import 가속
            return 가속.일괄(self, 항목들)
        return [self._한항목(x) for x in 항목들]

    def _실행패턴(self, P, 항목들):
        횟수, 자물쇠, 검사들 = Counter(), threading.Lock(), {}

        def 판정(i, 입력=None):
            if not (정수(i) and 0 <= i < len(항목들)) or (입력 is None and isinstance(항목들[i], 사건)):
                return 칸오류("실행", f"패턴 {P.이름}: 없는 항목 {i!r} 을 판정하려 함", 패턴=P.이름)
            with 자물쇠:
                횟수[i] += 1
            x = 항목들[i] if 입력 is None else 입력
            if not P.병렬:
                return self._한항목(x)
            if isinstance(x, 사건):                            # 병렬: 계산만 하고 알림은 끝난 뒤 입력 순서로
                return 사건거부("사건", "병렬 실행은 사건을 처리하지 않음")
            문제 = self._문제()
            if 문제 is not None:
                return 문제
            검사, r = self._계산(x if isinstance(x, tuple) else (x, None, None, None))
            with 자물쇠:
                검사들[i] = 검사
            return r
        try:
            나온 = self._부름("실행", P, tuple(항목들), 판정)
        except 판정예외 as e:
            return [e.복사() for _ in 항목들]
        기대 = {i for i, x in enumerate(항목들) if not isinstance(x, 사건)}
        if (set(횟수) != 기대 or any(c != 1 for c in 횟수.values())
                or any(나온[i] is None for i in 기대)
                or any(isinstance(나온[i], float) for i in range(len(항목들)) if i not in 기대)):
            e = 칸오류("실행", f"패턴 {P.이름}: 판정 항목마다 정확히 한 번 판정해야 함 (사건 자리는 None 또는 판정예외)",
                     패턴=P.이름)
            return [e.복사() for _ in 항목들]
        for i in sorted(검사들):                               # 병렬 실행의 알림: 입력 순서로
            self._판정알림(검사들[i], 나온[i])
        return 나온

    def 차례로(self, 항목들):
        """이터레이터: 필요한 만큼만 판정하는 지연 반복"""
        for x in 항목들:
            문제 = self._문제()
            yield 문제 if 문제 is not None else self._한항목(x)

    def 복원(self, 떠둔):
        """스냅샷의 상태로 되돌린다. 다른 판정기의 스냅샷이면 조합거부를 값으로."""
        return None if self._복원(떠둔) else 조합거부("스냅샷", "이 판정기 클래스의 스냅샷이 아님")

    # ═══ 부수 확인용: 판정의 중간값 (인증구간이 쓴다) ═══
    def 해부(self, 연산자들, 횟수=None, 확률=None, 기준=None):
        """관찰·캐시·기각처리 없이 중간값만: {쌍들, n, k, 차수, 분포, 허용} 또는 판정예외"""
        문제 = self._문제()
        if 문제 is not None:
            return 문제
        검사 = self._입구((연산자들, 횟수, 확률, 기준))
        if isinstance(검사, 판정예외):
            return 검사
        _, n, p, k = 검사
        try:
            점화, 분포, m, 쌍들 = self._준비(*검사)
            허용 = self._구간(n, k)
            if (분포 * 허용).sum() <= 0:
                return 서로소아님("기준", f"기준 {k} 과 서로소인 길이 없음", 기준=k, 횟수=n)
            return {"쌍들": 쌍들, "n": n, "k": k, "차수": m, "분포": 분포, "허용": 허용}
        except 판정예외 as e:
            return e


def _가중쌍(x):
    return isinstance(x, tuple) and len(x) == 2 and 실수(x[0]) and 수(x[1])


판정틀.지문 = tuple((k, getattr(판정틀, k)) for k in list(_정수설정) + list(_실수설정))
판정틀.가속가능 = True
판정틀._생성 = None


def 조합(*패턴들, 이름=None, **설정):
    """패턴들로 판정기 클래스를 만든다. 규칙을 어기면 그 클래스의 판정이 조합거부를 값으로 돌려준다."""
    return 빌더().패턴(*패턴들).설정(**설정).이름(이름).만들기()


class 빌더:
    """빌더: 판정기를 단계별로 조립한다. 잘못된 단계는 만든 판정기의 조합문제로 남는다 (raise 없음)."""

    def __init__(self, 틀클래스=판정틀):
        self._틀, self._패턴, self._설정, self._이름, self._문제 = 틀클래스, [], {}, None, []

    def 패턴(self, *패턴들):
        self._패턴.extend(패턴들)
        return self

    def 설정(self, **설정):
        for k, v in 설정.items():
            if k in _정수설정 or k in _실수설정:
                self._설정[k] = v
            else:
                self._문제.append(f"모르는 설정 {k!r} (설정: {', '.join(list(_정수설정) + list(_실수설정))})")
        return self

    def 이름(self, 이름):
        self._이름 = 이름
        return self

    def 만들기(self):
        이름 = self._이름 or "판정기_" + "_".join(getattr(P, "이름", "?") for P in self._패턴)
        return type(이름, (self._틀,), {"패턴들": tuple(self._패턴), "_빌더문제": tuple(self._문제), **self._설정})

