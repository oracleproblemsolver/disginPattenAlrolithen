"""중앙값 — 패턴키트로 만든 예시 패턴 (전략 패턴: 집계 방식을 바꿔 끼운다)

판정 틀에서 바꾸는 자리
    function 판정(…):
        for 미분연산자:      # 점화식을 넣는다
        if 독립시행:         # 매개변수(적분구간)를 낳는다
        try:
            return 종속변수   # ← 집계: 허용된 길이들의 가중 평균 대신 가중 중앙값인 길이의 해를 고른다
        except 판정예외:

칸 = 집계, 성질 = 무상태
  · 집계       순차 판정
  · 일괄집계   가속의 일괄 판정 (행렬 한 번) — 집계와 같은 규칙
  · 인증집계   인증구간이 고른 길이 N의 참값 구간을 값의 구간으로 쓴다 (선택형 집계)
최빈과 같은 칸(집계)을 바꾸므로 함께 쓸 수 없다 — 키트의 충돌 검사가 미리 막는다.
"""
import os
import sys

if __name__ == "__main__":                                 # 직접 실행할 때 판정v4 폴더를 경로에
    sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import numpy as np  # noqa: E402

import 패턴키트 as K  # noqa: E402


@K.패턴("중앙값")
class 중앙값M(K.패턴M):
    칸 = ("집계",)
    성질 = "무상태"

    def 집계(self, 가중, 해):
        return float(해[self.인증집계(가중)])

    def 일괄집계(self, 가중행렬, 해):
        누적 = np.cumsum(가중행렬, axis=1)
        return 해[np.argmax(누적 >= 누적[:, -1:] / 2, axis=1)]

    def 인증집계(self, 가중):
        누적 = np.cumsum(가중)
        return int(np.argmax(누적 >= 누적[-1] / 2))          # 누적 가중이 절반에 처음 닿는 길이

    def 명세_가중중앙값(self):
        """고른 길이까지의 누적 가중은 절반 이상, 그 앞까지는 절반 미만 (순차·일괄 같은 규칙)"""
        g = np.random.default_rng(0)
        가중행렬, 해 = g.random((8, 50)), g.random(50)
        for w in 가중행렬:
            i, 누적 = self.인증집계(w), np.cumsum(w)
            if not (누적[i] >= 누적[-1] / 2 and (i == 0 or 누적[i - 1] < 누적[-1] / 2) and self.집계(w, 해) == 해[i]):
                return False
        return bool(np.array_equal(self.일괄집계(가중행렬, 해), [self.집계(w, 해) for w in 가중행렬]))


if __name__ == "__main__":
    from 조합 import 믹스인  # noqa: F401 — 기존 패턴도 등록부에 올려 함께 검증
    print(K.보고서글(K.검증(중앙값M)))
