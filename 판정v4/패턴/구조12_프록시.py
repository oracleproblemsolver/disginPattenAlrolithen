"""프록시
    for 미분연산자      ← 상속
    if 독립시행         ← 상속
    try: 종속변수       ← 상속
    except: 예외처리    ← 상속 — 프록시는 네 칸 바깥 앞단
    판정틀 앞에 sqlite key→value 프록시를 세운다. 사용자는 같은 `판정`만 부른다.
    네 칸은 진짜 판정틀이 상속한 그대로.
"""
import json
import sqlite3

from 핵심 import 기각, 판정틀

_연결 = sqlite3.connect(":memory:")                       # 연결은 모듈에 하나(생성 비용을 한 번만)
_연결.execute("CREATE TABLE IF NOT EXISTS 판정 (key TEXT PRIMARY KEY, value TEXT)")


class DB프록시:
    def __init__(self, 진짜):
        self.진짜, self.계산횟수 = 진짜, 0

    def 판정(self, *인자):
        설정 = (type(self.진짜).__qualname__, self.진짜.차수, self.진짜.h, getattr(self.진짜.분포전략, "__qualname__", ""))
        키 = json.dumps([str(a) for a in 인자] + [str(x) for x in 설정])   # [결함수정] 설정 포함
        행 = _연결.execute("SELECT value FROM 판정 WHERE key = ?", (키,)).fetchone()
        if 행 is not None:
            return json.loads(행[0])
        self.계산횟수 += 1
        값 = self.진짜.판정(*인자)
        저장 = repr(값) if isinstance(값, 기각) else 값
        _연결.execute("INSERT INTO 판정 VALUES (?, ?)", (키, json.dumps(저장, ensure_ascii=False)))
        return 저장


def 시연():
    _연결.execute("DELETE FROM 판정")
    p = DB프록시(판정틀())
    a = [p.판정(2j, 2000, 0.3, 6) for _ in range(5)]
    b = p.판정(2j, 10, 1.0, 10)
    assert p.계산횟수 == 2 and len(set(a)) == 1 and b == "서로소아님(기준=10, 길이=10)"
    return {"결과": a[0], "기각": b, "실제계산": p.계산횟수}
