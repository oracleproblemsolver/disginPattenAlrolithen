"""형제가림을 실제 코드(Django, 표준 라이브러리)의 다중 상속 클래스에 돌린다.
사용: python 실제코드.py → 실제코드_결과.json
"""
import importlib
import inspect
import json
import os
import pkgutil
import sys
import warnings

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from 조합 import 형제가림  # noqa: E402

warnings.filterwarnings("ignore")


def 장고_준비():
    import django
    from django.conf import settings
    settings.configure(
        INSTALLED_APPS=["django.contrib.admin", "django.contrib.auth", "django.contrib.contenttypes",
                        "django.contrib.sessions", "django.contrib.messages", "django.contrib.sites",
                        "django.contrib.flatpages", "django.contrib.redirects", "django.contrib.sitemaps"],
        DATABASES={"default": {"ENGINE": "django.db.backends.sqlite3", "NAME": ":memory:"}},
        SECRET_KEY="실험", USE_TZ=True, SITE_ID=1, STATIC_URL="/static/")
    django.setup()


def 모듈들(패키지):
    """패키지와 그 아래 모듈을 차례로 가져온다. 가져올 수 없는 것(선택 의존성, 설정 필요)은 건너뛴다."""
    try:
        p = importlib.import_module(패키지)
    except Exception:  # noqa: BLE001
        return
    yield p
    for m in pkgutil.iter_modules(getattr(p, "__path__", []) or [], 패키지 + "."):
        if any(s in m.name for s in (".tests", ".test.", "migrations", "__main__", "idlelib", "turtledemo", ".gis")):
            continue
        yield from 모듈들(m.name)


def 다중상속_클래스(모듈목록):
    본 = {}
    for mod in 모듈목록:
        for 이름, c in vars(mod).items():
            if inspect.isclass(c) and c.__module__ == mod.__name__ and len([b for b in c.__bases__ if b is not object]) >= 2:
                본[f"{c.__module__}.{c.__qualname__}"] = c
    return 본


def 검사묶음(이름, 클래스들, 규칙):
    결과 = {}
    for k, c in sorted(클래스들.items()):
        try:
            문제 = 형제가림.검사(c, 규칙=규칙)
        except Exception as e:  # noqa: BLE001
            문제 = [("오류", type(e).__name__, "", [])]
        if 문제:
            결과[k] = [{"종류": a, "이름": b, "이긴쪽": w, "가려진쪽": s} for a, b, w, s in 문제]
    가림 = {k: [x for x in v if x["종류"] == "가림"] for k, v in 결과.items()}
    가림 = {k: v for k, v in 가림.items() if v}
    공유 = {k: [x for x in v if x["종류"] == "공유상태"] for k, v in 결과.items()}
    공유 = {k: v for k, v in 공유.items() if v}
    print(f"{이름}: 다중 상속 클래스 {len(클래스들)}개 → 가림 {len(가림)}개 클래스 "
          f"({sum(map(len, 가림.values()))}건), 공유상태 {len(공유)}개 클래스")
    return {"클래스수": len(클래스들), "가림": 가림, "공유상태": 공유}


def main():
    장고_준비()
    장고 = 다중상속_클래스(모듈들("django"))
    표준목록 = ["socketserver", "http.server", "xmlrpc.server", "logging", "unittest", "email", "json", "http.client",
             "urllib", "concurrent.futures", "asyncio", "multiprocessing", "collections", "importlib", "tkinter",
             "argparse", "configparser", "zipfile", "tarfile", "ssl", "smtplib", "imaplib", "wsgiref", "xml"]
    표준모듈 = []
    for 패키지 in 표준목록:
        try:
            표준모듈 += list(모듈들(패키지))
        except Exception:  # noqa: BLE001
            pass
    표준 = 다중상속_클래스(표준모듈)
    결과 = {}
    for 규칙 in ("엄격", "경쟁"):
        결과[f"Django {__import__('django').__version__} · {규칙}"] = 검사묶음(f"Django · {규칙}", 장고, 규칙)
        결과[f"표준 라이브러리 (Python {sys.version.split()[0]}) · {규칙}"] = 검사묶음(f"표준 라이브러리 · {규칙}", 표준, 규칙)
    json.dump(결과, open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "실제코드_결과.json"), "w",
                       encoding="utf-8"), ensure_ascii=False, indent=1)


if __name__ == "__main__":
    main()
