"""훅 호출 없이 빠르게: 두 가지 아키텍처

1) 조합 시점 특수화 (`특수화`)
   조합 클래스가 만들어지는 순간, 재정의되지 않은 칸은 기본 코드를 본문에 직접 펼쳐 넣은
   4단 형식 `판정` 함수를 한 번 생성(exec)해 클래스에 붙인다. 호출마다 하던 훅 조회·효과 요청이 사라진다.
   재정의된 칸만 그대로 호출한다. 인스턴스에 칸을 덮어쓴 경우(데코레이터 등)는 자동으로 일반 경로로 간다.

2) 일괄 판정 (`일괄판정`)
   같은 (구간 길이, 기준, 연산자열)인 판정들을 묶어 분포 행렬 D(G×(n+1)) 하나로 만들고
   값 = (D∘마스크) @ 해 / 합  을 행렬 곱 한 번으로 계산한다.
   조건: 판정 사이에 설정(차수 등)이 바뀌지 않는 조합. 상태 패턴처럼 결과가 다음 판정에 영향을 주면 순차로 돈다.
   기록·녹화(효과기록 칸), 최빈(일괄집계 칸), 프록시(중복 제거), 작업자풀(묶음을 단계 작업으로)과는 함께 쓸 수 있다.
"""
import numpy as np

import 골격 as H

_슬롯 = ("요청", "연산자열", "독립시행", "종속변수", "허용", "해", "집계", "예외처리")
_기본 = H.골격틀


def _재정의(cls, 이름):
    return getattr(cls, 이름) is not getattr(_기본, 이름)


def 생성소스(cls):
    """조합 클래스에 맞춘 판정 함수의 소스. 기본 칸은 펼치고, 재정의된 칸만 호출한다."""
    요청기본 = not _재정의(cls, "요청")
    점화기본 = 요청기본 and cls.점화식효과 is H.점화식요청
    시행기본 = 요청기본 and cls.시행효과 is H.시행
    통지기본 = 요청기본 and cls.통지효과 is H.통지

    줄 = ["def 판정(self, 연산자들, 횟수, 확률, 기준):",
         "    if not _슬롯.isdisjoint(self.__dict__):            # 인스턴스가 칸을 덮어썼으면 일반 경로",
         "        return _일반(self, 연산자들, 횟수, 확률, 기준)"]
    # ── for 미분연산자 ──
    if _재정의(cls, "연산자열"):
        줄.append("    쌍들 = self.연산자열(연산자들)")
    else:
        줄.append("    쌍들 = [(1.0, z) for z in 연산자들] if isinstance(연산자들, (list, tuple)) else ((1.0, 연산자들),)")
    줄.append("    점화식 = []")
    줄.append("    for 미분연산자 in 쌍들:                                # 점화식을 넣는다")
    if 점화기본:
        줄 += ["        w, z = 미분연산자",
               "        r, φ = _파데(z * self.h, self.차수)",
               "        점화식.append((w, r, φ))"]
    else:
        줄.append("        점화식.append(self.요청(self.점화식효과, 미분연산자))")
    # ── if 독립시행 ──
    if _재정의(cls, "독립시행"):
        줄.append("    if self.독립시행(확률):                              # 매개변수(적분구간)를 낳는다")
    else:
        줄.append("    if isinstance(확률, tuple) or (확률 is not None and 확률 != 1.0):   # 매개변수(적분구간)를 낳는다")
    줄.append("        구간 = self.분포전략(횟수, 확률)" if 시행기본 else "        구간 = self.요청(self.시행효과, 횟수, 확률)")
    줄 += ["    else:", "        구간 = _고정구간(횟수)"]
    # ── try: return 종속변수 ──
    줄.append("    try:")
    if _재정의(cls, "종속변수"):
        줄.append("        return self.종속변수(점화식, 구간, 기준)          # 적분구간 길이 N과 기준이 서로소(gcd = 1)인 칸만 허용")
    else:
        줄 += ["        n = len(구간) - 1",
               "        N = _격자(n)"]
        줄.append("        가중 = 구간 * self.허용(N, 기준)" if _재정의(cls, "허용")
                 else "        가중 = 구간 * _서로소_마스크(n, 기준)            # 적분구간 길이 N과 기준이 서로소(gcd = 1)인 칸만 허용")
        줄 += ["        합 = float(가중.sum())",
               "        if 합 < 1e-12:",
               "            return self.요청(self.기각효과, 기준, n, 점화식, 구간)"]
        if _재정의(cls, "해"):
            줄.append("        해 = self.해(점화식, N)")
        else:
            줄 += ["        해 = None",
                   "        for w, r, φ in 점화식:",
                   "            항 = _np.cos(N * φ)",
                   "            if r != 1.0:",
                   "                항 *= r ** N",
                   "            if w != 1.0:",
                   "                항 *= w",
                   "            해 = 항 if 해 is None else 해 + 항"]
        줄.append("        값 = self.집계(가중 / 합, 해)" if _재정의(cls, "집계") else "        값 = float(가중 @ 해) / 합")
        if 통지기본:
            줄 += ["        for 구독자 in self.구독자들:", "            구독자(값)"]
        else:
            줄.append("        self.요청(self.통지효과, 값)")
        줄.append("        return 값")
    # ── except ──
    줄 += ["    except _판정예외 as e:",
           "        return self.예외처리(e)                          # 판정예외만 — 기각·거부는 값으로 돌아온다"]
    return "\n".join(줄)


_특수캐시 = {}


def 특수화(cls):
    """같은 믹스인 조합이면 생성 결과를 재사용한다(생성 비용은 조합당 한 번)."""
    키 = (cls.__bases__, tuple(sorted(k for k in cls.__dict__ if not k.startswith("__"))))
    if 키 in _특수캐시:
        return _특수캐시[키]
    _특수캐시[키] = 결과 = _특수화(cls)
    return 결과


검사기록 = {}                                        # 조합 이름 → 생성검사 위반 목록 (비어 있으면 통과)


def _특수화(cls):
    from 보안.생성검사 import 검사
    소스 = 생성소스(cls)
    위반 = 검사(소스)
    검사기록[cls.__name__] = 위반
    if 위반:                                          # 검사에 걸리면 exec 하지 않고 훅 경로 그대로
        return cls
    이름공간 = {"_슬롯": frozenset(_슬롯), "_일반": _기본.판정, "_파데": H.파데, "_고정구간": H.고정구간,
             "_격자": H.격자, "_서로소_마스크": H.서로소_마스크, "_np": np, "_판정예외": H.판정예외}
    exec(compile(소스, f"<특수화:{cls.__name__}>", "exec"), 이름공간)
    # 생성 함수는 판정틀 바로 위의 새 기반(특수틀)에 둔다 → 믹스인이 재정의한 판정(super() 호출)도 그대로 동작
    특수틀 = type("특수틀", (_기본,), {"판정": 이름공간["판정"]})
    return type(cls.__name__ + "_특수", (cls, 특수틀), {"생성소스": 소스})


def _해시가능(일):
    """원본 입력이 수·튜플로만 이루어졌는가 (list·배열이 섞이면 세션 검문 재사용을 하지 않는다)."""
    for x in 일:
        if isinstance(x, tuple):
            if not all(isinstance(y, (int, float, complex)) for y in x):
                return False
        elif not isinstance(x, (int, float, complex)) or isinstance(x, bool):
            return False
    return True


def 일괄가능(d):
    """일괄 경로를 써도 순차와 결과가 같은 조합인가."""
    c = type(d)
    if not getattr(d, "일괄가능", True) or not frozenset(_슬롯).isdisjoint(d.__dict__):
        return False
    if any(_재정의(c, s) for s in ("독립시행", "종속변수", "예외처리")):
        return False
    if _재정의(c, "요청") and not hasattr(c, "효과기록"):        # 요청을 기록 외 용도로 바꾼 조합
        return False
    if _재정의(c, "집계") and not hasattr(c, "일괄집계"):
        return False
    return True


def 일괄판정(d, 일들, 작업자수=1, 프록시=False):
    """같은 (연산자, 횟수, 기준)끼리 묶어 행렬 곱 한 번.
    결과·기록·통지는 입력 순서 그대로 남긴다. 일괄이 안 되는 조합이면 None (호출한 쪽이 원래 경로로)."""
    if not 일괄가능(d):
        return None
    c = type(d)
    기록함 = getattr(d, "효과기록", None) if _재정의(c, "요청") else None
    점화기본 = d.점화식효과 is H.점화식요청 or 기록함 is not None and d.점화식효과 is H.점화식요청

    # ⓪ 보안 검문: 일괄 경로도 개별 판정과 같은 입구 검사를 거친다.
    #    같은 원본 입력은 이 호출 안에서만 한 번 검문한다(세션 한정 — 호출이 끝나면 버려지는 지역 변수).
    #    판정 사이에 설정이 바뀌지 않는 조합만 여기 오므로(일괄가능) 세션 안에서 검문 결과는 바뀌지 않는다.
    원래 = 일들
    검문 = getattr(d, "검문", None)
    일들, 거부, 세션검문 = [], {}, {}
    if 기록함 is not None:
        d.효과기록 = lambda t, 값: None                 # 거부 기록은 ③에서 입력 순서대로 남긴다
    for i, 일 in enumerate(원래):
        if 검문 is not None:
            키 = 일 if _해시가능(일) else None
            r = 세션검문.get(키) if 키 is not None else None
            if r is None:
                r = 검문(*일)
                if 키 is not None:
                    세션검문[키] = r
            if isinstance(r, H.기각):
                거부[i] = r
                일들.append(None)
                continue
            일 = r
        z = tuple(일[0]) if isinstance(일[0], list) else 일[0]
        일들.append((z,) + tuple(일[1:]))

    if 기록함 is not None:
        del d.효과기록
    del 세션검문                                        # 세션 종료: 검문 결과를 남기지 않는다

    # ① 묶기 (같은 입력은 한 번만 계산)
    고유, 묶음 = {}, {}
    for 일 in 일들:
        if 일 is None:
            continue
        z, n, p, k = 일
        if 일 in 고유 or not (isinstance(p, float) and 0.0 < p < 1.0):
            continue
        고유[일] = None
        묶음.setdefault((z, n, k), []).append(일)

    # ② 묶음별 행렬 곱 (작업자수 > 1 이면 묶음을 단계 작업으로 나눠 점화식 스케줄)
    def 묶음계산(키):
        z, n, k = 키
        쌍들 = d.연산자열(z)
        점화식 = [d.점화식효과.처리(d, 쌍) for 쌍 in 쌍들]
        N = H.격자(n)
        마스크 = d.허용(N, k)
        해 = d.해(점화식, N)
        목록 = 묶음[키]
        D = np.stack([d.분포전략(n, 일[2]) for 일 in 목록]) * 마스크
        합 = D.sum(axis=1)
        정상 = 합 >= 1e-12
        if _재정의(c, "집계"):
            값 = d.일괄집계(D / np.where(정상, 합, 1.0)[:, None], 해)
        else:
            값 = (D @ 해) / np.where(정상, 합, 1.0)
        for j, 일 in enumerate(목록):
            고유[일] = (float(값[j]), 쌍들) if 정상[j] else None

    키들 = list(묶음)
    if 작업자수 > 1:
        대기 = list(reversed(키들))

        class _작업자(H.작업):
            def 한단계(self, 환):
                if not 대기:
                    return H.끝
                묶음계산(대기.pop())
                return H.진행

        H.스케줄([_작업자() for _ in range(작업자수)], H.점화식_차례(작업자수), None)
    else:
        for 키 in 키들:
            묶음계산(키)

    # ③ 입력 순서대로: 기록·통지 재현, 일괄로 못 한 것은 개별 판정
    결과, 본 = [], set()
    for i, 일 in enumerate(일들):
        if 일 is None:
            if 기록함 is not None:
                기록함(type(거부[i]), (거부[i].항목, 거부[i].사유) if hasattr(거부[i], "항목") else ())
            결과.append(거부[i])
            continue
        r = 고유.get(일)
        if r is None:
            if 프록시 and 일 in 본:
                결과.append(결과[[i for i, x in enumerate(일들) if x == 일][0]])
                continue
            결과.append(d.판정(*일))
        else:
            값, 쌍들 = r
            if not (프록시 and 일 in 본):
                if 기록함 is not None:                 # 순차 경로와 같은 효과 타입으로 기록
                    for 쌍 in 쌍들:
                        기록함(d.점화식효과, (쌍,))
                    기록함(d.시행효과, (일[1], 일[2]))
                    기록함(d.통지효과, (값,))
                d.통지효과.처리(d, 값)                    # 격리통지 등 통지 칸의 정책을 그대로 따름
            결과.append(값)
        본.add(일)
    return 결과
