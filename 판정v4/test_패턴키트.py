"""패턴키트 검증 — 패턴을 '만드는 쪽'의 토대가 제대로 동작하는지 본다

  1 기존 패턴 9개: 정의검사 통과, 등록, 검증(사전·사후) 통과
  2 정의 시점 검사가 막는 것: 선언 누락, 협력 깨짐(super 누락), 공유 상태, 알 수 없는 칸·성질 → 등록거부
    의도 표시(@의도된_재정의, 공유_허용)는 통과
  3 기준 없는 사후 검사가 잡는 것 (정의검사를 통과한 패턴): 세션 독립, 투명성, 순서 불변(소스를 못 읽는 패턴), 격리, 재현,
    가속 일치(일괄집계가 집계와 다름), 입구 계약(수 하나만 가정한 칸), 명세 위반, 명세 없음 경고
  4 키트로 만든 예시 패턴(중앙값): 검증 통과, 최빈과 같이 쓸 수 없음, 가속 일괄 = 순차, 인증구간으로 증명
  5 뼈대 생성기: 만든 뼈대가 고치기 전부터 정의검사·검증을 통과
결과는 판정.db 의 패턴키트검증 테이블에 key → value로 남긴다.
"""
import importlib.util
import os
import sys
import tempfile
import textwrap

여기 = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, 여기)

import 가속  # noqa: E402
import 인증구간 as C  # noqa: E402
import 새패턴  # noqa: E402
import 패턴키트 as K  # noqa: E402
from 보안 import 저장소  # noqa: E402
from 조합 import 믹스인 as V  # noqa: E402
from 키트패턴.중앙값 import 중앙값M  # noqa: E402

_임시 = tempfile.mkdtemp(prefix="패턴키트_")


def 모듈(이름, 소스):
    """시험용 패턴을 실제 파일로 써서 가져온다 (실제 코드처럼 소스를 읽을 수 있게)"""
    경로 = os.path.join(_임시, f"{이름}.py")
    with open(경로, "w", encoding="utf-8") as f:
        f.write(textwrap.dedent(소스))
    spec = importlib.util.spec_from_file_location(이름, 경로)
    m = importlib.util.module_from_spec(spec)
    sys.modules[이름] = m
    spec.loader.exec_module(m)
    return m


def main():
    결과 = []

    def 검사(이름, 조건):
        결과.append((이름, bool(조건)))
        print(f"[{'통과' if 조건 else '실패'}] {이름}")

    # 1 기존 패턴
    검사("기존 패턴 9개 모두 정의검사 통과·등록",
         all(not c.정의문제 and K.등록부.get(f) is c for f, c in V.믹스인.items()))
    보고들 = {f: K.검증(c, 짝들=list(V.믹스인.values())) for f, c in V.믹스인.items()}
    검사("기존 패턴 9개 모두 검증 통과 (사전·사후·명세), 경고 없음",
         all(b["통과"] and not b["경고"] for b in 보고들.values()))
    검사("해석·소수는 같이 쓸 수 없음으로 보고", "소수" in 보고들["해석"]["같이쓸수없음"])

    # 2 정의 시점 검사
    m = 모듈("정의시험", '''
        import numpy as np
        import 패턴키트 as K
        from 조합.믹스인 import 기록틀
        from 조합.형제가림 import 의도된_재정의

        @K.패턴("선언누락")
        class 선언누락M(K.패턴M):
            칸 = ("허용",)
            def 허용(self, N, 기준):
                return super().허용(N, 기준)
            def 집계(self, 가중, 해):                 # 칸에 집계가 없다
                return float(가중 @ 해)

        @K.패턴("협력깨짐")
        class 협력깨짐M(기록틀):
            def 효과기록(self, t, 값):               # super().효과기록 을 부르지 않는다
                pass

        @K.패턴("공유")
        class 공유M(K.패턴M):
            칸 = ("구독자",)
            모음 = []
            def __init__(self, **kw):
                super().__init__(**kw)
                self.구독자들.append(self.모음.append)

        @K.패턴("공유허용")
        class 공유허용M(K.패턴M):
            칸 = ("구독자",)
            공유_허용 = ("표",)
            표 = {}

        @K.패턴("의도")
        class 의도M(K.패턴M):
            칸 = ("허용",)
            def 허용(self, N, 기준):
                return super().허용(N, 기준)
            @의도된_재정의
            def 집계(self, 가중, 해):
                return super().집계(가중, 해)

        @K.패턴("이상한")
        class 이상한M(K.패턴M):
            칸 = ("없는칸",)
            성질 = "반쯤투명"
    ''')
    검사("선언 누락: 칸에 없는 집계를 재정의 → 등록거부",
         any("선언 누락: '집계'" in p for p in m.선언누락M.정의문제) and "선언누락" not in K.등록부)
    검사("협력 깨짐: 효과기록이 super로 잇지 않음 → 등록거부",
         any("협력 깨짐: '효과기록'" in p for p in m.협력깨짐M.정의문제) and m.협력깨짐M.등록거부)
    검사("공유 상태: 클래스 몸체의 리스트 → 등록거부", any("공유 상태: '모음'" in p for p in m.공유M.정의문제))
    검사("공유_허용으로 일부러 나눠 쓰면 통과", not m.공유허용M.정의문제 and K.등록부.get("공유허용") is m.공유허용M)
    검사("@의도된_재정의 이면 선언 누락이 아님", not m.의도M.정의문제)
    검사("알 수 없는 칸·성질 → 등록거부",
         len(m.이상한M.정의문제) == 2 and "이상한" not in K.등록부)

    # 3 기준 없는 사후 검사 (정의검사는 통과하는 패턴들)
    m = 모듈("사후시험", '''
        import random
        import numpy as np
        import 패턴키트 as K

        전역기록 = []

        @K.패턴("세는")
        class 세는M(K.패턴M):                          # 무상태라 선언했지만 판정마다 가중치가 바뀐다
            칸 = ("연산자열",)
            def __init__(self, **kw):
                super().__init__(**kw)
                self.횟수 = 0
            def 연산자열(self, 연산자들):
                self.횟수 += 1
                return [(w * (1 + self.횟수 * 1e-3), z) for w, z in super().연산자열(연산자들)]

        @K.패턴("가짜투명")
        class 가짜투명M(K.패턴M):                      # 투명이라 선언했지만 값을 바꾼다
            칸 = ("연산자열",)
            성질 = "투명"
            def 연산자열(self, 연산자들):
                return [(w * 1.01, z) for w, z in super().연산자열(연산자들)]

        @K.패턴("전역")
        class 전역M(K.패턴M):                          # 모듈 전역 리스트에 값을 쌓는다
            칸 = ("구독자",)
            성질 = "투명"
            def __init__(self, **kw):
                super().__init__(**kw)
                self.구독자들.append(전역기록.append)

        @K.패턴("일괄어긋남")
        class 일괄어긋남M(K.패턴M):                    # 일괄집계가 집계와 다른 규칙 (가속 경로만 틀림)
            칸 = ("집계",)
            def 집계(self, 가중, 해):
                return float(해[int(np.argmax(가중))])
            def 일괄집계(self, 가중행렬, 해):
                return 해[np.argmin(가중행렬, axis=1)]
            def 명세_고름(self):
                """가중이 가장 큰 길이의 해를 고른다"""
                return True

        @K.패턴("명세위반")
        class 명세위반M(K.패턴M):                      # 홀수만 허용한다고 약속했지만 짝수도 허용
            칸 = ("허용",)
            def 허용(self, N, 기준):
                return np.gcd(N, 기준) == 1
            def 명세_홀수(self):
                """홀수 길이만 허용한다"""
                return not self.허용(np.arange(20), 1)[::2].any()

        @K.패턴("무명세")
        class 무명세M(K.패턴M):
            칸 = ("허용",)
            def 허용(self, N, 기준):
                return super().허용(N, 기준)

        @K.패턴("수하나만")
        class 수하나만M(K.패턴M):                      # 연산자 목록을 받는 계약을 모르고 수 하나만 가정
            칸 = ("연산자열",)
            def 연산자열(self, z):
                return [(0.5, z), (0.5, z.conjugate()), (1.0, -0.5 + 0j)]
            def 명세_켤레(self):
                """z와 켤레를 반씩"""
                return True

        @K.패턴("무작위")
        class 무작위M(K.패턴M):
            칸 = ("연산자열",)
            def 연산자열(self, 연산자들):
                return [(w * (1 + random.random() * 1e-3), z) for w, z in super().연산자열(연산자들)]
    ''')
    작은 = K.기본작업[:30]
    b = K.검증(m.세는M, 짝들=[], 작업들=작은)
    검사("세션 독립: 판정마다 상태가 남는 '무상태' 패턴", any(x["검사"] == "세션 독립" for x in b["사후"]))
    b = K.검증(m.가짜투명M, 짝들=[], 작업들=작은)
    검사("투명성: 값을 바꾸는 '투명' 패턴", any(x["검사"] == "투명성" for x in b["사후"]))
    b = K.검증(m.전역M, 짝들=[], 작업들=작은)
    검사("격리: 모듈 전역에 쌓는 패턴", any(x["검사"] == "격리" for x in b["사후"]))
    b = K.검증(m.일괄어긋남M, 짝들=[], 작업들=작은)
    검사("가속 일치: 일괄집계가 집계와 다른 규칙", any(x["검사"] == "가속 일치" for x in b["사후"]))
    b = K.검증(m.명세위반M, 짝들=[], 작업들=작은)
    검사("명세: 스스로 약속한 의도(홀수만)를 어김", any(x["검사"] == "명세" and "명세_홀수" in x["내용"] for x in b["사후"]))
    b = K.검증(m.무명세M, 짝들=[], 작업들=작은)
    검사("명세 없음: 값을 바꾸는 패턴은 통과하되 경고", b["통과"] and any("명세 없음" in w for w in b["경고"]))
    b = K.검증(m.수하나만M, 짝들=[], 작업들=작은)
    검사("입구 계약: 연산자 목록을 받지 못하는 칸 (기본 작업만으로는 안 보임)",
         [x["검사"] for x in b["사후"]] == ["입구 계약"])
    b = K.검증(m.무작위M, 짝들=[], 작업들=작은)
    검사("재현: 실행마다 값이 다른 패턴", any(x["검사"] == "재현" for x in b["사후"]))
    # 소스를 읽을 수 없는 패턴 (생성된 코드): 형제가림이 판단하지 못해도 순서 불변이 잡는다
    ns = {"K": K}
    exec(compile(textwrap.dedent('''
        class 앞M(K.패턴M):
            칸 = ("허용",)
            def _보정(self, N):
                return N % 2 == 1
            def 허용(self, N, 기준):
                return super().허용(N, 기준) & self._보정(N)
        class 뒤M(K.패턴M):
            칸 = ("연산자열",)
            def _보정(self, N):
                return N % 3 == 1
            def 연산자열(self, 연산자들):
                return super().연산자열(연산자들)
    '''), "<생성된 코드>", "exec"), ns)
    b = K.검증(ns["앞M"], 짝들=[ns["뒤M"]], 작업들=작은)
    검사("순서 불변: 소스를 못 읽는 두 패턴이 보조 메서드를 서로 가림",
         not b["같이쓸수없음"] and any(x["검사"] == "순서 불변" for x in b["사후"]))

    # 4 키트로 만든 예시 패턴
    b = K.검증(중앙값M, 짝들=list(V.믹스인.values()))
    검사("중앙값: 검증 통과, 최빈과는 같이 쓸 수 없음", b["통과"] and "최빈" in b["같이쓸수없음"])
    cls = 가속.특수화(type("조합_중앙값", (중앙값M,), {}))
    일들 = [(2j, 2000, p, 7) for p in (0.1, 0.3, 0.5, 0.7, 0.9)]
    검사("중앙값: 가속 일괄 판정 = 순차 판정", 가속.일괄판정(cls(), 일들) == [cls().판정(*일) for 일 in 일들])
    t = type("인증_중앙값", (C.인증구간M, 중앙값M), {})()
    v = 중앙값M().판정(*일들[0])
    t.허용범위 = (v - 1e-9, v + 1e-9)
    검사("중앙값·최빈(선택형 집계): 인증구간으로 증명",
         t.판정(*일들[0]) == v and type(C.인증구간M.인증불가) is tuple
         and (lambda d: (setattr(d, "허용범위", (V.최빈M().판정(*일들[0]) - 1e-9, V.최빈M().판정(*일들[0]) + 1e-9)),
                         d.판정(*일들[0]) == V.최빈M().판정(*일들[0]))[1])(type("인증_최빈", (C.인증구간M, V.최빈M), {})()))

    # 5 뼈대 생성기
    폴더 = os.path.join(_임시, "뼈대")
    코드 = 새패턴.main(["뼈대시험", "--칸", "집계", "허용", "구독자", "차수", "--성질", "무상태", "--폴더", 폴더])
    m = 모듈("뼈대시험", open(os.path.join(폴더, "뼈대시험.py"), encoding="utf-8").read())
    b = K.검증(m.뼈대시험M, 짝들=[], 작업들=작은)
    검사("뼈대: 고치기 전부터 정의검사·검증 통과 (명세 자리는 경고로 안내)",
         코드 == 0 and not m.뼈대시험M.정의문제 and b["통과"] and b["경고"])
    검사("뼈대: 잘못된 칸이면 만들지 않음", 새패턴.main(["나쁜", "--칸", "없는칸", "--폴더", 폴더]) == 1)

    db = 저장소.열기(os.path.join(여기, "판정.db"))
    try:
        저장소.저장(db, "패턴키트검증", [(이름, 통과) for 이름, 통과 in 결과], 비우기=True)
    finally:
        db.close()
    통과 = sum(t for _, t in 결과)
    print(f"{통과}/{len(결과)} 통과")
    return 통과 == len(결과)


if __name__ == "__main__":
    raise SystemExit(0 if main() else 1)
