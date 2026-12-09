"""백엔드 MVC 검증 → 판정.db 백엔드검증, HTTP상태

  1. 단건   : 정상 값이 모델(판정틀)과 같음 / 기각은 200 / 검문 거부는 422
  2. 요청   : 형식·NaN·깊은 중첩·크기·메서드·경로·기능 허용 목록·칸 충돌 → 400/404/405/413
  3. 일괄   : 항목별 결과가 단건 200번과 같음, 잘못된 항목은 그 자리에서만 거부
  4. 경계   : 모델 내부 오류 → 500, 응답에 스택·메시지 노출 없음
  5. 동시성 : 스레드 8개 × 25요청, 결과가 순차와 같음
  6. raise  : 정상·기각·거부 요청 300회의 우리 코드 raise 수 (3.12+)
  7. 실서버 : wsgiref 서버를 띄워 실제 HTTP 로 단건·일괄·한글 경로 호출
  8. 속도   : 단건 요청 1회, 일괄 200항목 1회 vs 단건 200회
실행: python test_백엔드.py
"""
import io
import json
import os
import statistics
import sys
import threading
import time
import urllib.request
from concurrent.futures import ThreadPoolExecutor

여기 = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, 여기)

import 핵심 as H  # noqa: E402
from 백엔드.서버 import 앱만들기  # noqa: E402
from 백엔드.컨트롤러 import HTTP상태목록  # noqa: E402
from 보안 import 저장소  # noqa: E402


def 호출(앱, 메서드, 경로, 본문=None):
    if isinstance(본문, (dict, list)):
        b = json.dumps(본문, ensure_ascii=False).encode()
    elif isinstance(본문, str):
        b = 본문.encode()
    else:
        b = 본문 or b""
    env = {"REQUEST_METHOD": 메서드, "PATH_INFO": 경로.encode("utf-8").decode("latin-1"),   # WSGI 규약대로
           "CONTENT_LENGTH": str(len(b)), "wsgi.input": io.BytesIO(b)}
    상태 = []
    r = b"".join(앱(env, lambda s, h: 상태.append(s)))
    return int(상태[0].split()[0]), json.loads(r)


def 검사():
    앱 = 앱만들기(기록=False)
    d = H.판정틀()
    결과 = {}

    # 1. 단건
    s, b = 호출(앱, "POST", "/판정", {"판정": [[0, 2], 2000, 0.3, 6]})
    결과["단건.정상"] = s == 200 and b["값"] == d.판정(2j, 2000, 0.3, 6)
    s, b = 호출(앱, "POST", "/판정", {"기능": ["합성", "최빈"], "판정": {"연산자": [0, 2], "횟수": 2000, "확률": 0.3, "기준": 6}})
    from 조합 import 믹스인 as V
    결과["단건.조합"] = s == 200 and abs(b["값"] - type("c", (V.합성M, V.최빈M), {})().판정(2j, 2000, 0.3, 6)) < 1e-12
    s, b = 호출(앱, "POST", "/판정", {"판정": [[0, 2], 10, 1.0, 10]})
    결과["단건.기각_200"] = s == 200 and b["판정"] == "기각"
    s, b = 호출(앱, "POST", "/판정", {"판정": [[0, 2], 100, 1.5, 7]})
    결과["단건.검문거부_422"] = s == 422 and b["종류"] == "확률거부"
    s, b = 호출(앱, "POST", "/판정", '{"판정": [1e400, 100, 0.3, 7]}')     # 1e400 → float 무한대로 해석됨
    결과["단건.무한대_422"] = s == 422 and b["종류"] == "연산자거부"

    # 2. 요청 단계
    기대 = {
        "형식": (("POST", "/판정", "{bad"), 400, "형식거부"),
        "NaN": (("POST", "/판정", '{"판정":[[0,2],100,NaN,7]}'), 400, "스키마거부"),
        "깊은중첩": (("POST", "/판정", "[" * 20000 + "]" * 20000), 400, "형식거부"),
        "크기": (("POST", "/판정", " " * (64 * 1024 + 1)), 413, "크기거부"),
        "메서드": (("GET", "/판정", None), 405, "메서드거부"),
        "경로": (("POST", "/없음", "{}"), 404, "경로거부"),
        "기능_허용밖": (("POST", "/판정", {"기능": ["기록"], "판정": [[0, 2], 100, 0.3, 7]}), 400, "기능거부"),
        "기능_충돌": (("POST", "/판정", {"기능": ["해석", "소수"], "판정": [[0, 2], 100, 0.3, 7]}), 400, "기능거부"),
        "스키마": (("POST", "/판정", {"판정": [[0, 2], 100]}), 400, "스키마거부"),
        "일괄_초과": (("POST", "/판정/일괄", {"일들": [[[0, 2], 10, 0.3, 7]] * 1001}), 413, "크기거부"),
    }
    for 이름, (인자, 상태, 종류) in 기대.items():
        s, b = 호출(앱, *인자)
        결과[f"요청.{이름}"] = s == 상태 and b.get("종류") == 종류

    # 3. 일괄
    일들 = [[[0, 2], 2000, round(0.05 * (i % 19 + 1), 2), 6 + i % 2] for i in range(200)]
    일들[37] = [[0, 2], -1, 0.3, 7]
    일들[99] = [[0, 2], 10, 1.0, 10]
    s, b = 호출(앱, "POST", "/판정/일괄", {"기능": ["합성"], "일들": 일들})
    단건들 = [호출(앱, "POST", "/판정", {"기능": ["합성"], "판정": 일}) for 일 in 일들]
    일치 = all(r["상태"] == s1 and r.get("값", r.get("종류")) is not None
               and (abs(r["값"] - b1["값"]) < 1e-9 if "값" in r else r["종류"] == b1["종류"])
               for r, (s1, b1) in zip(b["결과"], 단건들))
    결과["일괄.단건과_일치"] = s == 200 and b["개수"] == 200 and 일치
    결과["일괄.잘못된_항목만_거부"] = b["결과"][37]["상태"] == 422 and b["결과"][99]["판정"] == "기각" \
        and sum(r["상태"] != 200 for r in b["결과"]) == 1

    # 4. 경계: 모델 내부 오류
    고장 = 앱만들기(기록=False)
    고장.모델.단건 = lambda 기능들, 일: {}["비밀_내부_키"]
    s, b = 호출(고장, "POST", "/판정", {"판정": [[0, 2], 100, 0.3, 7]})
    결과["경계.500_노출없음"] = s == 500 and "비밀" not in json.dumps(b, ensure_ascii=False) and 고장.경계기록 == ["KeyError"]

    # 5. 동시성
    요청들 = [{"기능": ["완화"], "판정": [[0, 2], 2000, round(0.05 * (i % 19 + 1), 2), 6 + i % 3]} for i in range(200)]
    순차 = [호출(앱, "POST", "/판정", q) for q in 요청들]
    with ThreadPoolExecutor(8) as 풀:
        병렬 = list(풀.map(lambda q: 호출(앱, "POST", "/판정", q), 요청들))
    결과["동시성.순차와_같음"] = 병렬 == 순차

    # 6. raise
    if hasattr(sys, "monitoring"):
        M, n = sys.monitoring, [0]
        def 셈(code, off, exc):
            if code.co_filename.startswith(여기):
                n[0] += 1
        M.use_tool_id(5, "세기")
        M.register_callback(5, M.events.RAISE, 셈)
        M.set_events(5, M.events.RAISE)
        for i in range(100):
            호출(앱, "POST", "/판정", {"판정": [[0, 2], 2000, 0.3, 6]})
            호출(앱, "POST", "/판정", {"판정": [[0, 2], 10, 1.0, 10]})
            호출(앱, "POST", "/판정", {"판정": [[0, 2], 100, 1.5, 7]})
        M.set_events(5, 0)
        M.free_tool_id(5)
        결과["raise.정상_기각_거부_300요청"] = n[0] == 0
        raise수 = n[0]
    else:
        raise수 = None

    # 7. 실서버
    from wsgiref.simple_server import WSGIRequestHandler, make_server

    class 조용(WSGIRequestHandler):
        def log_message(self, *a):
            pass

    서버 = make_server("127.0.0.1", 0, 앱만들기(기록=False), handler_class=조용)
    포트 = 서버.server_port
    threading.Thread(target=서버.serve_forever, daemon=True).start()

    def http(경로, 본문):
        q = urllib.request.Request(f"http://127.0.0.1:{포트}{urllib.request.quote(경로)}",
                                   data=json.dumps(본문).encode(), method="POST",
                                   headers={"Content-Type": "application/json"})
        with urllib.request.urlopen(q, timeout=10) as r:
            return r.status, json.loads(r.read())
    s1, b1 = http("/판정", {"판정": [[0, 2], 2000, 0.3, 6]})
    s2, b2 = http("/judge/batch", {"일들": [[[0, 2], 2000, 0.3, 6]] * 3})
    서버.shutdown()
    결과["실서버.한글경로_단건"] = s1 == 200 and b1["값"] == d.판정(2j, 2000, 0.3, 6)
    결과["실서버.ASCII경로_일괄"] = s2 == 200 and b2["개수"] == 3

    # 8. 속도
    def 잰다(f, R):
        값 = []
        for _ in range(5):
            t = time.perf_counter()
            for _ in range(R):
                f()
            값.append((time.perf_counter() - t) / R * 1e3)
        return round(statistics.median(값), 3)
    일200 = [[[0, 2], 2000, round(0.05 * (i % 19 + 1), 2), 6 + i % 2] for i in range(200)]
    속도 = {"모델_직접_단건_ms": 잰다(lambda: d.판정(2j, 2000, 0.3, 6), 300),
           "HTTP층_단건_ms": 잰다(lambda: 호출(앱, "POST", "/판정", {"판정": [[0, 2], 2000, 0.3, 6]}), 300),
           "단건요청_200회_ms": 잰다(lambda: [호출(앱, "POST", "/판정", {"판정": 일}) for 일 in 일200], 3),
           "일괄요청_200항목_ms": 잰다(lambda: 호출(앱, "POST", "/판정/일괄", {"일들": 일200}), 10)}
    return 결과, 속도, raise수


def main():
    결과, 속도, raise수 = 검사()
    db = 저장소.열기(os.path.join(여기, "판정.db"))
    거부 = 저장소.저장(db, "백엔드검증", [(k, {"통과": v}) for k, v in 결과.items()]
                     + [("속도", 속도), ("raise", {"정상_기각_거부_300요청": raise수})], 비우기=True)
    거부 += 저장소.저장(db, "HTTP상태", list(HTTP상태목록().items()), 비우기=True)
    for k, v in 결과.items():
        print(f"[{'통과' if v else '실패'}] {k}")
    print("속도:", 속도, "| raise:", raise수, "| 저장 거부:", 거부)
    통과 = sum(결과.values())
    print(f"{통과}/{len(결과)} 통과")
    return 통과 == len(결과) and not 거부


if __name__ == "__main__":
    raise SystemExit(0 if main() else 1)
