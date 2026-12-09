"""서버 — WSGI 앱 (표준 라이브러리만)

  · 본문은 Content-Length 만큼만, 최대본문+1 까지만 읽는다(크기 공격 방지)
  · 예상 못 한 오류는 여기 경계 하나에서 500 으로 바꾸고, 스택 정보는 응답에 넣지 않는다
  · 요청 기록은 모델의 저장소로 (key → value)
실행: python -m 백엔드.서버 [포트]
"""
import os
import sys
import time
from http import HTTPStatus

여기 = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if 여기 not in sys.path:
    sys.path.insert(0, 여기)

from 백엔드 import 뷰 as 뷰모듈  # noqa: E402
from 백엔드.컨트롤러 import 최대본문, 판정컨트롤러  # noqa: E402
from 백엔드.모델 import 판정모델  # noqa: E402


def 앱만들기(db경로=None, 기록=True):
    모델 = 판정모델(db경로 if 기록 else None)
    컨트롤러 = 판정컨트롤러(모델)
    경계기록 = []

    def 앱(environ, start_response):
        t = time.perf_counter()
        길이문자 = environ.get("CONTENT_LENGTH") or "0"
        길이 = int(길이문자) if 길이문자.isdigit() else 최대본문 + 1
        본문 = environ["wsgi.input"].read(min(길이, 최대본문 + 1)) if 길이 else b""
        원경로 = environ.get("PATH_INFO", "/")
        if all(ord(c) < 256 for c in 원경로):              # WSGI: PATH_INFO 는 latin-1 로 풀린 바이트 → UTF-8 로 되돌림
            원경로 = 원경로.encode("latin-1").decode("utf-8", "replace")
        else:                                             # 서버가 이미 풀어 준 경로: 짝 없는 대리 문자만 대체 문자로
            원경로 = 원경로.encode("utf-8", "replace").decode("utf-8")
        요청 = {"메서드": environ.get("REQUEST_METHOD", "GET"), "경로": 원경로,
              "본문": 본문, "본문길이": 길이}
        try:                                              # 경계: 예상 못 한 오류만 (도메인 예외는 모델이 값으로 돌려줌)
            상태, 응답 = 컨트롤러.처리(요청)
            바이트 = 뷰모듈.직렬화(응답)
        except Exception as e:  # noqa: BLE001
            경계기록.append(type(e).__name__)
            상태, 바이트 = 500, 뷰모듈.직렬화({"판정": "오류", "종류": "내부 오류"})
        start_response(f"{상태} {HTTPStatus(상태).phrase}",
                       [("Content-Type", "application/json; charset=utf-8"), ("Content-Length", str(len(바이트))),
                        ("X-Content-Type-Options", "nosniff"), ("Cache-Control", "no-store")])
        모델.기록(요청["경로"], 상태, (time.perf_counter() - t) * 1e3)
        return [바이트]

    앱.모델, 앱.컨트롤러, 앱.경계기록 = 모델, 컨트롤러, 경계기록
    return 앱


def main():
    from wsgiref.simple_server import make_server
    포트 = int(sys.argv[1]) if len(sys.argv) > 1 and sys.argv[1].isdigit() else 8000
    with make_server("127.0.0.1", 포트, 앱만들기(os.path.join(여기, "판정.db"))) as 서버:
        print(f"http://127.0.0.1:{포트}  (POST /판정, POST /판정/일괄, GET /예외목록, GET /건강)")
        서버.serve_forever()


if __name__ == "__main__":
    main()
