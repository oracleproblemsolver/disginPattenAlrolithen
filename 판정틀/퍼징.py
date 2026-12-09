"""퍼징 — 부수적인 보안 확인. 무작위·악의적 입력으로 두 입구를 두드린다 (seed 고정, 재현 가능)

    판정 입구  무작위 패턴 조합(주입이 필요 없는 패턴) × 경계값·틀린 타입·맞는 입력에서 한 칸만 비튼 입력
               단건 판정과 일괄 판정(사건 섞음) 모두. 약속: raise 0, 결과는 실수 또는 판정예외 값, 칸오류 0
    HTTP 입구  /판정 · /판정/일괄 · /인증 에 잘린·변형된 JSON, 잘못된 UTF-8, 깊은 중첩, 이상한 메서드·경로·길이
               약속: 500 0, 본문은 언제나 JSON 객체, 스택·경로 비노출, Content-Length 일치
결과: 퍼징_결과.json
"""
import io
import json
import os
import random
import sys
import time

import numpy as np

여기 = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, 여기)

import 틀  # noqa: E402
from 백엔드.모델 import 허용패턴  # noqa: E402
from 백엔드.서버 import 앱만들기  # noqa: E402
from 패턴들 import 표준  # noqa: E402

앱 = 앱만들기()
HTTP표준 = tuple(허용패턴.values())

경계값 = [0, 1, -1, 2, 7, 10, 2000, 10 ** 6, 2 ** 31, 2 ** 63, -(2 ** 63), 10 ** 30, 0.5, -0.0, 1e-300, 1e300,
       float("nan"), float("inf"), float("-inf"), True, False, None, "", "7", [], [1], {}, (1, 2), b"x",
       np.array([1, 2]), np.float64("nan"), np.int64(7), 1j, complex(float("inf"), 0)]


def 값(g):
    return g.choice(경계값) if g.random() < 0.7 else (g.uniform(-10, 10) if g.random() < 0.5 else g.randrange(-50, 3000))


def 입력(g):
    if g.random() < 0.4:
        return (g.choice(경계값 + [complex(g.uniform(-3, 3), g.uniform(-3, 3))]), 값(g), 값(g), 값(g))
    일 = [complex(g.uniform(-3, 3), g.uniform(-3, 3)) if g.random() < 0.7 else
         [complex(g.uniform(-3, 3), g.uniform(-3, 3)) for _ in range(g.randrange(1, 4))],
         g.choice([1, 2, 10, 100, 2000]), g.choice([0.0, 0.3, 1.0, g.random()]), g.randrange(1, 60)]
    if g.random() < 0.5:
        일[g.randrange(4)] = 값(g)
    return tuple(일)


def 판정퍼징(g, 횟수):
    문제, 종류 = [], {}
    for i in range(횟수):
        묶음 = g.sample(HTTP표준, g.randrange(0, 5))
        일괄 = i % 10 == 0
        일 = [입력(g) if g.random() < 0.9 else 틀.사건(g.choice(["기준변경", "기준복원", "모름"]), g.randrange(1, 9))
             for _ in range(g.randrange(1, 8))] if 일괄 else 입력(g)
        try:
            rs = 틀.조합(*묶음)().일괄판정(일) if 일괄 else [틀.조합(*묶음)().판정(*일)]
        except Exception as e:                              # noqa: BLE001 — 약속 위반을 모은다
            문제.append({"입구": "판정", "패턴": [P.이름 for P in 묶음], "입력": repr(일)[:150], "문제": f"raise {type(e).__name__}"})
            continue
        for r in rs:
            if not (r is None or isinstance(r, (float, 틀.판정예외))) or isinstance(r, 틀.칸오류):
                문제.append({"입구": "판정", "패턴": [P.이름 for P in 묶음], "입력": repr(일)[:150], "문제": repr(r)[:100]})
            종류[type(r).__name__] = 종류.get(type(r).__name__, 0) + 1
    return 문제, 종류


def _본문(g):
    자료 = {}
    if g.random() < 0.85:
        자료["패턴"] = g.choice([[], ["최빈"], ["최빈", "중앙값"], ["완화", "켤레평균"], ["리액터"], ["작업자풀", "적응차수"],
                              ["DB캐시"], "최빈", [1], ["없는"], ["홀수", "홀수"]])
    if g.random() < 0.3:
        자료["일들"] = [g.choice([[[0, 2], 50, 0.3, 7], [2, 10, 1.0, 10], {"사건": "기준변경", "값": 3}, {"사건": 1}, None, [1, 2]])
                      for _ in range(g.choice([0, 1, 5, 1001]))]
    if g.random() < 0.2:
        자료["허용범위"] = g.choice([[0, 1], [1, 0], [0.8, 0.9], ["a", 1], [0, 1, 2]])
    if g.random() < 0.9:
        자료["입력"] = g.choice([[[0, 2], 2000, 0.3, 7], [[g.uniform(-2, 2), g.uniform(-2, 2)], g.choice([10, 500]), g.random(), 7],
                              [2, 10, 1.0, 10], [None, 1, 1, 1], [[[0, 2], [1, 1]], 100, 0.5, 6], [1, 2, 3], "x",
                              [[0, 2], 10 ** 9, 0.5, 7], [[0, 2], 10, [0.5], 7], [{"a": 1}, 10, 0.5, 7]])
    b = json.dumps(자료, ensure_ascii=g.random() < 0.5).encode()
    r = g.random()
    if r < 0.6:
        return b
    if r < 0.7 and b:
        return b[:g.randrange(len(b))]
    if r < 0.8 and b:
        b = bytearray(b)
        for _ in range(g.randrange(1, 5)):
            b[g.randrange(len(b))] = g.randrange(256)
        return bytes(b)
    if r < 0.87:
        return b"[" * g.choice([100, 5000, 60000])
    return g.choice([b"NaN", b"", b"null", b'"s"', b"\xff\xfe", b'{"\xed\xa0\x80": 1}', b'{"x": 1e999}'])


def HTTP퍼징(g, 횟수):
    문제, 상태수 = [], {}
    경로들 = ["/판정"] * 6 + ["/판정/일괄"] * 3 + ["/인증"] * 2 + ["/패턴", "/예외목록", "/건강", "/", "/판정/", "/%ED%8C%90",
                                                      "/\udcff", "/" + "a" * 3000]
    for _ in range(횟수):
        본문 = _본문(g)
        environ = {"REQUEST_METHOD": g.choice(["POST"] * 6 + ["GET", "PUT", "", "post"]), "PATH_INFO": g.choice(경로들),
                   "CONTENT_LENGTH": g.choice([str(len(본문))] * 6 + ["", "-1", "abc", "99999999", " 5", "0"]),
                   "wsgi.input": io.BytesIO(본문)}
        받은 = {}
        try:
            바이트 = b"".join(앱(environ, lambda s, h, 받은=받은: 받은.update(상태=int(s.split()[0]), 헤더=dict(h))))
        except Exception as e:                              # noqa: BLE001
            문제.append({"입구": "HTTP", "입력": repr(본문[:80]), "문제": f"앱 밖으로 raise {type(e).__name__}"})
            continue
        상태수[받은["상태"]] = 상태수.get(받은["상태"], 0) + 1
        사유 = []
        if 받은["상태"] >= 500:
            사유.append(f"상태 {받은['상태']}")
        try:
            if not isinstance(json.loads(바이트), dict):
                사유.append("JSON 객체 아님")
        except ValueError:
            사유.append("JSON 아님")
        if b"Traceback" in 바이트 or 여기.encode() in 바이트:
            사유.append("스택·경로 노출")
        if 받은["헤더"]["Content-Length"] != str(len(바이트)):
            사유.append("Content-Length 불일치")
        if 사유:
            문제.append({"입구": "HTTP", "입력": repr(본문[:80]), "문제": ", ".join(사유)})
    return 문제, {str(k): v for k, v in sorted(상태수.items())}


def main(횟수=10000, seed=20261210):
    g = random.Random(seed)
    시작 = time.perf_counter()
    p1, 종류 = 판정퍼징(g, 횟수)
    p2, 상태 = HTTP퍼징(g, 횟수)
    요약 = {"판정": 횟수, "결과 종류": 종류, "HTTP": 횟수, "상태": 상태, "문제": len(p1) + len(p2),
          "시간_s": round(time.perf_counter() - 시작, 1), "seed": seed}
    with open(os.path.join(여기, "퍼징_결과.json"), "w", encoding="utf-8") as f:
        json.dump({"요약": 요약, "문제": (p1 + p2)[:200]}, f, ensure_ascii=False, indent=1)
    for x in (p1 + p2)[:10]:
        print(" ", x)
    print(f"판정 {횟수}회 {종류} / HTTP {횟수}회 {상태} / 문제 {요약['문제']}개 ({요약['시간_s']} s)")
    from 보안 import 저장소
    저장소.기록("퍼징", [("요약", 요약)] + [(f"문제{i}", x) for i, x in enumerate((p1 + p2)[:100])])
    return 요약["문제"] == 0 and not 앱.경계기록


if __name__ == "__main__":
    raise SystemExit(0 if main() else 1)
