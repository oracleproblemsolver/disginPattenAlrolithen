"""판정.db 의 위험변수 테이블 → 위험변수.md (python 위험.py 를 먼저 실행)"""
import json
import os
import sqlite3

여기 = os.path.dirname(os.path.abspath(__file__))


def main():
    db = sqlite3.connect(f"file:{os.path.join(여기, '판정.db')}?mode=ro", uri=True)
    행들 = sorted((k, json.loads(v)) for k, v in db.execute("SELECT key, value FROM 위험변수"))
    db.close()
    줄 = ["# 위험 변수", "", "판정을 틀리게 만들 수 있는 변수를 예외 타입으로 선언하고 (`위험.py`), 판정틀과 일반 믹스인에서 실측한 결과입니다.",
         "일반 믹스인은 입력 구역만 같은 탐침으로 쟀습니다 (다른 구역의 같은 실수는 `비교실험.py`).", "",
         "| 구역 | 위험 | 변수 = 값 | 판정틀 (기대) | 일반 믹스인 |", "|---|---|---|---|---|"]
    for k, v in 행들:
        _, 구역, 이름 = k.split(".", 2)
        줄.append(f"| {구역} | {이름} | {v['변수']} = {v['값']} | {v['판정틀']} ({v['기대']}) | {v['일반믹스인'] or '—'} |")
    open(os.path.join(여기, "위험변수.md"), "w", encoding="utf-8").write("\n".join(줄) + "\n")
    print(f"위험변수.md: {len(행들)}개")


if __name__ == "__main__":
    main()
