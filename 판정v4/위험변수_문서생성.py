"""위험변수.md 를 판정.db 에서 새로 만든다 (test_위험.py, test_보안.py 를 먼저 돌린 뒤).

  · 골격틀(보안 칸 없음)의 동작  ← 위험변수 테이블
  · 판정틀(보안 기본 탑재)의 동작 ← 보안검증 테이블의 검문.* 행
실행: python 위험변수_문서생성.py
"""
import json
import os
import sys

여기 = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, 여기)

from 보안 import 저장소  # noqa: E402


def main():
    db = 저장소.열기(os.path.join(여기, "판정.db"), 읽기전용=True)
    위험 = {k: json.loads(v) for k, v in db.execute("SELECT key, value FROM 위험변수")}
    보안 = {k[len("검문."):]: json.loads(v) for k, v in db.execute("SELECT key, value FROM 보안검증 WHERE key LIKE '검문.%'")}
    경계 = {k[len("경계."):]: json.loads(v) for k, v in db.execute("SELECT key, value FROM 보안검증 WHERE key LIKE '경계.%'")}

    def 보안칸(경로):
        for 표시, 키 in (("구독자_판정예외", "판정예외"), ("구독자_일반예외", "일반예외")):
            if 경로.endswith(표시) and 키 in 경계:
                return ("✔ " if 경계[키]["통과"] else "✘ ") + "격리 (결과 불변)"
        if 경로.endswith("횟수_거대") and "자원_횟수상한" in 보안:
            return ("✔ " if 보안["자원_횟수상한"]["통과"] else "✘ ") + "횟수거부 (상한 10⁶)"
        v = 보안.get(경로)
        if v is None:
            return "—"
        결과 = v["결과"]
        return ("✔ " if v["통과"] else "✘ ") + (결과.split("(")[0] if "거부" in 결과 else "정답")

    분류순 = ["조용한오답", "오류", "경계정상"]
    설명 = {"조용한오답": "예외 없이 틀린 값·의미 (가장 위험)", "오류": "예외로 멈춤", "경계정상": "경계값이지만 기대대로 동작 (고친 결함 포함)"}
    줄 = ["# 위험 변수 목록", "",
          "`위험.py`에 예외 타입으로 선언된 위험 변수와 그 실측 결과입니다. 이 문서는 `판정.db`에서 자동으로 만들어집니다(`위험변수_문서생성.py`).",
          "",
          "- **골격틀:** 보안 칸이 없는 4단 골격의 동작입니다. `test_위험.py`가 위험 타입마다 선언한 분류와 실제 동작이 같은지 확인합니다.",
          "- **판정틀:** 보안 칸(검문·경계)이 기본으로 들어간 판정틀의 동작입니다. `test_보안.py`가 확인합니다. ✔ 거부는 명시적인 거부값, ✔ 정답은 정규화한 뒤 낸 정답입니다. 입력·설정 구역에만 해당합니다.",
          "- **수정:** 코드 결함을 고친 위치입니다. 고친 위험 타입은 부모를 '경계정상'으로 옮겼습니다.",
          "", "| 분류 | 개수 |", "|---|---|"]
    for 분류 in 분류순:
        줄.append(f"| {분류} — {설명[분류]} | {sum(v['선언분류'] == 분류 for v in 위험.values())} |")
    줄 += ["", f"선언 분류와 실측 분류 일치: **{sum(v['일치'] for v in 위험.values())}/{len(위험)}**", ""]
    for 분류 in 분류순:
        줄 += [f"## {분류}", "", "| 구역 | 변수 | 값 | 골격틀 증상 | 원인 | 막는 법 | 판정틀 | 수정 |", "|---|---|---|---|---|---|---|---|"]
        for k in sorted(위험):
            v = 위험[k]
            if v["선언분류"] != 분류:
                continue
            구역 = k.split(".")[2]
            e = lambda t: str(t).replace("|", "\\|")  # noqa: E731
            줄.append(f"| {e(구역)} | {e(v['변수'])} | {e(v['값'])} | {e(v['증상'] or v['실측내용'][:40])} | {e(v['원인'])} | "
                      f"{e(v['막는법'])} | {e(보안칸(k))} | {e(v['수정'] or '')} |")
        줄.append("")
    with open(os.path.join(여기, "위험변수.md"), "w", encoding="utf-8") as f:
        f.write("\n".join(줄))
    print("위험변수.md", len(위험), "행")


if __name__ == "__main__":
    main()
