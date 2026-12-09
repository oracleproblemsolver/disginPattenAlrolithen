"""형제가림 — 패턴 조합에서 '조용히 사라지는 정의'와 '인스턴스가 나눠 쓰는 상태'를 클래스 정보만으로 찾는 사전 검사

칸 선언(충돌)은 믹스인이 정직하게 적었을 때만 동작한다. 형제가림은 선언 없이 클래스 자체를 읽는다.

    가림      이름 x를 MRO에서 먼저 정의한 클래스 W가 있고, 같은 x를 정의한 다른 클래스 S가 W의 조상이 아니며(형제),
              W의 x가 super()로 x를 이어 부르지 않으면 → S의 x는 실행되지 않는다.        (정확도: 기능이 조용히 사라짐)
              조상을 덮어쓰는 것은 보통의 재정의라 보지 않는다. 형제를 덮어쓰는 것만 본다.
              규칙 = "엄격"  형제를 덮어쓰면 모두 본다 (판정 v4처럼 모든 믹스인이 같은 틀의 협력형일 때)
              규칙 = "경쟁"  W와 S의 공통 조상이 x를 정의할 때만 본다 — 두 형제가 같은 훅을 서로 다르게 바꾸는 경우.
                             관계없는 기반 클래스의 메서드를 믹스인이 대신하는 관용구(예: ThreadingMixIn)는 보지 않는다
    공유상태  믹스인 클래스 몸체에 list·dict·set·deque 같은 가변 값이 있으면 모든 인스턴스가 하나를 나눠 쓴다.
              요청 하나 = 인스턴스 하나라는 격리가 깨진다.                              (보안: 요청 사이에 데이터가 섞임)
              규칙 = "엄격"  가변 클래스 속성이면 모두 본다
              규칙 = "경쟁"  어느 메서드가 그 값을 제자리에서 바꿀 때만 본다 (읽기만 하는 상수 목록은 보지 않는다)

의도를 표시하면 경고하지 않는다 (일반 코드에서는 형제를 일부러 덮어쓰는 믹스인이 흔하다)
    @의도된_재정의            이 메서드는 형제 믹스인의 같은 이름을 일부러 대신한다
    공유_허용 = ("이름", …)    이 가변 클래스 속성은 일부러 모든 인스턴스가 나눠 쓴다

raise·try 없이 동작한다. 소스를 읽을 수 없는 메서드는 판단하지 않는다(오탐을 피하려고 '가림 아님'으로 둔다).
"""
import ast
import inspect
import linecache
import textwrap
import types
from collections import deque

_내장 = {"__module__", "__qualname__", "__doc__", "__dict__", "__weakref__", "__annotations__", "__firstlineno__",
        "__static_attributes__", "__orig_bases__", "__parameters__", "__slots__", "__abstractmethods__", "_abc_impl",
        "__classcell__", "__init_subclass__", "__class_getitem__", "__hash__", "__eq__", "__repr__", "__str__",
        "공유_허용",
        "_fields", "_field_defaults", "_member_map_", "_member_names_", "_value2member_map_",  # NamedTuple·Enum이
        "_hashable_values_", "_unhashable_values_", "_unhashable_values_map_", "_member_type_", "_value_repr_"}  # 만드는 표
_가변 = (list, dict, set, deque, bytearray)
_C함수 = (types.BuiltinFunctionType, types.WrapperDescriptorType, types.MethodDescriptorType,
         types.MethodWrapperType, types.ClassMethodDescriptorType)
_바꾸는메서드 = {"append", "extend", "insert", "pop", "remove", "clear", "sort", "reverse", "add", "discard", "update",
              "setdefault", "popitem", "appendleft", "extendleft", "popleft", "rotate", "difference_update",
              "intersection_update", "symmetric_difference_update", "__setitem__", "__delitem__", "__iadd__"}


def 의도된_재정의(f):
    """형제 믹스인의 같은 이름을 일부러 대신한다는 표시"""
    f.의도된_재정의 = True
    return f


def _함수(v):
    if isinstance(v, (staticmethod, classmethod)):
        return v.__func__
    if isinstance(v, property):
        return v.fget
    return v if inspect.isfunction(v) else None


def _super류(호출):
    """super(), super(C, self), _safe_super(C, self)처럼 이름에 super가 들어간 호출"""
    f = 호출.func
    이름 = f.id if isinstance(f, ast.Name) else f.attr if isinstance(f, ast.Attribute) else ""
    return "super" in 이름


def _소스트리(f):
    """함수의 소스 AST (읽을 수 없으면 None). raise 없이 linecache로 읽는다."""
    코드 = getattr(f, "__code__", None)
    줄들 = linecache.getlines(코드.co_filename) if 코드 else []
    if not 줄들:
        return None
    return ast.parse(textwrap.dedent("".join(inspect.getblock(줄들[코드.co_firstlineno - 1:]))))


def _바뀌는가(mro, 이름):
    """MRO의 어느 메서드가 self.이름 / cls.이름 을 제자리에서 바꾸는가
    (.append 같은 바꾸는 메서드를 부르거나 넘김, 첨자 대입·삭제, += 같은 증분 대입)"""
    def 대상(n):
        return isinstance(n, ast.Attribute) and n.attr == 이름
    for c in mro:
        for v in vars(c).values():
            f = _함수(v)
            트리 = _소스트리(f) if f is not None else None
            for n in (ast.walk(트리) if 트리 else ()):
                if isinstance(n, ast.Attribute) and n.attr in _바꾸는메서드 and 대상(n.value):
                    return True
                if isinstance(n, (ast.Assign, ast.AugAssign, ast.Delete)):
                    for 표적 in (n.targets if isinstance(n, (ast.Assign, ast.Delete)) else [n.target]):
                        if (isinstance(표적, ast.Subscript) and 대상(표적.value)) or (isinstance(n, ast.AugAssign) and 대상(표적)):
                            return True
    return False


def _super로_잇는가(f, 이름):
    """f의 소스에 super().이름 호출이 있는가. 소스를 읽을 수 없으면 True(판단하지 않음)."""
    트리 = _소스트리(f)
    if 트리 is None:
        return True
    for n in ast.walk(트리):
        if isinstance(n, ast.Attribute) and n.attr == 이름 and isinstance(n.value, ast.Call) and _super류(n.value):
            return True
    return False


def 검사(cls, 기반=(object,), 무시=(), 규칙="엄격"):
    """cls의 MRO에서 형제 가림과 공유 가변 상태를 찾는다.
    기반 클래스(프레임워크 뼈대)는 검사하지 않고, 무시에 적은 이름(프레임워크의 메타데이터)은 보지 않는다.
    반환: [(종류, 이름, 이긴 클래스, [가려진 클래스…])]"""
    문제 = []
    mro = [c for c in cls.__mro__ if c not in 기반]
    이름들 = {k for c in mro for k in vars(c) if k not in _내장 and k not in 무시}
    for 이름 in sorted(이름들):
        정의 = [c for c in mro if 이름 in vars(c)]
        if len(정의) < 2:
            continue
        W = 정의[0]
        가려진 = [S for S in 정의[1:] if S not in W.__mro__]
        if 규칙 == "경쟁":
            가려진 = [S for S in 가려진
                    if any(이름 in vars(A) for A in W.__mro__ if A is not object and A in S.__mro__)]
        f = _함수(vars(W)[이름])
        if not 가려진 or isinstance(vars(W)[이름], _C함수):              # C로 구현된 메서드는 판단하지 않는다
            continue
        if f is not None and (getattr(f, "의도된_재정의", False) or _super로_잇는가(f, 이름)):
            continue
        문제.append(("가림", 이름, W.__name__, [S.__name__ for S in 가려진]))
    for c in mro:
        허용 = set(vars(c).get("공유_허용", ()))
        for k, v in vars(c).items():
            if (k not in _내장 and not k.startswith("__") and k not in 허용 and isinstance(v, _가변)
                    and (규칙 == "엄격" or _바뀌는가(cls.__mro__, k))):          # 경쟁 규칙: 실제로 바꾸는 메서드가 있을 때만
                문제.append(("공유상태", k, c.__name__, []))
    return 문제
