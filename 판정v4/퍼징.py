"""퍼징 — 무작위·악의적 입력으로 두 입구를 두드려, '값으로 돌려준다'는 약속이 깨지는 곳을 찾는다

    입구 1  판정(연산자들, 횟수, 확률, 기준)      조합 = 무작위로 고른 (충돌하지 않는) 패턴들
            약속: raise 0, 결과는 실수 또는 판정예외(기각·거부) 값, 한 번에 시간 상한 안
            가속 일괄 경로도 같은 입력 묶음으로 → 순차와 같은 종류의 결과
    입구 2  WSGI 앱 (백엔드.서버.앱만들기)
            약속: 500 없음, 상태 코드는 HTTP상태목록에 있는 것, 본문은 언제나 JSON 객체,
                  스택 정보(Traceback, 파일 경로) 노출 없음, Content-Length 일치, 서버 경계 기록 0
입력 생성: 경계값(0, −1, 2⁶³, NaN, ±∞, −0.0, bool, 아주 큰 정수), 틀린 타입(문자열·None·dict·중첩 목록·numpy 배열),
          문법은 맞지만 뜻이 틀린 JSON, 바이트 수준 변형(자르기·뒤섞기·잘못된 UTF-8·깊은 중첩), 이상한 메서드·경로·길이 헤더.
seed 고정 (재현 가능). 결과는 판정.db 의 퍼징 테이블과 퍼징_결과.json.
"""
import io
import itertools
import json
import os
import random
import sys
import time

import numpy as np

여기 = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, 여기)

import 가속  # noqa: E402
import 핵심 as H  # noqa: E402
from 백엔드.서버 import 앱만들기  # noqa: E402
from 백엔드.컨트롤러 import HTTP상태목록, 경로표  # noqa: E402
from 보안 import 저장소  # noqa: E402
from 조합 import 믹스인 as V  # noqa: E402

시간상한 = 2.0                                               # 판정 한 번의 상한 (초)
_경계수 = [0, 1, -1, 2, 3, 7, 10, 2000, 10 ** 6, 2 ** 31, 2 ** 63, -(2 ** 63), 10 ** 30, 0.5, -0.0, 1e-300, 1e300,
         float("nan"), float("inf"), float("-inf"), True, False]
_이상값 = [None, "", "7", "abc", [], [1], [[1, 2]], {}, {"a": 1}, (), (1, 2, 3), b"x", object(), np.array([1, 2]),
         np.float64("nan"), np.int64(7), 1j, complex("nan+1j"), complex(float("inf"), 0)]


def 값(g, 종류=None):
    r = g.random()
    if r < 0.45:
        return g.choice(_경계수)
    if r < 0.7:
        return g.choice(_이상값)
    if 종류 == "확률" and r < 0.85:
        return tuple(g.choice([0.1, 0.5, 1.0, -0.1, 2.0, float("nan")]) for _ in range(g.randrange(0, 6)))
    return g.uniform(-10, 10) if g.random() < 0.5 else g.randrange(-50, 3000)


def 연산자(g):
    r = g.random()
    if r < 0.4:
        return complex(g.uniform(-3, 3), g.uniform(-3, 3))
    if r < 0.6:
        return [complex(g.uniform(-3, 3), g.uniform(-3, 3)) for _ in range(g.randrange(0, 4))]
    return 값(g)


def 거의맞는일(g):
    """맞는 입력에서 한 칸만 비튼다 (검문을 통과해 깊은 경로까지 가는 입력을 늘린다)"""
    일 = [complex(g.uniform(-3, 3), g.uniform(-3, 3)) if g.random() < 0.7
         else [complex(g.uniform(-3, 3), g.uniform(-3, 3)) for _ in range(g.randrange(1, 4))],
         g.choice([1, 2, 10, 100, 2000, 3000]), g.choice([0.0, 0.1, 0.5, 0.9, 1.0, g.random()]), g.randrange(1, 60)]
    if g.random() < 0.5:
        i = g.randrange(4)
        일[i] = 연산자(g) if i == 0 else 값(g, "확률" if i == 2 else None)
    return tuple(일)


def 조합들():
    이름들 = list(V.믹스인)
    나온 = [()]
    for k in (1, 2, 3):
        for c in itertools.combinations(이름들, k):
            if not V.충돌(list(c)):
                나온.append(c)
    return 나온


def 판정퍼징(g, 횟수):
    문제, 종류수, 느림 = [], {}, 0
    후보 = 조합들()
    for i in range(횟수):
        기능들 = list(g.choice(후보))
        일 = 거의맞는일(g) if i % 2 else (연산자(g), 값(g), 값(g, "확률"), 값(g))
        d, 호출 = V.만들기(기능들)
        t = time.perf_counter()
        try:
            r = 호출(*일)
        except Exception as e:                              # noqa: BLE001 — 약속 위반을 모은다
            문제.append({"입구": "판정", "기능": 기능들, "입력": repr(일)[:200], "문제": f"raise {type(e).__name__}: {e}"[:200]})
            continue
        걸림 = time.perf_counter() - t
        느림 += 걸림 > 시간상한
        if not (isinstance(r, float) or isinstance(r, H.판정예외)):
            문제.append({"입구": "판정", "기능": 기능들, "입력": repr(일)[:200], "문제": f"결과 타입 {type(r).__name__}"})
        종류수[type(r).__name__] = 종류수.get(type(r).__name__, 0) + 1
    # 가속 일괄 경로: 같은 조합으로 입력 묶음을 한 번에 → 순차와 결과 종류가 같아야 한다
    for i in range(횟수 // 20):
        기능들 = list(g.choice([c for c in 후보 if "상태" not in c]))
        일들 = [(연산자(g), 값(g), 값(g, "확률"), 값(g)) if g.random() < 0.3 else 거의맞는일(g)
              for _ in range(g.randrange(1, 12))]
        try:
            d = 가속.특수화(type("퍼징_" + "_".join(기능들), tuple(V.믹스인[f] for f in 기능들) or (H.판정틀,), {}))()
            일괄 = 가속.일괄판정(d, 일들)
            순차 = [V.만들기(기능들)[1](*일) for 일 in 일들]
        except Exception as e:                              # noqa: BLE001
            문제.append({"입구": "가속", "기능": 기능들, "입력": repr(일들)[:200], "문제": f"raise {type(e).__name__}: {e}"[:200]})
            continue
        if 일괄 is not None and [type(x).__name__ for x in 일괄] != [type(x).__name__ for x in 순차]:
            문제.append({"입구": "가속", "기능": 기능들, "입력": repr(일들)[:200], "문제": "일괄과 순차의 결과 종류가 다름"})
    return 문제, 종류수, 느림


# ═══ WSGI ═══
def _본문(g):
    """무작위 JSON (문법은 맞고 뜻은 틀리기 쉬운) 또는 바이트 변형"""
    def 항목():
        r = g.random()
        if r < 0.35:
            return [[g.uniform(-2, 2), g.uniform(-2, 2)], g.choice([10, 100, 2000]), g.random(), g.randrange(1, 40)]
        if r < 0.6:
            return [g.choice([2, [0, 2], [1, -1], "2j", None, True, [1, 2, 3]]), g.choice(_경계수[:12] + ["10", None]),
                    g.choice([0.5, 1.0, 1.5, -1, [0.5, 0.5], [], "x"]), g.choice([7, 6, 0, -1, 1.5, 10 ** 20, None])]
        if r < 0.75:
            return {"연산자": [0, 2], "횟수": g.choice([2000, 0, -5, 10 ** 9]), "확률": g.random(), "기준": 7}
        return g.choice([None, 1, "x", [], {}, [1, 2, 3, 4, 5]])
    자료 = {}
    if g.random() < 0.8:
        자료["기능"] = g.choice([[], [], ["최빈"], ["해석"], ["합성"], ["완화"], ["최빈", "합성", "완화"], ["해석", "소수"],
                               ["관찰"], "최빈", [1], ["없는"], ["최빈", "최빈"]])
    if g.random() < 0.8:
        자료["판정"] = 항목()
    if g.random() < 0.5:
        자료["일들"] = [항목() for _ in range(g.choice([0, 1, 3, 20]))] if g.random() < 0.9 else 항목()
    s = json.dumps(자료, ensure_ascii=g.random() < 0.5, default=str)
    r = g.random()
    if r < 0.55:
        return s.encode("utf-8")
    b = bytearray(s.encode("utf-8"))
    if r < 0.65 and b:
        return bytes(b[:g.randrange(len(b))])                # 잘림
    if r < 0.75 and b:
        for _ in range(g.randrange(1, 5)):
            b[g.randrange(len(b))] = g.randrange(256)       # 바이트 변형 (잘못된 UTF-8 포함)
        return bytes(b)
    if r < 0.82:
        return ("[" * g.choice([100, 2000, 50000]) + "]" * g.choice([0, 100])).encode()   # 깊은 중첩
    if r < 0.88:
        return g.choice([b"NaN", b'{"\xbe": 1}', b'{"\xed\xa0\x80": 1}', b"\xff\xfe", b"", b"null", b'"str"', b"[]",
                         b'{"\xe5\xa4\x9a": Infinity}', '{"판정": [1e999, 1, 1, 1]}'.encode()])
    return json.dumps({"기능": [], "일들": [[0, 2000, 0.5, 7]] * g.choice([999, 1000, 1001])}).encode()


def WSGI퍼징(g, 횟수):
    앱 = 앱만들기(기록=False)
    허용상태 = set(HTTP상태목록().values()) - {500}
    문제, 상태수 = [], {}
    경로들 = ["/판정", "/판정/일괄"] * 8 + sorted({p for _, p in 경로표}) + ["/", "/판정/", "/판정/../건강", "/%ED%8C%90%EC%A0%95", "/판정\x00", "/" + "a" * 5000,
                                       "/판정/일괄/더", "//판정", "/JUDGE", "/\udcff"]
    for i in range(횟수):
        본문 = _본문(g)
        길이 = g.choice([str(len(본문))] * 6 + ["", "-1", "abc", "99999999999", "1e3", str(len(본문) + 10), "0", " 5"])
        경로 = g.choice(경로들)
        environ = {"REQUEST_METHOD": g.choice(["POST"] * 6 + ["GET", "PUT", "DELETE", "HEAD", "", "post", "X" * 100]),
                   "PATH_INFO": 경로, "CONTENT_LENGTH": 길이, "wsgi.input": io.BytesIO(본문)}
        받은 = {}

        def start_response(상태줄, 헤더, _받은=받은):
            _받은["상태"], _받은["헤더"] = 상태줄, dict(헤더)
        try:
            바이트 = b"".join(앱(environ, start_response))
        except Exception as e:                              # noqa: BLE001
            문제.append({"입구": "WSGI", "입력": repr(environ)[:200], "문제": f"앱 밖으로 raise {type(e).__name__}"})
            continue
        상태 = int(받은["상태"].split()[0])
        상태수[상태] = 상태수.get(상태, 0) + 1
        사유 = []
        if 상태 not in 허용상태:
            사유.append(f"상태 {상태}")
        try:
            자료 = json.loads(바이트.decode("utf-8"))
            if not isinstance(자료, dict):
                사유.append("본문이 JSON 객체가 아님")
        except (ValueError, UnicodeDecodeError):
            사유.append("본문이 JSON 이 아님")
        if b"Traceback" in 바이트 or b'File "' in 바이트 or 여기.encode() in 바이트:
            사유.append("스택·경로 노출")
        if 받은["헤더"].get("Content-Length") != str(len(바이트)):
            사유.append("Content-Length 불일치")
        if 사유:
            문제.append({"입구": "WSGI", "입력": repr({k: v for k, v in environ.items() if k != "wsgi.input"})[:150]
                       + " 본문=" + repr(본문[:80]), "문제": ", ".join(사유)})
    if 앱.경계기록:
        문제.append({"입구": "WSGI", "입력": "-", "문제": f"서버 경계가 받은 예상 못 한 오류: {sorted(set(앱.경계기록))}"})
    return 문제, 상태수


def main(횟수=20000, seed=20261210):
    g = random.Random(seed)
    시작 = time.perf_counter()
    p1, 종류수, 느림 = 판정퍼징(g, 횟수)
    p2, 상태수 = WSGI퍼징(g, 횟수)
    문제 = p1 + p2
    요약 = {"판정_입력": 횟수, "판정_결과종류": 종류수, f"판정_{시간상한}s초과": 느림, "WSGI_요청": 횟수,
          "WSGI_상태": {str(k): v for k, v in sorted(상태수.items())}, "문제": len(문제),
          "시간_s": round(time.perf_counter() - 시작, 1), "seed": seed}
    with open(os.path.join(여기, "퍼징_결과.json"), "w", encoding="utf-8") as f:
        json.dump({"요약": 요약, "문제": 문제}, f, ensure_ascii=False, indent=1)
    db = 저장소.열기(os.path.join(여기, "판정.db"))
    try:
        저장소.저장(db, "퍼징", [(k, json.dumps(v, ensure_ascii=False)) for k, v in 요약.items()]
                  + [(f"문제{i}", json.dumps(x, ensure_ascii=False)) for i, x in enumerate(문제[:200])], 비우기=True)
    finally:
        db.close()
    for x in 문제[:15]:
        print(f"  [{x['입구']}] {x['문제']}  ← {x['입력']}")
    print(f"판정 {횟수}회 결과 종류 {종류수}, {시간상한}s 초과 {느림}회 / WSGI {횟수}회 상태 {요약['WSGI_상태']} / "
          f"문제 {len(문제)}개  ({요약['시간_s']} s)")
    return not 문제 and not 느림


if __name__ == "__main__":
    raise SystemExit(0 if main() else 1)
