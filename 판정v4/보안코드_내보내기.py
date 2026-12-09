"""보안 코드를 조각별 txt로 내보낸다 → 보안코드_txt/

실행: python 보안코드_내보내기.py
원본(.py)에서 매번 다시 뽑으므로 txt와 실제 코드가 어긋나지 않는다.
"""
import ast
import os

여기 = os.path.dirname(os.path.abspath(__file__))
출력 = os.path.join(여기, "보안코드_txt")


def 읽기(경로):
    with open(os.path.join(여기, 경로), encoding="utf-8") as f:
        return f.read()


def 정의_소스(경로, 이름들):
    """파일에서 지정한 함수·클래스 정의만 원문 그대로 뽑는다."""
    소스 = 읽기(경로)
    줄 = 소스.splitlines()
    조각 = []
    for n in ast.parse(소스).body:
        if isinstance(n, (ast.FunctionDef, ast.ClassDef)) and n.name in 이름들:
            시작 = (n.decorator_list[0].lineno if n.decorator_list else n.lineno) - 1
            조각.append(f"# ── {경로}:{시작 + 1} ──\n" + "\n".join(줄[시작:n.end_lineno]))
    return "\n\n\n".join(조각)


def 표시줄(경로, 표시, 앞=3, 뒤=3):
    """'(위험: … 수정)' 표시가 붙은 줄과 그 주변을 뽑는다."""
    줄 = 읽기(경로).splitlines()
    조각 = []
    for i, l in enumerate(줄):
        if 표시 in l:
            a, b = max(0, i - 앞), min(len(줄), i + 뒤 + 1)
            조각.append(f"# ── {경로}:{i + 1} ──\n" + "\n".join(줄[a:b]))
    return "\n\n".join(조각)


머리 = "판정 v4 — 보안 코드 조각 {번호}/{전체}: {제목}\n원본: {원본}\n" + "=" * 72 + "\n\n"

조각들 = [
    ("01_검문.txt", "검문 (판정 입구: 입력·설정 검사와 정규화, 거부는 값으로)", "보안/검문.py",
     lambda: 읽기("보안/검문.py")),
    ("02_경계.txt", "경계 (통지 격리: 구독자 실패가 결과를 바꾸지 못하게)", "보안/경계.py",
     lambda: 읽기("보안/경계.py")),
    ("03_생성검사.txt", "생성검사 (조합 시점 생성 코드의 AST 허용 목록 검사)", "보안/생성검사.py",
     lambda: 읽기("보안/생성검사.py")),
    ("04_저장소.txt", "저장소 (DB key → value: 키 형식·허용 테이블·JSON·매개변수 질의·읽기 전용)", "보안/저장소.py",
     lambda: 읽기("보안/저장소.py")),
    ("05_핵심조립.txt", "핵심 조립 (판정틀 = 검문M + 경계M + 골격틀 — 모든 패턴의 기본)", "핵심.py",
     lambda: 읽기("핵심.py")),
    ("06_가속연결.txt", "가속 연결부 (생성검사 통과 후에만 exec, 일괄 경로도 검문·격리통지 경유)", "가속.py",
     lambda: 정의_소스("가속.py", {"_특수화"}) + "\n\n\n" + 표시줄("가속.py", "⓪ 보안 검문", 0, 14)
     + "\n\n" + 표시줄("가속.py", "격리통지 등 통지 칸", 1, 0)),
    ("07_결함수정.txt", "결함 6개 수정 (입구 검사로 막을 수 없던 코드 결함, 본문에 통합)",
     "골격.py, 패턴/구조12_프록시.py, 패턴/행동13_책임연쇄.py, 패턴/생성05_싱글턴.py, 패턴/행동20_상태.py",
     lambda: "\n\n".join(표시줄(p, "[결함수정]", 2, 3) for p in
                         ["골격.py", "패턴/구조12_프록시.py", "패턴/행동13_책임연쇄.py", "패턴/생성05_싱글턴.py",
                          "패턴/행동20_상태.py"])),
]


def 목차():
    줄 = ["판정 v4 — 보안 코드 분할 목차", "=" * 72, "",
          "보안 코드를 관심사별 조각으로 나누고, 핵심.py 에서 골격과 상속으로 조립한다.",
          "모든 패턴·조합·가속은 이 조립된 판정틀(보안 기본 탑재)을 상속한다.",
          "",
          "    function 판정(…):",
          "        ▶ [01 검문]      입력·설정 검사 → 거부를 값으로",
          "        for 미분연산자:      # 점화식을 넣는다",
          "        if 독립시행:         # 매개변수(적분구간)를 낳는다",
          "        try:",
          "            return 종속변수  # 적분구간 길이 N과 기준이 서로소(gcd = 1)인 칸만 허용",
          "            ▶ [02 경계]  통지 격리",
          "        except 판정예외:     # 바깥 코드가 던진 것만 — 기각·거부는 값으로 돌아온다",
          "",
          "    조합 시점 코드 생성 ▶ [03 생성검사] → [06 가속연결]",
          "    DB key → value      ▶ [04 저장소]",
          "    조립               ▶ [05 핵심조립]   class 판정틀(검문M, 경계M)",
          "    코드 결함           ▶ [07 결함수정]",
          "",
          "보안 칸 없는 골격이 필요하면 골격.골격틀 을 직접 상속한다.",
          "검증:  python test_보안.py  → 판정.db 보안검증 테이블",
          "",
          "파일"]
    for 이름, 제목, 원본, _ in 조각들:
        줄.append(f"  {이름:16s} {제목}")
    return "\n".join(줄) + "\n"


def main():
    os.makedirs(출력, exist_ok=True)
    with open(os.path.join(출력, "00_목차.txt"), "w", encoding="utf-8") as f:
        f.write(목차())
    for i, (이름, 제목, 원본, 내용) in enumerate(조각들, 1):
        with open(os.path.join(출력, 이름), "w", encoding="utf-8") as f:
            f.write(머리.format(번호=i, 전체=len(조각들), 제목=제목, 원본=원본) + 내용().rstrip() + "\n")
    print(sorted(os.listdir(출력)))


if __name__ == "__main__":
    main()
