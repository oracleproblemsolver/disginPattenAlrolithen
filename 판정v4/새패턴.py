"""새패턴 — 패턴키트로 새 디자인 패턴의 뼈대를 만든다

사용: python 새패턴.py 이름 --칸 집계 [허용 …] [--성질 무상태] [--폴더 키트패턴]
     → 키트패턴/이름.py 를 만들고, 만든 뼈대를 바로 검증해 보여 준다.

뼈대의 성질
  · 선언(칸·성질)과 실제 재정의가 처음부터 맞는다 → 정의검사 통과
  · 재정의한 메서드는 모두 super()로 기본 동작을 잇는다 → 고치기 전에는 판정틀과 똑같이 동작하고 검증을 통과한다
  · 고칠 곳은 '# 여기에' 줄이다. 데이터 멤버(차수·걸음·효과 타입)는 주석으로 자리만 표시한다
  · 집계를 바꾸면 일괄집계(가속)와 인증집계(선택형 집계 인증)의 자리도 함께 적어 둔다
  · 값을 바꾸는 패턴(투명이 아닌)에는 명세_ 메서드 자리를 적어 둔다 — 조합 검사로는 볼 수 없는 패턴 하나의 의도
raise 없이 동작한다. 잘못된 칸·성질이나 이미 있는 파일은 사유를 출력하고 종료 코드 1로 끝난다.
"""
import argparse
import inspect
import os
import sys

여기 = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, 여기)

import 패턴키트 as K  # noqa: E402
import 핵심 as H  # noqa: E402

_자리 = """    function 판정(…):
        for 미분연산자:      # 점화식을 넣는다            ← 칸: 연산자열 · 점화식 · 차수 · 걸음
        if 독립시행:         # 매개변수(적분구간)를 낳는다  ← 칸: 독립시행 · 시행
        try:
            return 종속변수   # 갈래는 결과 타입이 정한다    ← 칸: 종속변수 · 허용 · 해 · 집계 · 통지 · 구독자 · 요청
        except 판정예외:      # 입력·설정이 틀린 경우만      ← 칸: 예외처리 · 기각 · 검문"""


def _멤버줄(이름):
    """판정틀 멤버 하나의 재정의 뼈대 (메서드는 super로 잇고, 데이터는 주석으로 자리만)"""
    값 = next((vars(c)[이름] for c in H.판정틀.__mro__ if 이름 in vars(c)), None)
    함수 = 값.__func__ if isinstance(값, (classmethod, staticmethod)) else 값
    if not inspect.isfunction(함수):
        return [f"    # {이름} = …                     # 여기에: 데이터 멤버 (기본값 {값!r})", ""]
    서명 = inspect.signature(함수)
    인자 = ", ".join(p if 서명.parameters[p].kind not in (inspect.Parameter.VAR_POSITIONAL,)
                    else f"*{p}" for p in list(서명.parameters)[1:])
    return [f"    def {이름}{서명}:",
            "        # 여기에: 바꿀 동작. 기본 동작이 필요 없으면 아래 줄을 지우고 값을 돌려준다",
            f"        return super().{이름}({인자})", ""]


def 뼈대(이름, 칸들, 성질):
    클래스 = f"{이름}M"
    줄 = [f'"""{이름} — 패턴키트로 만든 패턴 (뼈대: python 새패턴.py {이름} --칸 {" ".join(칸들)} --성질 {성질})', "",
         "판정 틀에서 이 패턴이 바꾸는 자리", _자리, "",
         f"칸 = {', '.join(칸들)}   성질 = {성질}",
         "고칠 곳은 '# 여기에' 줄이다. 고친 뒤 `python 이 파일`로 검증 보고서를 본다.", '"""',
         "import os", "import sys", "",
         'if __name__ == "__main__":',
         "    sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))", "",
         "import 패턴키트 as K  # noqa: E402", "", "",
         f'@K.패턴("{이름}")', f"class {클래스}(K.패턴M):",
         f"    칸 = ({', '.join(repr(c) for c in 칸들)},)", f'    성질 = "{성질}"', ""]
    for 칸 in 칸들:
        for 멤버 in sorted(K.칸표[칸] & K._기본멤버):
            줄 += _멤버줄(멤버)
        if 칸 == "집계":
            줄 += ["    # def 일괄집계(self, 가중행렬, 해): …   # 여기에: 가속의 일괄 판정을 쓰려면 행마다 집계와 같은 규칙",
                   "    # def 인증집계(self, 가중): …            # 여기에: 길이 N 하나를 고르는 집계라면 그 N (인증구간이 씀)", ""]
        if 칸 == "구독자":
            줄 += ["    def __init__(self, **kw):",
                   "        super().__init__(**kw)",
                   "        # 여기에: self.구독자들.append(값을 받을 함수)", ""]
        if 칸 == "요청":
            줄 += ["    # 요청 칸의 기록 기능은 조합.믹스인.기록틀을 상속하고 효과기록을 super()로 이어 재정의한다", ""]
    if 성질 != "투명":
        줄 += ["    # def 명세_무엇(self):", '    #     """이 패턴이 지키기로 한 것 (예: 홀수 길이만 허용한다)"""',
               "    #     return 지키면 True   # 여기에: 값을 바꾸는 패턴의 의도. 없으면 검증이 경고를 남긴다", ""]
    if 줄[-1] == "" and 줄[-2].startswith('    성질'):
        줄 += ["    pass", ""]
    줄 += ["", 'if __name__ == "__main__":',
          "    from 조합 import 믹스인  # noqa: F401 — 기존 패턴도 등록부에 올려 함께 검증",
          f"    print(K.보고서글(K.검증({클래스})))", ""]
    return "\n".join(줄)


def main(argv=None):
    인자 = argparse.ArgumentParser(description="패턴키트로 새 디자인 패턴의 뼈대를 만든다")
    인자.add_argument("이름")
    인자.add_argument("--칸", nargs="+", required=True)
    인자.add_argument("--성질", default="무상태")
    인자.add_argument("--폴더", default=os.path.join(여기, "키트패턴"))
    a = 인자.parse_args(argv)
    잘못 = [c for c in a.칸 if c not in K.칸표]
    if 잘못 or a.성질 not in K.성질들 or not a.이름.isidentifier():
        print(f"거부: 칸 {잘못 or '정상'}, 성질 '{a.성질}', 이름 '{a.이름}' (쓸 수 있는 칸: {', '.join(K.칸표)}; 성질: 투명·무상태·상태적)")
        return 1
    경로 = os.path.join(a.폴더, f"{a.이름}.py")
    if os.path.exists(경로):
        print(f"거부: {경로} 가 이미 있음")
        return 1
    os.makedirs(a.폴더, exist_ok=True)
    with open(경로, "w", encoding="utf-8") as f:
        f.write(뼈대(a.이름, a.칸, a.성질))
    print(f"만듦: {경로}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
