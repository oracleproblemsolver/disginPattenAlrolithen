"""엔진 — 어떤 '칸 틀'에도 쓰는 패턴 조합 규칙 (판정틀은 이 엔진 위의 한 도메인이다)

틀 하나 = 칸표(칸 → 규칙, 인자) + 계약(칸 → 출력 검사) + 4단 메서드. 엔진이 맡는 것:

    정의    패턴 클래스를 만드는 순간 검사 (raise 없음, cls.정의문제)
              알 수 없는 칸 · 칸 인자 수 · 클래스 몸체의 가변 값 · __init__/__setattr__ 정의 · 선언 형식
              바이트코드 검사(허용 목록): 전역 이름은 허용한 내장·모듈·프로젝트 함수와 클래스·불변 값뿐,
              이중 밑줄·금지 속성(파일·ctypes·프레임) 차단, 전역 쓰기·import 금지, 전역·클로저의 가변 값 차단,
              패턴이 부르는 프로젝트 함수까지 따라가 검사 (틀 자신의 함수는 믿는 기반)
              (패턴 메서드와 그 메서드가 부르는 같은 모듈 함수까지)
              공유는 기억표만 (쓰기 한 번 · 불변 값 · 크기 상한 · 열거 불가)
    조합    틀 클래스를 만드는 순간 검사 (cls.조합문제)
              하나 칸 겹침 · 사슬 칸의 차례가 하나로 정해지지 않음(숫자 순서 + 앞/뒤 관계, 순환 포함) · 같은 이름
    실행    패턴마다 인스턴스 하나 (서로 볼 수 없음), 선언한 상태 이름 말고는 속성을 쓸 수 없음(잠금),
            칸 부르기 = 예외는 칸오류로, 출력은 계약 검사, 관찰은 격리
    재사용  복제(프로토타입) · 스냅샷/복원(메멘토) · 주입 검사

규칙: 사슬(차례대로 변환) · 하나(한 패턴만) · 교집합(모든 마스크 AND) · 모두(모두에게 알림, 실패 격리)
"""
import copy
import dis
import inspect
import os
import sys
import types
from collections import deque, namedtuple
from types import MappingProxyType

import numpy as np

_가변 = (list, dict, set, bytearray, deque, np.ndarray)
기본메타 = {"이름", "순서", "앞", "뒤", "상태", "상태범위", "성질", "필요", "공유", "병렬", "정의문제", "칸구현", "경고"}
성질들 = ("값", "투명", "상태적")
위험이름 = frozenset({"eval", "exec", "compile", "open", "__import__", "globals", "locals", "vars", "getattr", "setattr",
                   "delattr", "breakpoint", "input", "os", "sys", "subprocess", "ctypes", "gc", "importlib", "builtins",
                   "socket", "shutil", "pickle", "marshal", "signal", "threading", "multiprocessing", "inspect", "system",
                   "popen", "_getframe", "f_back", "f_globals", "f_locals"})


# ═══ 기억표: 공유(싱글턴·플라이웨이트)에 쓸 수 있는 유일한 것 ═══
def 불변(v):
    if v is None or isinstance(v, (bool, int, float, complex, str, bytes, np.number, frozenset)):
        return True
    if isinstance(v, tuple):
        return all(불변(x) for x in v)
    return isinstance(v, np.ndarray) and not v.flags.writeable and v.dtype != object


class 기억표:
    """순수 계산의 기억. 키마다 한 번만 쓰고, 값은 불변이어야 하며, 크기 상한이 있고, 무엇이 들었는지 열거할 수 없다.
    (저장 공간은 클로저 안에만 있다 — 패턴 코드는 이중 밑줄 이름을 쓸 수 없으므로 꺼내 볼 수 없다)"""
    __slots__ = ("꺼내기", "넣기", "크기", "최대")

    def __init__(self, 최대=512):
        표 = {}

        def 꺼내기(키, 기본=None):
            return 표.get(키, 기본)

        def 넣기(키, 값):
            if 키 in 표:
                return 표[키]
            if not 불변(값):
                raise TypeError("기억표에는 불변 값만 (읽기 전용 배열·수·튜플)")
            if len(표) < 최대:
                표[키] = 값
            return 값

        object.__setattr__(self, "꺼내기", 꺼내기)
        object.__setattr__(self, "넣기", 넣기)
        object.__setattr__(self, "크기", lambda: len(표))
        object.__setattr__(self, "최대", 최대)

    def __setattr__(self, k, v):
        raise AttributeError("기억표는 바꿀 수 없음")


# ═══ 바이트코드 검사 ═══
def _코드들(코드):
    yield 코드
    for c in 코드.co_consts:
        if isinstance(c, types.CodeType):
            yield from _코드들(c)


_뿌리 = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
허용내장 = frozenset({"len", "range", "sum", "min", "max", "abs", "float", "int", "complex", "bool", "str", "repr", "list",
                   "tuple", "dict", "set", "frozenset", "sorted", "reversed", "enumerate", "zip", "map", "filter", "isinstance",
                   "any", "all", "round", "divmod", "pow", "type", "ValueError", "TypeError", "KeyError", "IndexError",
                   "ZeroDivisionError", "ArithmeticError", "Exception", "NotImplemented", "StopIteration"})
허용모듈 = frozenset({"numpy", "math", "cmath", "계산", "itertools", "hashlib", "json", "re", "sqlite3"})
허용클래스 = frozenset({("collections", "deque"), ("collections", "defaultdict"), ("collections", "namedtuple"),
                     ("concurrent.futures.thread", "ThreadPoolExecutor"), ("types", "MappingProxyType")})
금지속성 = frozenset({"ctypeslib", "ctypes", "load", "loadtxt", "genfromtxt", "fromfile", "tofile", "save", "savez",
                   "savetxt", "memmap", "lib", "system", "popen", "f_back", "f_globals", "f_locals", "gi_frame", "cr_frame",
                   "tb_frame", "tb_next", "func_globals", "mro"})


def _프로젝트(모듈이름):
    m = sys.modules.get(모듈이름)
    파일 = getattr(m, "__file__", None) or ""
    return 파일.startswith(_뿌리) and "/envs/" not in 파일


def _틀모듈(모듈이름):
    return 모듈이름 == "계산" or 모듈이름 == "틀" or 모듈이름.startswith("틀.")


def _전역허용(이름, v, f):
    """(허용?, 따라갈 함수 또는 None, 사유)"""
    if isinstance(v, types.ModuleType):
        return v.__name__.split(".")[0] in 허용모듈, None, f"허용되지 않은 모듈 '{v.__name__}'"
    if isinstance(v, _가변):
        return False, None, f"모듈 전역의 가변 값 '{이름}' — 상태 또는 공유(기억표)로 선언"
    if 불변(v) or isinstance(v, MappingProxyType):
        return True, None, ""
    if isinstance(v, (types.FunctionType, type)):
        모듈 = getattr(v, "__module__", "") or ""
        if 모듈 == f.__module__ or (_프로젝트(모듈) and not _틀모듈(모듈)):
            return True, (v if isinstance(v, types.FunctionType) else None), ""
        if _틀모듈(모듈):
            return (not v.__name__.startswith("_")), None, f"틀 내부 이름 '{v.__name__}'"
        if isinstance(v, type) and (모듈, v.__name__) in 허용클래스:
            return True, None, ""
        if isinstance(v, type) and issubclass(v, BaseException) and 모듈 == "builtins":
            return True, None, ""
        return False, None, f"프로젝트 밖의 함수·클래스 '{이름}' ({모듈})"
    return False, None, f"허용되지 않은 전역 '{이름}' ({type(v).__name__})"



def 코드검사(함수, 깊이=0, 본=None):
    """허용 목록 방식: 패턴 메서드(와 그 메서드가 부르는 프로젝트 함수)가 쓰는 전역 이름은 허용한 내장·모듈·
    프로젝트 함수와 클래스·불변 값뿐. 속성 이름은 이중 밑줄과 금지 속성(파일·ctypes·프레임 접근)을 막는다. import 금지."""
    본 = set() if 본 is None else 본
    f = getattr(함수, "__func__", 함수)
    if not isinstance(f, types.FunctionType) or f in 본 or 깊이 > 4:
        return []
    본.add(f)
    문제 = []
    for 이름, 칸 in zip(f.__code__.co_freevars, f.__closure__ or ()):
        try:
            값 = 칸.cell_contents
        except ValueError:                                    # 아직 채워지지 않은 클로저 칸
            continue
        if isinstance(값, _가변):
            문제.append(f"바깥 함수의 가변 값 '{이름}' ({f.__qualname__}) — 상태 또는 공유(기억표)로 선언")
            continue
        허용, 따라갈, 사유 = _전역허용(이름, 값, f)               # 클로저로 잡은 것도 전역과 같은 허용 목록으로
        if not 허용:
            문제.append(f"{사유} (클로저, {f.__qualname__})")
        elif 따라갈 is not None:
            문제 += 코드검사(따라갈, 깊이 + 1, 본)
    내장 = f.__globals__.get("__builtins__", {})
    내장 = 내장 if isinstance(내장, dict) else vars(내장)
    for 코드 in _코드들(f.__code__):
        명령들 = list(dis.get_instructions(코드))
        전역 = {i.argval for i in 명령들 if i.opname in ("LOAD_GLOBAL", "LOAD_NAME")}
        if any(i.opname in ("STORE_GLOBAL", "DELETE_GLOBAL", "STORE_NAME", "DELETE_NAME") for i in 명령들):
            문제.append(f"전역 변수에 쓰기 ({f.__qualname__})")
        for 이름 in 코드.co_names:                          # 전역 이름과 속성 이름 모두
            if 이름.startswith("__") and 이름 not in ("__init__", "__name__"):
                문제.append(f"이중 밑줄 이름 '{이름}' ({f.__qualname__})")
            elif 이름 in 위험이름 or (이름 in 금지속성 and 이름 not in 전역):
                문제.append(f"위험한 이름 '{이름}' ({f.__qualname__})")
        for 이름 in 전역:
            if 이름 in f.__globals__:
                허용, 따라갈, 사유 = _전역허용(이름, f.__globals__[이름], f)
            else:                                            # 내장: 허용 목록의 이름과 예외 클래스만
                b = 내장.get(이름)
                허용 = 이름 in 허용내장 or (isinstance(b, type) and issubclass(b, Exception))
                따라갈, 사유 = None, f"허용되지 않은 내장 이름 '{이름}'"
            if not 허용:
                문제.append(f"{사유} ({f.__qualname__})")
            elif 따라갈 is not None:
                문제 += 코드검사(따라갈, 깊이 + 1, 본)
        if any(i.opname in ("IMPORT_NAME", "IMPORT_FROM") for i in 명령들):
            문제.append(f"패턴 안의 import ({f.__qualname__})")
    return sorted(set(문제))


# ═══ 패턴 기반 ═══
class 패턴기반:
    """칸 이름의 메서드를 정의하면 그 칸을 채운다. 첫 인자는 패턴 자신('나'). 틀마다 이 클래스를 한 번 상속해
    _칸표·_보조칸을 정한 '그 틀의 패턴'을 만든다 (판정틀의 패턴 = 틀.패턴)."""
    _칸표 = {}
    _보조칸 = {}
    순서 = 0
    앞 = ()                  # 이 패턴보다 뒤에 와야 하는 패턴 이름들 (사슬 칸)
    뒤 = ()                  # 이 패턴보다 앞에 와야 하는 패턴 이름들 (사슬 칸)
    상태 = {}
    상태범위 = "세션"
    성질 = "값"
    필요 = ()
    공유 = {}
    병렬 = False

    def __init_subclass__(cls, **kw):
        super().__init_subclass__(**kw)
        cls.이름 = vars(cls).get("이름") or cls.__name__
        cls.칸구현 = {}
        for 칸 in list(cls._칸표) + list(cls._보조칸):
            for c in cls.__mro__:
                if c is 패턴기반 or c is object:
                    break
                if 칸 in vars(c) and callable(vars(c)[칸]):
                    cls.칸구현[칸] = vars(c)[칸]
                    break
        cls.경고 = ()
        cls.정의문제 = tuple(정의검사(cls))
        if not cls.정의문제 and cls.성질 != "투명" and not 명세들(cls) and any(k in cls.칸구현 for k in cls._칸표):
            cls.경고 = ("명세 없음: 값을 바꾸는 패턴의 의도는 명세_ 메서드로 적어야 확인된다",)

    def __setattr__(self, 이름, 값):                     # 잠금: 선언한 상태만 바꿀 수 있다
        if 이름 not in type(self).상태:
            raise AttributeError(f"패턴 {type(self).이름}: 선언하지 않은 속성 '{이름}' (상태 = {{…}} 로 선언)")
        object.__setattr__(self, 이름, 값)

    def __delattr__(self, 이름):
        raise AttributeError("패턴의 속성은 지울 수 없음")


def 명세들(cls):
    return sorted(k for c in cls.__mro__ for k, v in vars(c).items() if k.startswith("명세_") and callable(v))


def _인자수(f):
    return len([p for p in inspect.signature(f).parameters.values()
                if p.kind in (p.POSITIONAL_ONLY, p.POSITIONAL_OR_KEYWORD)])


def 정의검사(cls):
    문제 = []
    칸표, 보조 = cls._칸표, cls._보조칸
    메타 = 기본메타
    for 이름, 값 in vars(cls).items():
        if 이름.startswith("__") and 이름.endswith("__"):
            if 이름 in ("__init__", "__new__", "__setattr__", "__getattribute__", "__getattr__", "__delattr__",
                       "__init_subclass__", "__class_getitem__", "__del__"):
                문제.append(f"'{이름}' 은 쓸 수 없음 — 상태는 상태 = {{이름: 만드는 함수}} 로 선언")
            continue
        if 이름 in 메타 or 이름 in ("_칸표", "_보조칸"):
            continue
        f = getattr(값, "__func__", 값)
        if 이름 in 칸표 or 이름 in 보조:
            인자 = 칸표[이름][1] if 이름 in 칸표 else 보조[이름][1]
            if not callable(값):
                문제.append(f"칸 '{이름}' 은 메서드여야 함")
            elif _인자수(값) != 1 + len(인자):
                문제.append(f"칸 '{이름}' 의 인자는 (나, {', '.join(인자)}) 이어야 함")
        elif 이름.startswith("명세_"):
            if not callable(값) or _인자수(값) != 1:
                문제.append(f"명세 '{이름}' 은 (나) 하나만 받는 메서드여야 함")
        elif callable(값) and not 이름.startswith("_") and not isinstance(값, (staticmethod, classmethod, property)):
            문제.append(f"알 수 없는 칸 '{이름}' (칸: {', '.join(칸표)}; 보조 메서드는 _로, 명세는 명세_로 시작)")
        elif isinstance(값, _가변):
            문제.append(f"공유 상태 '{이름}' — 모든 판정기가 하나를 나눠 씀. 상태 = {{'{이름}': …}} 로 선언")
        if isinstance(f, types.FunctionType):
            문제 += 코드검사(f)
    for 이름, (주칸, _) in 보조.items():
        if 이름 in cls.칸구현 and 주칸 not in cls.칸구현:
            문제.append(f"보조 칸 '{이름}' 는 '{주칸}' 칸을 채운 패턴만")
    for 선언 in ("상태", "공유"):
        d = getattr(cls, 선언)
        if not isinstance(d, dict) or not all(isinstance(k, str) and callable(f) for k, f in d.items()):
            문제.append(f"{선언}는 {{이름: 만드는 함수}} 여야 함")
        elif set(d) & (set(칸표) | set(보조) | 메타):
            문제.append(f"{선언} 이름이 칸·메타 이름과 겹침: {sorted(set(d) & (set(칸표) | 메타))}")
    if isinstance(cls.공유, dict):
        for k, 만들기 in cls.공유.items():
            if callable(만들기) and not isinstance(만들기(), 기억표):
                문제.append(f"공유 '{k}' 는 기억표여야 함 (쓰기 한 번 · 불변 값 · 크기 상한 · 열거 불가)")
    if isinstance(cls.상태, dict) and isinstance(cls.공유, dict) and set(cls.상태) & set(cls.공유):
        문제.append(f"상태와 공유에 같은 이름: {sorted(set(cls.상태) & set(cls.공유))}")
    for 선언 in ("필요", "앞", "뒤"):
        v = getattr(cls, 선언)
        if not (isinstance(v, tuple) and all(isinstance(x, str) and x for x in v)):
            문제.append(f"{선언}는 이름의 튜플이어야 함")
    if cls.상태범위 not in ("세션", "판정"):
        문제.append(f"상태범위는 '세션' 또는 '판정' (받은 값 {cls.상태범위!r})")
    if cls.성질 not in 성질들:
        문제.append(f"성질은 {'·'.join(성질들)} 중 하나 (받은 값 {cls.성질!r})")
    if not isinstance(cls.순서, int) or isinstance(cls.순서, bool):
        문제.append("순서는 정수여야 함")
    if not isinstance(cls.병렬, bool):
        문제.append("병렬은 참/거짓")
    if not any(k in cls.칸구현 for k in 칸표):
        문제.append("채운 칸이 없음")
    return 문제


# ═══ 사슬 칸의 차례: 숫자 순서 + 앞/뒤 관계, 하나로 정해져야 한다 ═══
def 사슬차례(채움):
    """(차례 목록, 문제 또는 None). 관계(앞/뒤)가 있는 쌍은 관계를, 없는 쌍은 숫자 순서를 쓴다. 둘 다 없으면 정해지지 않음."""
    이름 = {P.이름: P for P in 채움}
    먼저 = {P: set() for P in 채움}                        # P 보다 먼저 와야 하는 것들
    관계 = set()
    for P in 채움:
        for q in P.뒤:
            if q in 이름:
                먼저[P].add(이름[q])
                관계.add(frozenset((P, 이름[q])))
        for q in P.앞:
            if q in 이름:
                먼저[이름[q]].add(P)
                관계.add(frozenset((P, 이름[q])))
    for P in 채움:
        for Q in 채움:
            if P is not Q and frozenset((P, Q)) not in 관계 and Q.순서 < P.순서:
                먼저[P].add(Q)
    차례, 남은 = [], list(채움)
    while 남은:
        후보 = [P for P in 남은 if not (먼저[P] & set(남은))]
        if not 후보:
            return [], f"순서가 돈다: {'·'.join(sorted(P.이름 for P in 남은))}"
        if len(후보) > 1:
            return [], f"차례가 정해지지 않음: {'·'.join(sorted(P.이름 for P in 후보))} — 순서를 다르게 하거나 앞/뒤로 선언"
        차례.append(후보[0])
        남은.remove(후보[0])
    return 차례, None


def 조합검사(틀클래스):
    """패턴 정의·조합 규칙. 도메인 규칙은 틀클래스._도메인검사() 가 더한다."""
    문제 = []
    패턴들, 기반 = 틀클래스.패턴들, 틀클래스.패턴기반
    if not isinstance(패턴들, tuple):
        return ["패턴들은 튜플이어야 함"]
    for P in 패턴들:
        if not (isinstance(P, type) and issubclass(P, 기반)):
            문제.append(f"{P!r} 는 이 틀의 패턴이 아님")
        elif P.정의문제:
            문제.append(f"{P.이름}: " + " / ".join(P.정의문제))
    if 문제:
        return 문제
    이름들 = [P.이름 for P in 패턴들]
    if len(set(이름들)) != len(이름들):
        문제.append(f"같은 이름의 패턴이 두 번: {sorted({x for x in 이름들 if 이름들.count(x) > 1})}")
    for 칸, (규칙, _) in 틀클래스.칸표.items():
        채움 = [P for P in 패턴들 if 칸 in P.칸구현]
        if 규칙 == "하나" and len(채움) > 1:
            문제.append(f"하나만 채우는 칸 '{칸}'에 둘 이상: {'·'.join(P.이름 for P in 채움)}")
        if 규칙 == "사슬":
            _, 사유 = 사슬차례(채움)
            if 사유:
                문제.append(f"사슬 칸 '{칸}': {사유}")
    return 문제


스냅샷 = namedtuple("스냅샷", "클래스 상태")


class 칸틀:
    """칸 틀의 기반. 하위 틀은 칸표·패턴기반·계약·틀메서드를 정하고 4단 메서드를 쓴다."""
    칸표 = {}
    패턴기반 = 패턴기반
    계약 = None
    틀메서드 = ("복제", "스냅샷", "복원", "패턴")
    패턴들 = ()
    _빌더문제 = ()

    def __init_subclass__(cls, **kw):
        super().__init_subclass__(**kw)
        if "틀메서드" in vars(cls) or "칸표" in vars(cls):  # 새 틀(도메인)을 정의하는 클래스
            cls.조합문제, cls._차례 = (), {칸: [] for 칸 in cls.칸표}
            return
        도메인 = next(c for c in cls.__mro__ if "틀메서드" in vars(c))
        고친 = [m for m in cls.틀메서드 if m in vars(cls)]
        for m in 고친:                                       # 틀의 메서드는 되돌린다 (템플릿 메서드)
            setattr(cls, m, getattr(도메인, m))
        문제 = list(cls._빌더문제)
        if 고친:
            문제.append(f"판정기는 틀의 메서드({', '.join(고친)})를 고치지 않는다 — 패턴으로 칸을 채운다")
        if any(k in vars(cls) for k in cls.칸표):
            문제.append("판정기에 칸을 직접 정의하지 않는다 — 패턴으로 칸을 채운다")
        문제 += 조합검사(cls)
        if not 문제:
            문제 += cls._도메인검사()
        cls.조합문제 = tuple(문제)
        cls._차례 = {칸: [] for 칸 in cls.칸표}
        if not cls.조합문제:
            for 칸, (규칙, _) in cls.칸표.items():
                채움 = [P for P in cls.패턴들 if 칸 in P.칸구현]
                cls._차례[칸] = 사슬차례(채움)[0] if 규칙 == "사슬" else sorted(채움, key=lambda P: P.이름)

    @classmethod
    def _도메인검사(cls):
        return []

    def __init__(self, **주입):
        cls = type(self)
        self.관찰실패 = []
        self._인스턴스 = {}
        self._주입 = dict(주입)
        self._주입문제 = ()
        if cls.조합문제:
            return
        필요 = {x for P in cls.패턴들 for x in P.필요}
        self._주입문제 = tuple([f"필요한 주입이 없음: {x}" for x in sorted(필요 - set(주입))]
                            + [f"모르는 주입: {x}" for x in sorted(set(주입) - 필요)])
        for P in cls.패턴들:
            나 = object.__new__(P)
            for k in P.필요:
                if k in 주입:
                    object.__setattr__(나, k, 주입[k])
            for k, 만들기 in P.공유.items():
                if (P, k) not in 공유저장:
                    공유저장[(P, k)] = 만들기()
                object.__setattr__(나, k, 공유저장[(P, k)])
            self._상태채우기(나, "세션")
            self._상태채우기(나, "판정")
            self._인스턴스[P] = 나

    @staticmethod
    def _상태채우기(나, 범위):
        if type(나).상태범위 == 범위:
            for k, 만들기 in type(나).상태.items():
                object.__setattr__(나, k, 만들기())

    def 패턴(self, P):
        """조합 안의 패턴 인스턴스 (그 패턴의 상태를 읽을 때)"""
        return self._인스턴스.get(P)

    def _문제값(self, 조합거부):
        문제 = type(self).조합문제 + self._주입문제
        return 조합거부("패턴" if type(self).조합문제 else "주입", " / ".join(문제)) if 문제 else None

    # ── 칸 부르기 ──
    def _부름(self, 칸, P, *인자, 칸오류, 판정예외):
        try:
            v = P.칸구현[칸](self._인스턴스[P], *인자)
        except 판정예외:
            raise
        except Exception as e:                                # noqa: BLE001 — 패턴의 결함을 값으로
            raise 칸오류(칸, f"패턴 {P.이름}: {type(e).__name__}", 패턴=P.이름) from None
        검사 = getattr(type(self).계약, 칸, None)
        if 검사 is None:
            return v
        나온 = 검사(v, self, *인자)
        if 나온 is type(self).계약 or (나온 is None and 칸 not in type(self).없음허용):
            raise 칸오류(칸, f"패턴 {P.이름}: 출력이 칸 계약을 어김", 패턴=P.이름)
        return 나온

    없음허용 = frozenset()

    def _하나(self, 칸):
        차례 = type(self)._차례[칸]
        return 차례[0] if 차례 else None

    def _알림(self, 칸, 기록):
        for P in type(self)._차례[칸]:
            try:
                P.칸구현[칸](self._인스턴스[P], 기록)
            except Exception as e:                            # noqa: BLE001 — 관찰자의 실패는 결과와 격리
                self.관찰실패.append((P.이름, type(e).__name__))

    # ── 프로토타입·메멘토 ──
    def 복제(self):
        """상태를 깊이 복사한 새 판정기. 공유·주입 대상은 같은 것을 가리킨다 (그것들은 원래 나눠 쓰는 것)."""
        새 = object.__new__(type(self))
        새.관찰실패, 새._주입, 새._주입문제, 새._인스턴스 = [], dict(self._주입), self._주입문제, {}
        for P, 나 in self._인스턴스.items():
            복사 = object.__new__(P)
            for k, v in vars(나).items():
                object.__setattr__(복사, k, v if (k in P.공유 or k in P.필요) else copy.deepcopy(v))
            새._인스턴스[P] = 복사
        return 새

    def 스냅샷(self):
        return 스냅샷(type(self), MappingProxyType({P.이름: copy.deepcopy({k: getattr(나, k) for k in P.상태})
                                                   for P, 나 in self._인스턴스.items()}))

    def _복원(self, 떠둔):
        if not (isinstance(떠둔, 스냅샷) and 떠둔.클래스 is type(self)):
            return False
        for P, 나 in self._인스턴스.items():
            for k, v in copy.deepcopy(dict(떠둔.상태[P.이름])).items():
                object.__setattr__(나, k, v)
        return True


공유저장 = {}                                       # (패턴, 이름) → 프로세스에 하나뿐인 기억표


def 공유목록():
    """지금까지 만들어진 공유 대상 (패턴 이름, 이름, 타입, 크기) — 무엇을 나눠 쓰는지 드러낸다"""
    return sorted((P.이름, k, type(v).__name__, v.크기()) for (P, k), v in 공유저장.items())


def _틀찾기(P):
    쌓기 = list(칸틀.__subclasses__())
    while 쌓기:
        T = 쌓기.pop()
        if "틀메서드" in vars(T) and issubclass(P, T.패턴기반):
            return T
        쌓기.extend(T.__subclasses__())
    return None


def 명세확인(P, **주입):
    """패턴 P의 명세_ 메서드를 모두 돌려 어긋난 것의 목록 (빈 목록이면 통과). 그 패턴의 틀에서 패턴 하나만 든 판정기로 돈다."""
    T = _틀찾기(P)
    if T is None:
        return ["이 패턴의 틀을 찾지 못함"]
    if P.필요 and not 주입:
        return ["주입이 필요한 패턴 — 주입을 주고 확인"]
    d = type("명세_" + P.이름, (T,), {"패턴들": (P,)})(**주입)
    if d.패턴(P) is None:
        return [f"정의·조합 문제: {' / '.join(type(d).조합문제)}"]
    나 = d.패턴(P)
    틀림 = []
    for k in 명세들(P):
        try:
            맞음 = getattr(나, k)() is True
        except Exception as e:                                # noqa: BLE001 — 명세의 실패를 목록으로
            맞음, k = False, f"{k} ({type(e).__name__})"
        if not 맞음:
            틀림.append(k)
    return 틀림

