"""프록시
    캐시 칸 (하나)      ← 여기: 같은 입력이면 진짜 판정 대신 저장된 결과를 돌려준다
    for / if / try / except ← 틀 (프록시 뒤의 진짜 판정)
    키는 틀이 만든다: (조합 지문 = 패턴·패턴의 상수·틀 설정, 검문을 통과한 입력). 패턴은 저장만 한다.
    값은 틀이 봉인한 봉투로 받는다 — 틀이 꺼낼 때마다 서명·키를 확인하므로 키를 무시하거나 값을 바꿔치기하면 칸오류.
    상태적 패턴과는 조합이 거부된다. DB캐시는 sqlite key → value (봉투의 글 = JSON + 서명, pickle 을 쓰지 않는다).
"""
import hashlib
import sqlite3

from 틀 import 봉투, 빌더, 조합, 판정틀, 패턴


class 메모리캐시(패턴):
    상태 = {"표": dict, "적중": lambda: [0]}
    최대 = 1024

    def 캐시(나, 키, 계산):
        if 키 in 나.표:
            나.적중[0] += 1
            return 나.표[키]
        값 = 계산()
        if len(나.표) < 나.최대:
            나.표[키] = 값
        return 값

    def 명세_한번계산(나):
        """같은 키는 한 번만 계산하고 같은 값을 돌려준다"""
        불림 = []
        a = 나.캐시(("명세", 1), lambda: 불림.append(1) or 0.5)
        b = 나.캐시(("명세", 1), lambda: 불림.append(1) or 0.7)
        return a == b == 0.5 and len(불림) == 1 and 나.적중[0] >= 1


class DB캐시(패턴):
    필요 = ("db경로",)
    상태 = {"연결": lambda: None}

    def 캐시(나, 키, 계산):
        if 나.연결 is None:
            나.연결 = sqlite3.connect(나.db경로)
            나.연결.execute("CREATE TABLE IF NOT EXISTS 캐시 (key TEXT PRIMARY KEY, value TEXT NOT NULL)")
        k = hashlib.sha256(repr(키).encode()).hexdigest()
        행 = 나.연결.execute("SELECT value FROM 캐시 WHERE key = ?", (k,)).fetchone()
        봉 = 봉투.읽기(행[0]) if 행 is not None else None
        if 봉 is not None:
            return 봉                                      # 서명 확인은 틀이 연다 때 (다른 프로세스가 저장한 것은 맞지 않아 다시 계산)
        봉 = 계산()
        나.연결.execute("INSERT OR REPLACE INTO 캐시 VALUES (?, ?)", (k, 봉.글로()))
        나.연결.commit()
        return 봉

    def 명세_되살림(나):
        """저장한 값과 기각을 그대로 되살린다 (같은 DB, 같은 입력이면 같은 결과)"""
        d = 조합(type(나))(db경로=나.db경로)
        return all(d.판정(*일) == d.판정(*일) == 판정틀().판정(*일) for 일 in ((2j, 50, 0.3, 7), (2j, 10, 1.0, 10)))


def 시연():
    import os
    import tempfile
    d = 조합(메모리캐시)()
    a, b = d.판정(2j, 2000, 0.3, 7), d.판정(2j, 2000, 0.3, 7)
    assert a == b and d.패턴(메모리캐시).적중[0] == 1
    경로 = os.path.join(tempfile.mkdtemp(), "캐시.db")
    차수2 = 빌더().패턴(DB캐시).설정(기본차수=2).만들기()(db경로=경로)
    차수4 = 빌더().패턴(DB캐시).설정(기본차수=4).만들기()(db경로=경로)
    v2, v4 = 차수2.판정(2j, 20, 0.3, 7), 차수4.판정(2j, 20, 0.3, 7)    # 같은 DB, 같은 입력, 다른 설정
    assert v2 != v4 and 차수2.판정(2j, 20, 0.3, 7) == v2              # 설정이 키에 있으므로 섞이지 않음
    from 패턴들.행동20_상태 import 적응차수
    assert type(조합(메모리캐시, 적응차수)().판정(2j, 20, 0.3, 7)).__name__ == "조합거부"
    assert type(조합(DB캐시)().판정(2j, 20, 0.3, 7)).__name__ == "조합거부"     # 주입이 없으면
    return {"메모리": a, "DB 차수2": v2, "DB 차수4": v4}
