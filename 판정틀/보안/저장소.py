"""저장소 — DB key → value 의 보안 조각 (판정.db)

  · 테이블 이름은 허용 목록에서만 (SQL에 문자열로 끼워 넣는 유일한 부분이므로)
  · 키는 형식 검사 (글자·숫자·한글·. + : / - _ , 길이 1~200)
  · 값은 JSON 만 (pickle 금지 — DB를 읽는 쪽이 임의 코드를 실행하지 않도록), NaN 거부
  · 모든 질의는 매개변수(?) 바인딩, 읽기는 읽기 전용 연결(mode=ro) 가능
잘못된 키·값은 raise 하지 않고 거부 목록으로 돌려준다.
"""
import json
import re
import sqlite3

허용_테이블 = frozenset({"전체검증", "패턴검증", "틀검증", "위험변수", "예외목록", "비교실험", "확인", "인증구간", "가속",
                      "퍼징", "호환검증", "백엔드기록", "백엔드검증"})
키형식 = re.compile(r"^[\w가-힣.+:/\-,()]{1,200}$")


def 열기(경로, 읽기전용=False):
    if 읽기전용:
        return sqlite3.connect(f"file:{경로}?mode=ro", uri=True)
    return sqlite3.connect(경로)


def 저장(db, 테이블, 행들, 비우기=False):
    """행들: (key, value) 목록. 반환: 거부된 (key, 사유) 목록."""
    if 테이블 not in 허용_테이블:
        return [("*", f"허용되지 않은 테이블 {테이블!r}")]
    거부, 통과 = [], []
    for k, v in 행들:
        if not (isinstance(k, str) and 키형식.match(k)):
            거부.append((k, "키 형식 위반"))
            continue
        try:
            통과.append((k, json.dumps(v, ensure_ascii=False, allow_nan=False)))
        except (TypeError, ValueError) as e:
            거부.append((k, f"JSON 불가: {type(e).__name__}"))
    db.execute(f"CREATE TABLE IF NOT EXISTS {테이블} (key TEXT PRIMARY KEY, value TEXT NOT NULL)")
    if 비우기:
        db.execute(f"DELETE FROM {테이블}")
    db.executemany(f"INSERT OR REPLACE INTO {테이블} VALUES (?, ?)", 통과)
    db.commit()
    return 거부


def 읽기(db, 테이블, 키):
    if 테이블 not in 허용_테이블 or not (isinstance(키, str) and 키형식.match(키)):
        return None
    행 = db.execute(f"SELECT value FROM {테이블} WHERE key = ?", (키,)).fetchone()
    return None if 행 is None else json.loads(행[0])


def 기록(테이블, 행들, 비우기=True, 경로=None):
    """판정.db 에 한 번에 저장하고 닫는다 (테스트·확인 스크립트용). 반환: 거부 목록."""
    import os
    db = 열기(경로 or os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "판정.db"))
    try:
        return 저장(db, 테이블, 행들, 비우기)
    finally:
        db.close()
