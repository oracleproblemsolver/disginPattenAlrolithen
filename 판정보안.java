/*
 * ═══════════════════════════════════════════════════════════════════════════════════════
 *  판정보안.java — 판정 v3 시큐어 코딩 (문서 겸 구현, 단일 파일)
 * ═══════════════════════════════════════════════════════════════════════════════════════
 *
 *  실행   java 판정보안.java [결과폴더]          JDK 21 이상. 따로 컴파일할 필요 없음.
 *  결과   결과폴더/판정보안.<표>.tsv  (key → value)
 *         sqlite-jdbc 가 클래스패스에 있으면 결과폴더/판정보안.db 의 같은 이름 표에 저장한다.
 *         표: 예외목록 · 패턴검증 · 위험대응 · 보안검증 · 판정기록
 *
 *  v3(핵심.py + 패턴 27개 + v3조합.py)의 4단 형식을 그대로 옮겼다.
 *
 *      판정(…):
 *          for 미분연산자:          # 점화식을 넣는다
 *          if 독립시행:             # 매개변수(적분구간)를 낳는다
 *          try:
 *              return 종속변수      # 두 값이 서로소일 때만 허용
 *          except:                  # 나머지는 예외 처리
 *
 *  보안 코드는 판정틀과 예외 계층에만 있다. 27개 패턴은 칸만 바꾸고 규칙을 상속한다.
 *  main 의 자체 검사가 매번 아래 규칙을 확인하고 결과를 key → value 로 남긴다.
 *
 * ── 규칙 ────────────────────────────────────────────────────────────────────────────────
 *  R1  닫힌 예외 계층    판정예외는 sealed. 이 파일 밖에서 예외 타입(=처리기)을 끼워 넣을 수 없다.
 *                        처리기 `처리`는 추상 메서드라 처리기 없는 타입은 컴파일 단계에서 거부된다.
 *  R2  except 는 한 곳   판정틀.판정의 catch (판정예외) 하나. 처리기는 예외 타입이 상속한다.
 *                        Exception·Throwable 전체를 잡는 제품 코드는 없다.
 *  R3  낳기, 던지지 않기  try 밖의 칸(for·if)은 예외를 던지지 않고 문맥에 '낳는다'. try 첫 줄이 던진다.
 *  R4  입구 화이트리스트  횟수·확률·기준·연산자 형식을 입구에서 검사한다 (nan·음수·길이 불일치·모르는 형식 거부).
 *  R5  설정은 그 자리에서 h·차수·전략·구독자 setter 가 검사하고 틀리면 즉시 거부한다.
 *  R6  공개 결과 최소화   밖으로는 통과(값) / 기각됨(경로, 기준, 길이) / 거부(구역) 만 나간다.
 *                        예외는 메시지·스택을 만들지 않는다. 결과·기록 어디에도 입력값·소스 위치가 없다.
 *  R7  모든 자원에 상한   캐시(항목 + 바이트), 녹화, 우편함, 구독자, 합성 깊이·잎, 식 깊이, 스케줄 단계, 이력.
 *  R8  공유 상태 격리     캐시 key 에 전략 이름·설정 지문을 넣는다. 공유 배열은 읽기 전용(분포)이거나 복사본(마스크).
 *                        판정마다 바뀌는 값(완화 횟수 등)은 판정틀 필드가 아니라 호출 문맥에 둔다.
 *  R9  동적 코드 없음     코드 생성·리플렉션 호출·역직렬화·외부 프로세스·문자열 디스패치를 쓰지 않는다.
 *                        v3 가속.py 의 소스 생성 특수화는 JIT 에 맡긴다. 비지터는 Class 리터럴 표로 디스패치한다.
 *  R10 DB 는 출력 전용    key → value 로 쓰기만 한다. 판정 경로는 저장소를 읽지 않는다 (조회 SQL 없음).
 *                        SQL 은 바인딩만, 표 이름은 enum. 파일 권한 0600, 임시 파일 후 원자적 교체.
 *                        기록 실패는 판정예외로 바꾸지 않는다 (except 칸으로 되돌아가는 재귀 없음).
 *  R11 콜백 격리          구독자가 던진 예외는 판정 결과를 바꾸지 못한다 (구독자위험으로 기록만 남는다).
 *  R12 외부 사건 검증     리액터 로그는 도착 순서·값을 검사하고, 훅 교체는 허용된 규칙 타입(배수제외)으로만 한다.
 *
 *  try 문은 여섯 곳뿐이다 (자체 검사가 위치와 잡는 타입을 세어 보안검증 표에 남긴다).
 *    판정틀.판정의 except 칸(판정예외) · 통지의 구독자 격리(RuntimeException) · 기록소 쓰기 실패(IOException)
 *    · sqlite 드라이버 확인 · sqlite 연결 · sqlite 문장(SQLException → 롤백)
 *
 * ── v3 위험변수 → 대응 (자체 검사의 위험대응 표가 매번 확인) ─────────────────────────────
 *  연산자 증가극점 +500 → nan       결과가 유한하지 않으면 거부(수치)                     R4·R6
 *  연산자 nan / 파데 분모근          입구에서 거부(입력) / 결과 비유한이면 거부(수치)        R4
 *  횟수 음수 · float · 10⁷           int 타입 + 0 ≤ 횟수 ≤ 100 000                         R4·R7
 *  확률 음수 · nan · >1 · 길이불일치  입구에서 거부(입력). 이질 확률은 길이 = 횟수 강제        R4
 *  확률 tuple + 기본전략             전략이 형식을 확인하고 실패를 낳는다                    R3
 *  기준 0 · 음수                     기본 허용은 기준 ≥ 1, 음수는 입구에서 거부              R4
 *  차수 0 · 음수 · 200, h 0 · 음수   setter 에서 즉시 거부 (1 ≤ 차수 ≤ 8, 0 < h ≤ 1)        R5
 *  분포전략 None                     setter 에서 즉시 거부                                  R5
 *  구독자가 판정예외/일반예외를 던짐  격리. 결과는 정상값 그대로, 구독자위험만 기록          R11
 *  허용 훅 제자리 수정 · 길이 불일치  마스크는 복사본을 건넴 / 길이 다르면 거부(필드)        R8
 *  파데 캐시 무한 · 횟수 거대        캐시 항목·바이트 상한, 큰 분포는 캐시하지 않음          R7
 *  기각 해시 불일치                   equals·hashCode 를 (타입, 기준, 길이)로 일치            -
 *  상태 + 프로토타입 / 메멘토        복제는 기본 판정틀만, 상태 판정기의 차수 설정은 거부    R5
 *  데코레이터 + 프로토타입           복제는 통로(데코레이터)를 복사하지 않는다              R8
 *  프록시 설정 무시                  key 에 설정 지문, 저장소는 프록시마다(공유도 지문으로 분리) R8
 *  책임 연쇄 재사용                  완화 횟수는 호출 문맥에                                  R8
 *  싱글턴 + 브리지                   저장소 key 에 전략 이름                                  R8
 *  한단계 None · True                단계는 enum. null 이면 설정위험                          R4
 *  최대단계 도달                     조용히 끝내지 않고 최대단계도달 위험                     R7
 *  리액터 비정렬                     생성 시점에 사건순서위험                                 R12
 *  작업수 0                          점화식차례에서 설정위험                                  R5
 *  (보안 추가) 가속 exec             코드 생성 없음                                           R9
 *  (보안 추가) 프록시 DB 역직렬화    결과는 불변 record 로만 보관                              R9·R10
 *  (보안 추가) 위험 탐침 메시지 기록  메시지 대신 타입 경로만 기록                            R6
 * ═══════════════════════════════════════════════════════════════════════════════════════
 */

import java.io.ByteArrayOutputStream;
import java.io.IOException;
import java.io.PrintStream;
import java.lang.reflect.Method;
import java.lang.reflect.Modifier;
import java.nio.charset.StandardCharsets;
import java.nio.file.FileSystems;
import java.nio.file.Files;
import java.nio.file.Path;
import java.nio.file.StandardCopyOption;
import java.nio.file.attribute.PosixFilePermission;
import java.nio.file.attribute.PosixFilePermissions;
import java.sql.Connection;
import java.sql.DriverManager;
import java.sql.PreparedStatement;
import java.sql.SQLException;
import java.util.ArrayDeque;
import java.util.ArrayList;
import java.util.Arrays;
import java.util.Collection;
import java.util.Collections;
import java.util.Deque;
import java.util.EnumMap;
import java.util.EnumSet;
import java.util.HashSet;
import java.util.Iterator;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;
import java.util.Objects;
import java.util.Set;
import java.util.TreeMap;
import java.util.concurrent.CopyOnWriteArrayList;
import java.util.concurrent.atomic.AtomicLong;
import java.util.function.BiFunction;
import java.util.function.Supplier;
import java.util.function.ToLongFunction;
import java.util.function.UnaryOperator;
import java.util.regex.Matcher;
import java.util.regex.Pattern;
import java.util.stream.IntStream;

public final class 판정보안 {
    private 판정보안() {}

    // ═══════════════════════════════ 상한 (R7) ═══════════════════════════════
    static final class 상한 {
        static final int 최대횟수 = 100_000, 최대이질횟수 = 5_000, 최대기준 = 1_000_000, 최대차수 = 8;
        static final int 최대연산자수 = 4_096, 최대합성깊이 = 32, 최대식깊이 = 64, 최대완화한도 = 16;
        static final int 녹화 = 1_024, 우편함 = 1_024, 구독자 = 64, 이력 = 1_024, 사건 = 100_000, 작업 = 1_024;
        static final long 최대단계 = 1_000_000, 캐시바이트 = 32L << 20;
        static final int 캐시분포최대횟수 = 20_000;
    }

    // ═══════════════════════════════ 정적 층: 예외 타입 상속 (R1·R2·R6) ═══════════════════════════════
    /** 모든 예외의 뿌리. 메시지·원인·스택을 만들지 않는다. 처리기 `처리`는 하위 범주가 구현하고 구체 타입이 상속한다. */
    static sealed abstract class 판정예외 extends RuntimeException {
        판정예외() { super(null, null, false, false); }

        /** except 칸의 처리기. */
        abstract 결과 처리(판정틀 d, 문맥 c);

        boolean 재개() { return false; }

        final String 경로() { return 경로(getClass()); }

        static String 경로(Class<?> t) {
            Deque<String> 이름 = new ArrayDeque<>();
            for (Class<?> k = t; k != null && 판정예외.class.isAssignableFrom(k); k = k.getSuperclass()) 이름.push(k.getSimpleName());
            return String.join(".", 이름);
        }

        /** 처리기 이름과 선언 위치(상속 출처). 메서드 목록만 읽고 호출하지 않는다. */
        static final ClassValue<String> 처리기 = new ClassValue<>() {
            @Override protected String computeValue(Class<?> t) {
                for (Class<?> k = t; k != null; k = k.getSuperclass())
                    if (처리선언(k)) return k.getSimpleName() + ".처리";
                return "없음";
            }
        };

        static boolean 처리선언(Class<?> k) {
            for (Method m : k.getDeclaredMethods())
                if (m.getName().equals("처리") && !Modifier.isAbstract(m.getModifiers())) return true;
            return false;
        }
    }

    // ── 효과: 던지지 않는 타입. 인스턴스는 타입마다 하나(플라이웨이트). ──
    static sealed abstract class 효과 extends 판정예외 {
        static final AtomicLong 생성수 = new AtomicLong();

        효과() { 생성수.incrementAndGet(); }

        @Override boolean 재개() { return true; }

        @Override 결과 처리(판정틀 d, 문맥 c) { return new 거부("내부"); }

        /** 녹화된 (효과, 값) 재생. 값의 타입을 확인한 뒤에만 처리한다. */
        abstract Object 재처리(판정틀 d, List<Object> 값);
    }

    static sealed abstract class 생성효과 extends 효과 {}

    /** (가중치, 극점) → (가중치, |z|, arg z) */
    static sealed class 점화식요청 extends 생성효과 {
        static final 점화식요청 유일 = new 점화식요청();

        점화식요청() {}

        점화 처리(판정틀 d, 쌍 p) {
            극형식 f = 수치.파데(p.z().배(d.h()), d.차수());
            return new 점화(p.w(), f.r(), f.φ());
        }

        @Override Object 재처리(판정틀 d, List<Object> 값) {
            if (값.size() == 1 && 값.get(0) instanceof 쌍 p && p.유한()) return 처리(d, p);
            throw new 연산자위험();
        }
    }

    static sealed abstract class 행동효과 extends 효과 {}

    /** 독립시행 → 적분구간 길이의 분포 */
    static final class 시행 extends 행동효과 {
        static final 시행 유일 = new 시행();

        private 시행() {}

        분포 처리(판정틀 d, int n, 확률 q) {
            분포 r = d.전략().만들기(n, q);
            return r != null ? r : 분포.실패(new 훅위험());
        }

        @Override Object 재처리(판정틀 d, List<Object> 값) {
            if (값.size() == 2 && 값.get(0) instanceof Integer n && 값.get(1) instanceof 확률 q) {
                문맥 c = new 문맥();
                c.입구(n, q, 1);
                if (c.보류 == null) return 처리(d, n, q);
            }
            throw new 확률위험();
        }
    }

    /** 허용된 값 → 구독자. 구독자 예외는 격리한다 (R11). */
    static final class 통지 extends 행동효과 {
        static final 통지 유일 = new 통지();

        private 통지() {}

        void 처리(판정틀 d, double 값) {
            for (구독자 g : d.구독자들) {
                try {
                    g.받기(값);
                } catch (RuntimeException 구독자오류) {
                    d.기록.대기(new 구독자위험());
                }
            }
        }

        @Override Object 재처리(판정틀 d, List<Object> 값) {
            if (값.size() == 1 && 값.get(0) instanceof Double v && Double.isFinite(v)) {
                처리(d, v);
                return v;
            }
            throw new 훅위험();
        }
    }

    // ── 기각: 판정 결과(값). 기각될 때만 인스턴스를 만든다. ──
    static sealed class 기각 extends 판정예외 {
        final int 기준, 길이;

        기각(int 기준, int 길이) {
            this.기준 = 기준;
            this.길이 = 길이;
        }

        @Override 결과 처리(판정틀 d, 문맥 c) { return new 기각됨(경로(), 기준, 길이); }

        @Override public boolean equals(Object o) {
            return o != null && o.getClass() == getClass() && ((기각) o).기준 == 기준 && ((기각) o).길이 == 길이;
        }

        @Override public int hashCode() { return Objects.hash(getClass().getName(), 기준, 길이); }

        @Override public String toString() { return getClass().getSimpleName() + "(기준=" + 기준 + ", 길이=" + 길이 + ")"; }
    }

    static sealed class 서로소아님 extends 기각 {
        서로소아님(int 기준, int 길이) { super(기준, 길이); }
    }

    /** 책임 연쇄: 완화기각 → (못 하면 super) → 서로소아님 → 기각. 횟수는 호출 문맥에 (R8). */
    static final class 완화기각 extends 서로소아님 {
        완화기각(int 기준, int 길이) { super(기준, 길이); }

        @Override 결과 처리(판정틀 d, 문맥 c) {
            if (기준 > 1 && c.완화횟수 < d.완화한도()) {
                c.완화횟수++;
                c.경로기록.add(기준 + "→" + 기준 / 2);
                if (d instanceof 완화판정기 w) w.마지막경로 = List.copyOf(c.경로기록);
                return d.종속변수(c, 기준 / 2);
            }
            return super.처리(d, c);
        }
    }

    // ── 위험: 밖으로는 구역 이름만 나간다 (R6). ──
    static sealed abstract class 위험 extends 판정예외 {
        abstract String 구역();

        @Override 결과 처리(판정틀 d, 문맥 c) { return new 거부(구역()); }
    }

    static sealed abstract class 입력위험 extends 위험 { @Override String 구역() { return "입력"; } }
    static final class 연산자위험 extends 입력위험 {}
    static final class 횟수위험 extends 입력위험 {}
    static final class 확률위험 extends 입력위험 {}
    static final class 기준위험 extends 입력위험 {}

    static sealed abstract class 필드위험 extends 위험 { @Override String 구역() { return "필드"; } }
    static final class 설정위험 extends 필드위험 {}
    static final class 훅위험 extends 필드위험 {}
    static final class 구독자위험 extends 필드위험 {}

    static sealed abstract class 자원위험 extends 위험 { @Override String 구역() { return "자원"; } }
    static final class 상한초과 extends 자원위험 {}

    static sealed abstract class 수치위험 extends 위험 { @Override String 구역() { return "수치"; } }
    static final class 비유한값 extends 수치위험 {}

    static sealed abstract class 스케줄위험 extends 위험 { @Override String 구역() { return "스케줄"; } }
    static final class 최대단계도달 extends 스케줄위험 {}
    static final class 우편함초과 extends 스케줄위험 {}
    static final class 사건순서위험 extends 스케줄위험 {}

    static sealed abstract class 조합위험 extends 위험 { @Override String 구역() { return "조합"; } }
    static final class 칸충돌 extends 조합위험 {}

    // ═══════════════════════════════ 값 (불변) ═══════════════════════════════
    sealed interface 결과 {}
    record 통과(double 값) implements 결과 {}
    record 기각됨(String 경로, int 기준, int 길이) implements 결과 {}
    record 거부(String 구역) implements 결과 {}

    record 복소(double re, double im) {
        복소 더(복소 b) { return new 복소(re + b.re, im + b.im); }
        복소 곱(복소 b) { return new 복소(re * b.re - im * b.im, re * b.im + im * b.re); }
        복소 배(double s) { return new 복소(re * s, im * s); }
        복소 반대() { return new 복소(-re, -im); }
        복소 켤레() { return new 복소(re, -im); }
        복소 나눔(복소 b) {
            double d = b.re * b.re + b.im * b.im;
            return new 복소((re * b.re + im * b.im) / d, (im * b.re - re * b.im) / d);
        }
        double 크기() { return Math.hypot(re, im); }
        double 각() { return Math.atan2(im, re); }
        boolean 유한() { return Double.isFinite(re) && Double.isFinite(im); }
    }

    /** 판정 입력 형식. 이 셋 외의 형식은 없다 (R4). 기본 판정틀은 합성을 모른다 → 거부. */
    sealed interface 연산자식 {}
    record 극점(복소 z) implements 연산자식 {
        static 극점 of(double re, double im) { return new 극점(new 복소(re, im)); }
    }
    record 극점목록(List<복소> zs) implements 연산자식 {
        극점목록 { zs = List.copyOf(zs); }
    }
    record 합성(List<가지> 자식) implements 연산자식 {
        합성 { 자식 = List.copyOf(자식); }
        static 합성 of(가지... g) { return new 합성(List.of(g)); }
    }
    record 가지(double 가중, 연산자식 노드) {}

    record 쌍(double w, 복소 z) {
        boolean 유한() { return Double.isFinite(w) && z != null && z.유한(); }
    }
    record 점화(double w, double r, double φ) {}
    record 극형식(double r, double φ) {}

    sealed interface 확률 {}
    record 동일(double p) implements 확률 {}
    /** v3 의 None / 1.0 (독립시행 아님) */
    record 확정() implements 확률 {}
    /** 시행마다 다른 확률. 배열은 복사해 보관한다. */
    static final class 이질 implements 확률 {
        private final double[] ps;

        이질(double... ps) { this.ps = ps.clone(); }

        int 길이() { return ps.length; }
        double 값(int i) { return ps[i]; }

        static 이질 반복(double p, int n) {
            double[] a = new double[n];
            Arrays.fill(a, p);
            return new 이질(a);
        }

        /** numpy.linspace 와 같은 방식 */
        static 이질 등간격(double a, double b, int n) {
            double[] y = new double[n];
            double step = n > 1 ? (b - a) / (n - 1) : 0;
            for (int i = 0; i < n; i++) y[i] = i * step + a;
            if (n > 1) y[n - 1] = b;
            return new 이질(y);
        }

        @Override public boolean equals(Object o) { return o instanceof 이질 h && Arrays.equals(ps, h.ps); }
        @Override public int hashCode() { return Arrays.hashCode(ps); }
        @Override public String toString() { return "이질[" + ps.length + "]"; }
    }

    static 연산자식 z(double re, double im) { return 극점.of(re, im); }
    static 확률 p(double v) { return new 동일(v); }

    static boolean 유효확률(확률 q, int n) {
        return switch (q) {
            case null -> false;
            case 동일 d -> Double.isFinite(d.p()) && d.p() >= 0 && d.p() <= 1;
            case 확정 x -> true;
            case 이질 h -> h.길이() == n && n <= 상한.최대이질횟수
                    && IntStream.range(0, n).allMatch(i -> Double.isFinite(h.값(i)) && h.값(i) >= 0 && h.값(i) <= 1);
        };
    }

    // ═══════════════════════════════ 호출 문맥 (R3·R8) ═══════════════════════════════
    /** 판정 한 번의 상태. 판정틀 필드에 두지 않으므로 재사용·병렬에서 섞이지 않는다. */
    static final class 문맥 {
        final List<점화> 점화식 = new ArrayList<>();
        분포 구간;
        판정예외 보류;
        int 완화횟수;
        final List<String> 경로기록 = new ArrayList<>();

        void 낳기(판정예외 e) { if (보류 == null) 보류 = e; }

        void 입구(int 횟수, 확률 q, int 기준) {
            if (횟수 < 0 || 횟수 > 상한.최대횟수) 낳기(new 횟수위험());
            else if (!유효확률(q, 횟수)) 낳기(new 확률위험());
            else if (기준 < 0 || 기준 > 상한.최대기준) 낳기(new 기준위험());
        }
    }

    // ═══════════════════════════════ 분포 (읽기 전용 공유, R8) ═══════════════════════════════
    static final class 분포 {
        private final double[] p;
        final 판정예외 실패;

        private 분포(double[] p, 판정예외 실패) {
            this.p = p;
            this.실패 = 실패;
        }

        /** 배열 소유권을 넘겨받는다. 이후 누구도 이 배열을 고칠 수 없다. */
        static 분포 소유(double[] p) { return new 분포(p, null); }

        static 분포 실패(판정예외 e) { return new 분포(new double[1], e); }

        static final 분포 빈것 = new 분포(new double[1], null);

        int 길이() { return p.length; }
        double 값(int i) { return p[i]; }
        long 바이트() { return 8L * p.length + 64; }
        boolean 같은값(분포 o) { return Arrays.equals(p, o.p); }

        boolean 건전() {
            for (double v : p) if (!Double.isFinite(v) || v < 0) return false;
            return true;
        }

        /** 길이 하나로 정해진 분포 (v3 고정구간). */
        static 분포 고정(int 길이, int n) {
            return 캐시.분포들.얻기(new 분포키("고정", n, 길이), () -> {
                double[] d = new double[n + 1];
                d[길이] = 1.0;
                return 소유(d);
            });
        }
    }

    interface 분포전략 {
        String 이름();
        분포 만들기(int n, 확률 q);
    }

    /** 브리지: 시행 타입은 그대로, 구현만 갈아 끼운다. 형식이 안 맞으면 실패를 낳는다 (R3). */
    enum 기본분포 implements 분포전략 {
        점화식 {
            @Override public 분포 만들기(int n, 확률 q) {
                if (!(q instanceof 동일 d)) return 분포.실패(new 확률위험());
                return 캐시.분포(name(), n, d, () -> 수치.로그누적(n, d.p()));
            }
        },
        순수 {
            @Override public 분포 만들기(int n, 확률 q) {
                if (!(q instanceof 동일 d)) return 분포.실패(new 확률위험());
                return 캐시.분포(name(), n, d, () -> 수치.순수누적(n, d.p()));
            }
        },
        이질분포 {
            @Override public 분포 만들기(int n, 확률 q) {
                if (!(q instanceof 이질 h) || h.길이() != n) return 분포.실패(new 확률위험());
                return 캐시.분포(name(), n, h, () -> 수치.이질분포(h));
            }
        };

        @Override public String 이름() { return name(); }
    }

    // ═══════════════════════════════ 캐시 (항목 + 바이트 상한, R7) ═══════════════════════════════
    static final class 상한캐시<K, V> {
        private final LinkedHashMap<K, V> 표 = new LinkedHashMap<>(16, 0.75f, true);
        private final int 최대항목;
        private final long 최대무게;
        private final ToLongFunction<V> 무게;
        private long 총무게;

        상한캐시(int 최대항목, long 최대무게, ToLongFunction<V> 무게) {
            this.최대항목 = 최대항목;
            this.최대무게 = 최대무게;
            this.무게 = 무게;
        }

        synchronized V 얻기(K k, Supplier<V> 만들기) {
            V v = 표.get(k);
            if (v != null) return v;
            v = 만들기.get();
            long w = 무게.applyAsLong(v);
            if (w > 최대무게) return v;                         // 너무 크면 캐시하지 않는다
            V 이전 = 표.put(k, v);
            if (이전 != null) 총무게 -= 무게.applyAsLong(이전);
            총무게 += w;
            Iterator<Map.Entry<K, V>> it = 표.entrySet().iterator();
            while ((표.size() > 최대항목 || 총무게 > 최대무게) && it.hasNext()) {
                총무게 -= 무게.applyAsLong(it.next().getValue());
                it.remove();
            }
            return v;
        }

        synchronized int 크기() { return 표.size(); }
        synchronized long 총무게() { return 총무게; }
        synchronized void 비우기() { 표.clear(); 총무게 = 0; }
    }

    record 파데키(double re, double im, int m) {}
    record 분포키(String 전략, int n, Object q) {}
    record 마스크키(int n, int k) {}

    static final class 캐시 {
        static final 상한캐시<파데키, 극형식> 파데 = new 상한캐시<>(4_096, Long.MAX_VALUE, v -> 0);
        static final 상한캐시<분포키, 분포> 분포들 = new 상한캐시<>(256, 상한.캐시바이트, 분포::바이트);
        static final 상한캐시<마스크키, boolean[]> 마스크 = new 상한캐시<>(256, 16L << 20, m -> m.length + 16L);

        static 분포 분포(String 전략, int n, Object q, Supplier<분포> f) {
            if (n > 상한.캐시분포최대횟수) return f.get();          // 큰 분포는 캐시를 우회
            return 분포들.얻기(new 분포키(전략, n, q), f);
        }

        static void 비우기() {
            파데.비우기();
            분포들.비우기();
            마스크.비우기();
        }
    }

    // ═══════════════════════════════ 계산 ═══════════════════════════════
    static final class 수치 {
        private 수치() {}

        /** exp(x)의 (m,m) 파데 = 연분수 수렴자. 극형식 (|z|, arg z). */
        static 극형식 파데(복소 x, int m) { return 캐시.파데.얻기(new 파데키(x.re(), x.im(), m), () -> 파데계산(x, m)); }

        static 극형식 파데계산(복소 x, int m) {
            복소 분자 = new 복소(0, 0), 분모 = new 복소(0, 0), xj = new 복소(1, 0), mxj = new 복소(1, 0), mx = x.반대();
            for (int j = 0; j <= m; j++) {
                double c = 이항(m, j);
                for (int i = 0; i < j; i++) c /= (2 * m - i);
                분자 = 분자.더(xj.배(c));
                분모 = 분모.더(mxj.배(c));
                xj = xj.곱(x);
                mxj = mxj.곱(mx);
            }
            복소 z = 분자.나눔(분모);
            return new 극형식(z.크기(), z.각());
        }

        static double 이항(int n, int k) {
            double v = 1;
            for (int i = 0; i < k; i++) v = v * (n - i) / (i + 1);
            return v;
        }

        /** 같은 확률 n회: 이항 점화식을 로그 누적합으로 닫는다. */
        static 분포 로그누적(int n, double p) {
            if (p <= 0.0) return 분포.고정(0, n);
            double 시작 = n * Math.log1p(-p), lr = Math.log(p / (1 - p)), 누적 = 0;
            double[] d = new double[n + 1];
            d[0] = Math.exp(시작);
            for (int k = 0; k < n; k++) {
                누적 += Math.log(n - k) - Math.log(k + 1) + lr;
                d[k + 1] = Math.exp(시작 + 누적);
            }
            return 분포.소유(d);
        }

        /** 같은 점화식, 다른 구현 (v3 순수파이썬_분포). */
        static 분포 순수누적(int n, double p) {
            if (p <= 0.0) return 분포.고정(0, n);
            double 로그 = n * Math.log1p(-p);
            double[] d = new double[n + 1];
            d[0] = Math.exp(로그);
            for (int k = 0; k < n; k++) {
                로그 += Math.log(n - k) - Math.log(k + 1) + Math.log(p / (1 - p));
                d[k + 1] = Math.exp(로그);
            }
            return 분포.소유(d);
        }

        /** 시행마다 확률이 다름: 포아송-이항 분포를 점화식으로 정확히 계산 (v3 의 FFT 대신). */
        static 분포 이질분포(이질 h) {
            int n = h.길이();
            double[] d = new double[n + 1];
            d[0] = 1.0;
            for (int i = 0; i < n; i++) {
                double q = h.값(i);
                for (int k = i + 1; k >= 1; k--) d[k] = d[k] * (1 - q) + d[k - 1] * q;
                d[0] *= 1 - q;
            }
            return 분포.소유(d);
        }

        static boolean[] 서로소마스크(int n, int k) {
            return 캐시.마스크.얻기(new 마스크키(n, k), () -> {
                boolean[] m = new boolean[n + 1];
                for (int N = 0; N <= n; N++) m[N] = gcd(N, k) == 1;
                return m;
            });
        }

        static boolean[] 소수체(int n) {
            boolean[] s = new boolean[n + 1];
            Arrays.fill(s, true);
            for (int i = 0; i < Math.min(2, n + 1); i++) s[i] = false;
            for (int k = 2; k <= (int) Math.sqrt(n + 1); k++)
                if (s[k]) for (int j = k * k; j <= n; j += k) s[j] = false;
            return s;
        }

        static int gcd(int a, int b) {
            a = Math.abs(a);
            b = Math.abs(b);
            while (b != 0) {
                int t = a % b;
                a = b;
                b = t;
            }
            return a;
        }

        static double 합(double[] a) {
            double s = 0;
            for (double v : a) s += v;
            return s;
        }

        static double 내적(double[] a, double[] b) {
            double s = 0;
            for (int i = 0; i < a.length; i++) s += a[i] * b[i];
            return s;
        }

        static int 최대위치(double[] a) {
            int best = 0;
            for (int i = 1; i < a.length; i++) if (a[i] > a[best]) best = i;
            return best;
        }
    }

    // ═══════════════════════════════ 요청 통로 (데코레이터·커맨드·비지터가 감싸는 곳) ═══════════════════════════════
    @FunctionalInterface interface 구독자 { void 받기(double 값); }

    interface 요청통로 { <R> R 요청(효과 t, List<Object> 값, Supplier<R> 처리); }

    static final 요청통로 기본통로 = new 요청통로() {
        @Override public <R> R 요청(효과 t, List<Object> 값, Supplier<R> f) { return f.get(); }
    };

    record 녹화항목(효과 t, List<Object> 값) {
        녹화항목 { 값 = List.copyOf(값); }
    }

    static final class 기록통로 implements 요청통로 {
        private final 요청통로 안;
        private final int 최대;
        private final ArrayDeque<String> 기록 = new ArrayDeque<>();

        기록통로(요청통로 안, int 최대) {
            if (안 == null || 최대 < 1 || 최대 > 상한.녹화) throw new 설정위험();
            this.안 = 안;
            this.최대 = 최대;
        }

        @Override public <R> R 요청(효과 t, List<Object> 값, Supplier<R> f) {
            synchronized (기록) {
                if (기록.size() == 최대) 기록.pollFirst();
                기록.addLast(t.경로());
            }
            return 안.요청(t, 값, f);
        }

        List<String> 기록() { synchronized (기록) { return List.copyOf(기록); } }
    }

    static final class 시간통로 implements 요청통로 {
        private final 요청통로 안;
        private final Map<String, Long> 소요 = new TreeMap<>();

        시간통로(요청통로 안) {
            if (안 == null) throw new 설정위험();
            this.안 = 안;
        }

        @Override public <R> R 요청(효과 t, List<Object> 값, Supplier<R> f) {
            long 시작 = System.nanoTime();
            R r = 안.요청(t, 값, f);
            synchronized (소요) { 소요.merge(t.getClass().getSimpleName(), System.nanoTime() - 시작, Long::sum); }
            return r;
        }

        Map<String, Long> 소요() { synchronized (소요) { return Map.copyOf(소요); } }
    }

    static final class 녹화통로 implements 요청통로 {
        private final 요청통로 안;
        private final int 최대;
        private final ArrayDeque<녹화항목> 녹화 = new ArrayDeque<>();

        녹화통로(요청통로 안, int 최대) {
            if (안 == null || 최대 < 1 || 최대 > 상한.녹화) throw new 설정위험();
            this.안 = 안;
            this.최대 = 최대;
        }

        @Override public <R> R 요청(효과 t, List<Object> 값, Supplier<R> f) {
            synchronized (녹화) {
                if (녹화.size() == 최대) 녹화.pollFirst();
                녹화.addLast(new 녹화항목(t, 값));
            }
            return 안.요청(t, 값, f);
        }

        List<녹화항목> 녹화() { synchronized (녹화) { return List.copyOf(녹화); } }
    }

    /** 녹화를 다른 판정틀에서 재생. 위조된 녹화는 재처리가 타입을 확인해 위험으로 막는다. */
    static List<Object> 재생(Collection<녹화항목> 녹화, 판정틀 d) {
        List<Object> out = new ArrayList<>();
        for (녹화항목 r : 녹화) out.add(r.t().재처리(d, r.값()));
        return out;
    }

    // ═══════════════════════════════ 동적 층: 판정틀 (4단 형식) ═══════════════════════════════
    static class 판정틀 {
        private double h = 1e-3;
        private int 차수 = 2;
        private 분포전략 전략 = 기본분포.점화식;
        private final List<구독자> 구독자들 = new CopyOnWriteArrayList<>();
        private 요청통로 통로 = 기본통로;
        final 기록소 기록;

        판정틀() { this(new 기록소()); }

        판정틀(기록소 기록) {
            if (기록 == null) throw new 설정위험();
            this.기록 = 기록;
        }

        // ── 설정: 틀리면 그 자리에서 거부 (R5) ──
        public 판정틀 h(double v) {
            if (!(Double.isFinite(v) && v > 0 && v <= 1)) throw new 설정위험();
            h = v;
            return this;
        }

        public double h() { return h; }

        public 판정틀 차수(int m) {
            if (m < 1 || m > 상한.최대차수) throw new 설정위험();
            차수 = m;
            return this;
        }

        public int 차수() { return 차수; }

        public 판정틀 전략(분포전략 s) {
            if (s == null) throw new 설정위험();
            전략 = s;
            return this;
        }

        public 분포전략 전략() { return 전략; }

        public 판정틀 구독(구독자 g) {
            if (g == null || 구독자들.size() >= 상한.구독자) throw new 설정위험();
            구독자들.add(g);
            return this;
        }

        public boolean 해지(구독자 g) { return 구독자들.remove(g); }

        public int 구독자수() { return 구독자들.size(); }

        void 구독자유지(int 개수) { while (구독자들.size() > 개수) 구독자들.remove(구독자들.size() - 1); }

        public 판정틀 씌우기(UnaryOperator<요청통로> 감싸기) {
            요청통로 새것 = 감싸기.apply(통로);
            if (새것 == null) throw new 설정위험();
            통로 = 새것;
            return this;
        }

        /** 프로토타입. 기본 판정틀만 복제하고, 통로(데코레이터)는 복사하지 않는다 (R8). */
        public 판정틀 복제() {
            if (getClass() != 판정틀.class) throw new 설정위험();
            판정틀 사본 = new 판정틀(기록);
            사본.h = h;
            사본.차수 = 차수;
            사본.전략 = 전략;
            사본.구독자들.addAll(구독자들);
            return 사본;
        }

        protected int 완화한도() { return 0; }

        protected 점화식요청 점화식효과() { return 점화식요청.유일; }

        protected 기각 기각만들기(int 기준, int 길이) { return new 서로소아님(기준, 길이); }

        final <R> R 요청(효과 t, List<Object> 값, Supplier<R> f) { return 통로.요청(t, 값, f); }

        // ── 4단 골격 (final: 재정의 금지) ──
        public final 결과 판정(연산자식 연산자들, int 횟수, 확률 q, int 기준) {
            문맥 c = new 문맥();
            c.입구(횟수, q, 기준);                                              // 위험은 던지지 않고 낳는다
            // for 미분연산자: 점화식을 넣는다
            for (쌍 미분연산자 : c.보류 == null ? 연산자열(연산자들, c) : List.<쌍>of()) {
                점화식요청 t = 점화식효과();
                c.점화식.add(요청(t, List.<Object>of(미분연산자), () -> t.처리(this, 미분연산자)));
            }
            // if 독립시행: 매개변수(적분구간)를 낳는다
            if (c.보류 == null && 독립시행(q)) {
                시행 t = 시행.유일;
                c.구간 = 요청(t, List.<Object>of(횟수, q), () -> t.처리(this, 횟수, q));
            } else {
                c.구간 = c.보류 == null ? 분포.고정(횟수, 횟수) : 분포.빈것;
            }
            try {
                if (c.보류 != null) throw c.보류;
                return 종속변수(c, 기준);                                       // 두 값이 서로소일 때만 허용
            } catch (판정예외 e) {
                기록.대기(e);
                return e.처리(this, c);                                         // 나머지는 예외 처리 (처리기는 타입이 상속)
            }
        }

        // ── 칸 1: for 미분연산자 (try 밖: 던지지 않고 낳는다) ──
        protected List<쌍> 연산자열(연산자식 e, 문맥 c) {
            return switch (e) {
                case 극점 p -> 극점검사(List.of(new 쌍(1.0, p.z())), c);
                case 극점목록 l -> 극점검사(l.zs().stream().map(zz -> new 쌍(1.0, zz)).toList(), c);
                case null, default -> {
                    c.낳기(new 연산자위험());
                    yield List.of();
                }
            };
        }

        protected final List<쌍> 극점검사(List<쌍> 쌍들, 문맥 c) {
            if (쌍들.isEmpty()) {
                c.낳기(new 연산자위험());
                return List.of();
            }
            if (쌍들.size() > 상한.최대연산자수) {
                c.낳기(new 상한초과());
                return List.of();
            }
            for (쌍 s : 쌍들)
                if (!s.유한()) {
                    c.낳기(new 연산자위험());
                    return List.of();
                }
            return 쌍들;
        }

        // ── 칸 2: if 독립시행 ──
        protected boolean 독립시행(확률 q) { return q instanceof 이질 || (q instanceof 동일 d && d.p() != 1.0); }

        // ── 칸 3: try: return 종속변수 (try 안: 던져도 된다) ──
        protected 결과 종속변수(문맥 c, int 기준) {
            분포 구간 = c.구간;
            if (구간.실패 != null) throw 구간.실패;
            if (!구간.건전()) throw new 비유한값();
            int n = 구간.길이() - 1;
            boolean[] 마스크 = 허용(n, 기준);
            if (마스크 == null || 마스크.length != n + 1) throw new 훅위험();
            double[] 가중 = new double[n + 1];
            for (int i = 0; i <= n; i++) 가중[i] = 마스크[i] ? 구간.값(i) : 0.0;
            double 합 = 수치.합(가중);
            if (Double.isNaN(합)) throw new 비유한값();
            if (합 < 1e-12) return 기각만들기(기준, n).처리(this, c);
            double[] 해 = 해(c.점화식, n);
            if (해 == null || 해.length != n + 1) throw new 훅위험();
            for (double v : 해) if (!Double.isFinite(v)) throw new 비유한값();
            double 값 = 집계(가중, 합, 해);
            if (!Double.isFinite(값)) throw new 비유한값();
            통지 t = 통지.유일;
            요청(t, List.<Object>of(값), () -> {
                t.처리(this, 값);
                return null;
            });
            return new 통과(값);
        }

        /** 공유 마스크는 복사본을 건넨다: 훅이 고쳐도 캐시는 안전 (R8). */
        protected boolean[] 허용(int n, int 기준) {
            if (기준 < 1) throw new 기준위험();
            return 수치.서로소마스크(n, 기준).clone();
        }

        /** 선형 중첩: Σ w·|z|ᴺ·cos(N·arg z) */
        protected double[] 해(List<점화> 점화식, int n) {
            double[] 합 = new double[n + 1];
            boolean 처음 = true;
            for (점화 f : 점화식) {
                for (int N = 0; N <= n; N++) {
                    double 항 = Math.cos(N * f.φ());
                    if (f.r() != 1.0) 항 *= Math.pow(f.r(), N);
                    if (f.w() != 1.0) 항 *= f.w();
                    합[N] = 처음 ? 항 : 합[N] + 항;
                }
                처음 = false;
            }
            return 합;
        }

        protected double 집계(double[] 가중, double 합, double[] 해) { return 수치.내적(가중, 해) / 합; }
        // ── 칸 4: except 는 바꾸지 않는다. 바꾸려면 예외 타입을 상속한다 (R2). ──
    }

    // ═══════════════════════════════ 기록 (출력 전용, R10) ═══════════════════════════════
    enum 표 { 예외목록, 패턴검증, 위험대응, 보안검증, 판정기록 }

    interface 저장소 { void 쓰기(표 t, Map<String, String> 행) throws IOException; }

    /** 집계 key 는 (예외 경로)라서 메모리는 예외 타입 수만큼만 커진다. 입력값·메시지는 받지 않는다. */
    static final class 기록소 {
        private final Map<String, Long> 집계 = new TreeMap<>();

        synchronized void 대기(판정예외 e) { 집계.merge(e.경로(), 1L, Long::sum); }

        synchronized Map<String, Long> 스냅샷() { return new TreeMap<>(집계); }

        /** 누적 집계를 쓴다. 실패해도 판정예외로 바꾸지 않고 집계를 보존한다 (재귀 없음). */
        int 비우기(저장소 s) {
            Map<String, String> 행 = new TreeMap<>();
            스냅샷().forEach((k, v) -> 행.put(k, "{\"처리기\": \"" + 판정예외.처리기.get(클래스(k)) + "\", \"횟수\": " + v + "}"));
            if (행.isEmpty() || s == null) return 0;
            try {
                s.쓰기(표.판정기록, 행);
                return 행.size();
            } catch (IOException 쓰기오류) {
                System.err.println("[기록 실패] " + 쓰기오류.getClass().getSimpleName());
                return 0;
            }
        }

        private static Class<?> 클래스(String 경로) {
            for (Class<?> c : 모든예외()) if (판정예외.경로(c).equals(경로)) return c;
            return 판정예외.class;
        }
    }

    static List<Class<?>> 모든예외() {
        List<Class<?>> out = new ArrayList<>();
        모으기(판정예외.class, out);
        return out;
    }

    private static void 모으기(Class<?> c, List<Class<?>> out) {
        out.add(c);
        if (c.isSealed()) for (Class<?> s : c.getPermittedSubclasses()) 모으기(s, out);
    }

    static void 권한600(Path p) throws IOException {
        if (FileSystems.getDefault().supportedFileAttributeViews().contains("posix"))
            Files.setPosixFilePermissions(p, EnumSet.of(PosixFilePermission.OWNER_READ, PosixFilePermission.OWNER_WRITE));
    }

    /** 기본 저장소: 표마다 TSV 한 파일. 임시 파일(0600)에 쓰고 원자적으로 교체한다. */
    static final class 파일저장소 implements 저장소 {
        private final Path 폴더;

        파일저장소(Path 폴더) { this.폴더 = 폴더; }

        @Override public void 쓰기(표 t, Map<String, String> 행) throws IOException {
            Path 대상 = 폴더.resolve("판정보안." + t.name() + ".tsv");
            Path 임시 = FileSystems.getDefault().supportedFileAttributeViews().contains("posix")
                    ? Files.createTempFile(폴더, ".판정보안", ".tmp", PosixFilePermissions.asFileAttribute(PosixFilePermissions.fromString("rw-------")))
                    : Files.createTempFile(폴더, ".판정보안", ".tmp");
            StringBuilder sb = new StringBuilder("key\tvalue\n");
            행.forEach((k, v) -> sb.append(이스케이프(k)).append('\t').append(이스케이프(v)).append('\n'));
            Files.writeString(임시, sb, StandardCharsets.UTF_8);
            Files.move(임시, 대상, StandardCopyOption.REPLACE_EXISTING, StandardCopyOption.ATOMIC_MOVE);
            권한600(대상);
        }

        private static String 이스케이프(String s) { return s.replace("\\", "\\\\").replace("\t", "\\t").replace("\n", "\\n").replace("\r", "\\r"); }
    }

    /** sqlite-jdbc 가 있을 때만 쓰는 저장소. 표 이름은 enum, 값은 바인딩. 조회 SQL 은 없다 (R10). */
    static final class Sqlite저장소 implements 저장소 {
        private final Path 경로;

        Sqlite저장소(Path 경로) { this.경로 = 경로; }

        static boolean 가능() {
            try {
                Class.forName("org.sqlite.JDBC");
                return true;
            } catch (ClassNotFoundException 없음) {
                return false;
            }
        }

        @Override public void 쓰기(표 t, Map<String, String> 행) throws IOException {
            if (!Files.exists(경로)) Files.createFile(경로);
            권한600(경로);
            try (Connection con = DriverManager.getConnection("jdbc:sqlite:" + 경로.toAbsolutePath())) {
                con.setAutoCommit(false);
                try (PreparedStatement 생성 = con.prepareStatement("CREATE TABLE IF NOT EXISTS " + t.name() + " (key TEXT PRIMARY KEY, value TEXT NOT NULL)");
                     PreparedStatement 넣기 = con.prepareStatement("INSERT OR REPLACE INTO " + t.name() + " VALUES (?, ?)")) {
                    생성.executeUpdate();
                    for (var e : 행.entrySet()) {
                        넣기.setString(1, e.getKey());
                        넣기.setString(2, e.getValue());
                        넣기.addBatch();
                    }
                    넣기.executeBatch();
                    con.commit();
                } catch (SQLException 쓰기오류) {
                    con.rollback();
                    throw 쓰기오류;
                }
            } catch (SQLException 오류) {
                throw new IOException(오류.getClass().getSimpleName());
            }
        }
    }

    // ═══════════════════════════════ 스케줄러 (동시성 패턴용) ═══════════════════════════════
    enum 단계 { 진행, 대기, 끝 }

    interface 작업<E> { 단계 한단계(E 환경); }

    record 차례(int 작업, int 간격) {}

    record 스케줄결과(long 단계수, long 대기수) {}

    /** 피보나치 mod 작업수 (피사노 주기 한 바퀴). 빠진 작업은 뒤에 붙인다. */
    static List<차례> 점화식차례(int 작업수, int 간격) {
        if (작업수 < 1 || 작업수 > 상한.작업 || 간격 < 1 || 간격 > 1_000) throw new 설정위험();
        int a = 0, b = 1 % 작업수;
        List<Integer> 순서 = new ArrayList<>();
        do {
            순서.add(b);
            int t = (a + b) % 작업수;
            a = b;
            b = t;
        } while (!(a == 0 && b == 1 % 작업수));
        for (int i = 0; i < 작업수; i++) if (!순서.contains(i)) 순서.add(i);
        return 순서.stream().map(i -> new 차례(i, 간격)).toList();
    }

    static List<차례> 점화식차례(int 작업수) { return 점화식차례(작업수, 8); }

    /** 간격 = 단계 수 → 결정적. 최대단계에 닿으면 조용히 끝내지 않고 위험을 던진다 (R7). */
    static <E> 스케줄결과 스케줄(List<? extends 작업<E>> 작업들, List<차례> 차례열, E 환경, long 최대단계) {
        if (작업들.isEmpty() || 차례열.isEmpty() || 최대단계 < 1 || 최대단계 > 상한.최대단계) throw new 설정위험();
        for (차례 r : 차례열) if (r.작업() < 0 || r.작업() >= 작업들.size()) throw new 설정위험();
        boolean[] 살아있음 = new boolean[작업들.size()];
        Arrays.fill(살아있음, true);
        int 남은수 = 작업들.size();
        long t = 0, 단계수 = 0, 대기수 = 0;
        while (남은수 > 0 && 단계수 < 최대단계) {
            차례 r = 차례열.get((int) (t++ % 차례열.size()));
            if (!살아있음[r.작업()]) continue;
            단계 결과값 = 단계.진행;
            for (int k = 0; k < r.간격() && 단계수 < 최대단계; k++) {
                단계수++;
                결과값 = 작업들.get(r.작업()).한단계(환경);
                if (결과값 == null) throw new 설정위험();
                if (결과값 != 단계.진행) break;
            }
            if (결과값 == 단계.끝) {
                살아있음[r.작업()] = false;
                남은수--;
            } else if (결과값 == 단계.대기) 대기수++;
        }
        if (남은수 > 0) throw new 최대단계도달();
        return new 스케줄결과(단계수, 대기수);
    }

    // ═══════════════════════════════════════════════════════════════════════════════════════
    //  디자인 패턴 27개 — 모두 판정틀의 4단 형식을 상속한다. 보안 코드는 한 줄도 없다.
    // ═══════════════════════════════════════════════════════════════════════════════════════

    // ── 생성01 팩토리 메서드 · for ← 여기: 하위 판정기가 연산자()로 무엇을 넣을지 만든다 ──
    static abstract class 연산자판정기 extends 판정틀 {
        abstract 연산자식 연산자();

        @Override protected List<쌍> 연산자열(연산자식 e, 문맥 c) { return super.연산자열(e == null ? 연산자() : e, c); }
    }

    static final class 진동판정기 extends 연산자판정기 {
        private final double ω = 2.0;

        @Override 연산자식 연산자() { return 극점.of(0, ω); }               // y'' = -ω²y
    }

    static final class 감쇠판정기 extends 연산자판정기 {
        private final double γ = 0.5;

        @Override 연산자식 연산자() { return 극점.of(-γ, 0); }              // y' = -γy
    }

    // ── 생성02 추상 팩토리 · for·if ← 여기: 군이 배율 차수와 분포 계산법·확률 형식을 짝 맞춘다 ──
    interface 스킴군 {
        int 차수();
        분포전략 전략();
        확률 확률(int n, double p);
        default 판정틀 판정기() { return new 판정틀().차수(차수()).전략(전략()); }
    }

    static final class 동일확률군 implements 스킴군 {
        public int 차수() { return 2; }
        public 분포전략 전략() { return 기본분포.점화식; }
        public 확률 확률(int n, double p) { return new 동일(p); }
    }

    static final class 이질확률군 implements 스킴군 {
        public int 차수() { return 3; }
        public 분포전략 전략() { return 기본분포.이질분포; }
        public 확률 확률(int n, double p) { return 이질.등간격(0.5 * p, 1.5 * p, n); }
    }

    // ── 생성03 빌더 · 인자 네 개와 설정을 단계별로 조립 (검증은 입구와 같은 규칙) ──
    record 판정설정(연산자식 연산자, int 횟수, 확률 확률, int 기준, int 차수) {}

    static final class 판정설정빌더 {
        private 연산자식 연산자 = 극점.of(0, 1);
        private int 횟수 = 100, 기준 = 1, 차수 = 2;
        private 확률 확률 = new 동일(0.5);

        판정설정빌더 연산자(연산자식 v) { 연산자 = v; return this; }
        판정설정빌더 시행(int n, double p) { 횟수 = n; 확률 = new 동일(p); return this; }
        판정설정빌더 기준(int k) { 기준 = k; return this; }
        판정설정빌더 차수(int m) { 차수 = m; return this; }

        /** 실패도 값 (Optional.empty). */
        java.util.Optional<판정설정> 만들기() {
            문맥 c = new 문맥();
            c.입구(횟수, 확률, 기준);
            boolean ok = c.보류 == null && 횟수 > 0 && 연산자 != null && 차수 >= 1 && 차수 <= 상한.최대차수;
            return ok ? java.util.Optional.of(new 판정설정(연산자, 횟수, 확률, 기준, 차수)) : java.util.Optional.empty();
        }

        static 결과 실행(판정설정 s) { return new 판정틀().차수(s.차수()).판정(s.연산자(), s.횟수(), s.확률(), s.기준()); }
    }

    // ── 생성04 프로토타입 · 판정틀.복제() (통로는 복사하지 않음) ──

    // ── 생성05 싱글턴 · if ← 여기: 분포는 하나뿐인 저장소에서 (key 에 전략 이름, 상한) ──
    enum 분포저장소 {
        유일;
        private final 상한캐시<분포키, 분포> 표 = new 상한캐시<>(256, 상한.캐시바이트, 분포::바이트);

        분포전략 통해(분포전략 안) {
            if (안 == null) throw new 설정위험();
            return new 분포전략() {
                @Override public String 이름() { return "저장소(" + 안.이름() + ")"; }
                @Override public 분포 만들기(int n, 확률 q) { return 표.얻기(new 분포키(안.이름(), n, q), () -> 안.만들기(n, q)); }
            };
        }

        int 크기() { return 표.크기(); }
        void 비우기() { 표.비우기(); }
    }

    // ── 구조06 어댑터 · for ← 여기: 외부 상태전이 행렬을 점화식요청을 상속한 타입으로 ──
    static final class 행렬점화식요청 extends 점화식요청 {
        static final 행렬점화식요청 유일 = new 행렬점화식요청();

        private 행렬점화식요청() {}

        /** 크랭크-니콜슨 M = (I - h/2·A)⁻¹(I + h/2·A), A = [[0,1],[-ω²,0]] 의 고윳값 중 허수부가 큰 것. */
        @Override 점화 처리(판정틀 d, 쌍 p) {
            double ω = p.z().im(), a = d.h() / 2, w2 = ω * ω, det = 1 + a * a * w2;
            double i00 = 1 / det, i01 = a / det, i10 = -a * w2 / det, i11 = 1 / det;
            double m00 = i00 + i01 * (-a * w2), m01 = i00 * a + i01, m10 = i10 + i11 * (-a * w2), m11 = i10 * a + i11;
            double tr = m00 + m11, dt = m00 * m11 - m01 * m10, disc = tr * tr / 4 - dt;
            복소 λ = disc < 0 ? new 복소(tr / 2, Math.sqrt(-disc)) : new 복소(tr / 2 + Math.sqrt(disc), 0);
            return new 점화(p.w(), λ.크기(), λ.각());
        }
    }

    static final class 어댑터판정기 extends 판정틀 {
        @Override protected 점화식요청 점화식효과() { return 행렬점화식요청.유일; }
    }

    // ── 구조07 브리지 · if ← 여기: 기본분포.점화식 ↔ 기본분포.순수 ──

    // ── 구조08 컴포지트 · for ← 여기: 트리를 (가중치, 극점) 열로 편다 (깊이·잎 상한) ──
    static final class 합성판정기 extends 판정틀 {
        @Override protected List<쌍> 연산자열(연산자식 e, 문맥 c) {
            if (e == null) {
                c.낳기(new 연산자위험());
                return List.of();
            }
            List<쌍> 잎 = new ArrayList<>();
            if (!펼치기(e, 1.0, 0, 잎)) {
                c.낳기(new 상한초과());
                return List.of();
            }
            return 극점검사(잎, c);
        }

        private static boolean 펼치기(연산자식 e, double w, int 깊이, List<쌍> out) {
            if (깊이 > 상한.최대합성깊이 || out.size() > 상한.최대연산자수 || e == null) return false;
            switch (e) {
                case 극점 p -> out.add(new 쌍(w, p.z()));
                case 극점목록 l -> l.zs().forEach(zz -> out.add(new 쌍(w, zz)));
                case 합성 h -> {
                    for (가지 g : h.자식()) if (!펼치기(g.노드(), w * g.가중(), 깊이 + 1, out)) return false;
                }
            }
            return out.size() <= 상한.최대연산자수;
        }
    }

    // ── 구조09 데코레이터 · 네 칸에서 오가는 요청을 감싼다: 기록통로 · 시간통로 ──

    // ── 구조10 퍼사드 · 함수 하나로 판정 ──
    record 판정답(boolean 통과함, 결과 결과값) {}

    static 판정답 판정하기(double ω, int 횟수, 확률 q, int 기준, boolean 정밀) {
        판정틀 d = new 판정틀().전략(q instanceof 이질 ? 기본분포.이질분포 : 기본분포.점화식).차수(정밀 ? 3 : 2);
        결과 r = d.판정(극점.of(0, ω), 횟수, q, 기준);
        return new 판정답(r instanceof 통과, r);
    }

    // ── 구조11 플라이웨이트 · 효과 토큰 공유, 분포·마스크 읽기 전용 공유 (메커니즘 전체) ──

    // ── 구조12 프록시 · 판정틀 앞의 key→value 프록시 (key 에 설정 지문, 저장소 상한) ──
    record 프록시키(String 지문, 연산자식 연산자, int 횟수, 확률 확률, int 기준) {}

    static final class 프록시저장소 {
        private final 상한캐시<프록시키, 결과> 표 = new 상한캐시<>(4_096, Long.MAX_VALUE, r -> 0);

        int 크기() { return 표.크기(); }
    }

    static final class DB프록시 {
        private final 판정틀 진짜;
        private final 프록시저장소 저장;
        int 계산횟수;

        DB프록시(판정틀 진짜, 프록시저장소 저장) {
            if (진짜 == null || 저장 == null) throw new 설정위험();
            this.진짜 = 진짜;
            this.저장 = 저장;
        }

        결과 판정(연산자식 e, int n, 확률 q, int k) {
            return 저장.표.얻기(new 프록시키(지문(진짜), e, n, q, k), () -> {
                계산횟수++;
                return 진짜.판정(e, n, q, k);
            });
        }

        static String 지문(판정틀 d) {
            return d.getClass().getName() + "|h=" + d.h() + "|차수=" + d.차수() + "|전략=" + d.전략().이름();
        }
    }

    // ── 행동13 책임 연쇄 · try ← 여기: 완화기각 → 서로소아님 → 기각 ──
    static final class 완화판정기 extends 판정틀 {
        private final int 한도;
        volatile List<String> 마지막경로 = List.of();

        완화판정기(int 한도) {
            if (한도 < 0 || 한도 > 상한.최대완화한도) throw new 설정위험();
            this.한도 = 한도;
        }

        @Override protected int 완화한도() { return 한도; }

        @Override protected 기각 기각만들기(int 기준, int 길이) { return new 완화기각(기준, 길이); }
    }

    // ── 행동14 커맨드 · (효과 타입, 값) = 명령. 상한 있는 녹화와 타입 확인 재생 ──
    static final class 녹화판정기 extends 판정틀 {
        final 녹화통로 녹화;

        녹화판정기(int 최대) {
            녹화통로 r = new 녹화통로(기본통로, 최대);
            this.녹화 = r;
            씌우기(안 -> r);
        }
    }

    // ── 행동15 인터프리터 · try ← 여기: '서로소일 때만 허용'을 작은 언어로 (깊이 상한) ──
    sealed interface 식 {
        boolean[] 해석(int n);
        int 깊이();
        default 식 그리고(식 b) { return new 그리고식(this, b); }
        default 식 또는(식 b) { return new 또는식(this, b); }
        default 식 아님() { return new 아님식(this); }
    }

    record 서로소식(int k) implements 식 {
        서로소식 { if (k < 1 || k > 상한.최대기준) throw new 설정위험(); }
        public boolean[] 해석(int n) {
            boolean[] m = new boolean[n + 1];
            for (int N = 0; N <= n; N++) m[N] = 수치.gcd(N, k) == 1;
            return m;
        }
        public int 깊이() { return 1; }
    }

    record 짝수식() implements 식 {
        public boolean[] 해석(int n) {
            boolean[] m = new boolean[n + 1];
            for (int N = 0; N <= n; N++) m[N] = N % 2 == 0;
            return m;
        }
        public int 깊이() { return 1; }
    }

    record 이상식(int k) implements 식 {
        public boolean[] 해석(int n) {
            boolean[] m = new boolean[n + 1];
            for (int N = 0; N <= n; N++) m[N] = N >= k;
            return m;
        }
        public int 깊이() { return 1; }
    }

    record 그리고식(식 a, 식 b) implements 식 {
        그리고식 { if (a == null || b == null) throw new 설정위험(); if (Math.max(a.깊이(), b.깊이()) >= 상한.최대식깊이) throw new 상한초과(); }
        public boolean[] 해석(int n) {
            boolean[] x = a.해석(n), y = b.해석(n);
            for (int i = 0; i <= n; i++) x[i] &= y[i];
            return x;
        }
        public int 깊이() { return 1 + Math.max(a.깊이(), b.깊이()); }
    }

    record 또는식(식 a, 식 b) implements 식 {
        또는식 { if (a == null || b == null) throw new 설정위험(); if (Math.max(a.깊이(), b.깊이()) >= 상한.최대식깊이) throw new 상한초과(); }
        public boolean[] 해석(int n) {
            boolean[] x = a.해석(n), y = b.해석(n);
            for (int i = 0; i <= n; i++) x[i] |= y[i];
            return x;
        }
        public int 깊이() { return 1 + Math.max(a.깊이(), b.깊이()); }
    }

    record 아님식(식 a) implements 식 {
        아님식 { if (a == null) throw new 설정위험(); if (a.깊이() >= 상한.최대식깊이) throw new 상한초과(); }
        public boolean[] 해석(int n) {
            boolean[] x = a.해석(n);
            for (int i = 0; i <= n; i++) x[i] = !x[i];
            return x;
        }
        public int 깊이() { return 1 + a.깊이(); }
    }

    static final class 조건판정기 extends 판정틀 {
        private final 식 조건;

        조건판정기(식 조건) {
            if (조건 == null) throw new 설정위험();
            this.조건 = 조건;
        }

        @Override protected boolean[] 허용(int n, int 기준) { return 조건.해석(n); }
    }

    // ── 행동16 이터레이터 · 네 칸 바깥에서 확률을 지연 계산으로 훑는다 ──
    static final class 확률훑기 implements Iterable<Map.Entry<Double, 결과>> {
        private final 판정틀 판정기;
        private final List<Double> 확률들;
        int 계산수;

        확률훑기(판정틀 판정기, List<Double> 확률들) {
            this.판정기 = 판정기;
            this.확률들 = List.copyOf(확률들);
        }

        @Override public Iterator<Map.Entry<Double, 결과>> iterator() {
            Iterator<Double> it = 확률들.iterator();
            return new Iterator<>() {
                @Override public boolean hasNext() { return it.hasNext(); }

                @Override public Map.Entry<Double, 결과> next() {
                    계산수++;
                    double q = it.next();
                    return Map.entry(q, 판정기.판정(z(0, 2), 1000, p(q), 7));
                }
            };
        }
    }

    // ── 행동17 중재자 · try 끝의 통지가 중재자에게만 간다 ──
    static final class 판정위원회 {
        private final double 허용오차;
        final Map<String, Double> 보고 = Collections.synchronizedMap(new TreeMap<>());

        판정위원회(double 허용오차) { this.허용오차 = 허용오차; }

        판정틀 등록(String 이름, 판정틀 d) { return d.구독(v -> 보고.put(이름, v)); }

        boolean 합의() {
            synchronized (보고) {
                return 보고.values().stream().mapToDouble(Double::doubleValue).max().orElse(0)
                        - 보고.values().stream().mapToDouble(Double::doubleValue).min().orElse(0) <= 허용오차;
            }
        }
    }

    // ── 행동18 메멘토 · 설정 스냅샷 (복원도 setter 검증을 거친다) ──
    record 스냅샷(double h, int 차수, 분포전략 전략, int 구독자수) {}

    static 스냅샷 메멘토저장(판정틀 d) { return new 스냅샷(d.h(), d.차수(), d.전략(), d.구독자수()); }

    static void 메멘토복원(판정틀 d, 스냅샷 s) {
        d.h(s.h()).차수(s.차수()).전략(s.전략());
        d.구독자유지(s.구독자수());
    }

    // ── 행동19 옵저버 · try ← 여기: 허용된 값만 통지 (구독자 예외 격리, R11) ──
    static final class 통계구독자 implements 구독자 {
        int 개수;
        double 합;

        @Override public void 받기(double 값) {
            개수++;
            합 += 값;
        }
    }

    // ── 행동20 상태 · for·try ← 여기: 차수를 상태 객체가 정한다 ──
    enum 적응상태 {
        탐색(1) { 적응상태 다음(double 변화) { return 변화 > 0.05 ? 정밀 : this; } },
        정밀(3) { 적응상태 다음(double 변화) { return 변화 < 0.01 ? 탐색 : this; } };

        final int 차수;

        적응상태(int 차수) { this.차수 = 차수; }

        abstract 적응상태 다음(double 변화);
    }

    static final class 적응판정기 extends 판정틀 {
        private 적응상태 상태 = 적응상태.탐색;
        private Double 직전;
        final List<String> 이력 = new ArrayList<>();

        적응판정기() { 구독(this::전이); }

        @Override public int 차수() { return 상태.차수; }

        /** 상태가 차수를 소유한다: 바깥 설정(프로토타입·메멘토 복원)은 거부 (v3 상태_메멘토). */
        @Override public 판정틀 차수(int m) { throw new 설정위험(); }

        적응상태 상태() { return 상태; }

        private void 전이(double 값) {
            if (이력.size() < 상한.이력) 이력.add(상태.name());
            double 변화 = 직전 == null ? 0.0 : Math.abs(값 - 직전);
            상태 = 상태.다음(변화);
            직전 = 값;
        }
    }

    // ── 행동21 전략 · try ← 여기: 집계(기댓값 / 최빈 / 최악)를 갈아 끼운다 ──
    @FunctionalInterface interface 집계전략 { double 집계(double[] 정규가중, double[] 해); }

    static final 집계전략 기댓값 = 수치::내적;
    static final 집계전략 최빈 = (g, s) -> s[수치.최대위치(g)];
    static final 집계전략 최악 = (g, s) -> {
        double m = Double.POSITIVE_INFINITY;
        for (int i = 0; i < g.length; i++) if (g[i] > 1e-12) m = Math.min(m, s[i]);
        return m;
    };

    static final class 전략판정기 extends 판정틀 {
        private final 집계전략 전략값;

        전략판정기(집계전략 s) {
            if (s == null) throw new 설정위험();
            전략값 = s;
        }

        @Override protected double 집계(double[] 가중, double 합, double[] 해) {
            double[] g = new double[가중.length];
            for (int i = 0; i < g.length; i++) g[i] = 가중[i] / 합;
            return 전략값.집계(g, 해);
        }
    }

    // ── 행동22 템플릿 메서드 · 판정 자체가 템플릿(final). 훅만 바꾼다 ──
    static final class 소수길이판정기 extends 판정틀 {
        @Override protected boolean[] 허용(int n, int 기준) { return 수치.소수체(n); }
    }

    static final class 분산판정기 extends 판정틀 {
        @Override protected double 집계(double[] 가중, double 합, double[] 해) {
            double 평균 = 0, 분산 = 0;
            for (int i = 0; i < 가중.length; i++) 평균 += 가중[i] / 합 * 해[i];
            for (int i = 0; i < 가중.length; i++) 분산 += 가중[i] / 합 * (해[i] - 평균) * (해[i] - 평균);
            return 분산;
        }
    }

    // ── 행동23 비지터 · 예외 상속을 따라 방문. Class 리터럴 표로 디스패치 (문자열 조회 없음, R9) ──
    interface 방문자 { Map<Class<?>, BiFunction<Class<?>, List<Object>, Object>> 표(); }

    static Object 받기(Class<? extends 판정예외> t, 방문자 v, List<Object> 값) {
        Map<Class<?>, BiFunction<Class<?>, List<Object>, Object>> 표 = v.표();
        for (Class<?> k = t; k != null && 판정예외.class.isAssignableFrom(k); k = k.getSuperclass()) {
            BiFunction<Class<?>, List<Object>, Object> f = 표.get(k);
            if (f != null) return f.apply(t, 값);
        }
        return null;
    }

    static final class 비용추정 implements 방문자 {
        private static final Map<Class<?>, BiFunction<Class<?>, List<Object>, Object>> 표 = Map.of(
                점화식요청.class, (t, v) -> 1,
                시행.class, (t, v) -> v.get(0),
                행동효과.class, (t, v) -> 1,
                기각.class, (t, v) -> 0);

        @Override public Map<Class<?>, BiFunction<Class<?>, List<Object>, Object>> 표() { return 표; }
    }

    static final class 설명 implements 방문자 {
        private static final Map<Class<?>, BiFunction<Class<?>, List<Object>, Object>> 표 = Map.of(
                점화식요청.class, (t, v) -> "극점 " + ((쌍) v.get(0)).z() + "의 파데 배율",
                시행.class, (t, v) -> v.get(0) + "회 독립시행 분포",
                판정예외.class, (t, v) -> t.getSimpleName());

        @Override public Map<Class<?>, BiFunction<Class<?>, List<Object>, Object>> 표() { return 표; }
    }

    // ── 동시성24 생산자-소비자 · 소비자 한 단계 = 네 칸 한 바퀴. 버퍼 상한 ──
    static final class 생산소비환경 {
        final ArrayDeque<Double> 버퍼 = new ArrayDeque<>();
        final int 용량;
        boolean 생산끝;
        final List<String> 기록 = new ArrayList<>();
        final List<결과> 결과들 = new ArrayList<>();
        final 판정틀 판정기 = new 판정틀();

        생산소비환경(int 용량) {
            if (용량 < 1 || 용량 > 상한.우편함) throw new 설정위험();
            this.용량 = 용량;
        }
    }

    static final class 생산자 implements 작업<생산소비환경> {
        private final List<Double> 확률들;
        private int 커서;

        생산자(List<Double> 확률들) { this.확률들 = List.copyOf(확률들); }

        @Override public 단계 한단계(생산소비환경 환) {
            if (커서 == 확률들.size()) {
                환.생산끝 = true;
                return 단계.끝;
            }
            if (환.버퍼.size() >= 환.용량) return 단계.대기;
            환.버퍼.addLast(확률들.get(커서));
            환.기록.add("P" + 커서++);
            return 단계.진행;
        }
    }

    static final class 소비자 implements 작업<생산소비환경> {
        @Override public 단계 한단계(생산소비환경 환) {
            if (환.버퍼.isEmpty()) return 환.생산끝 ? 단계.끝 : 단계.대기;
            환.결과들.add(환.판정기.판정(z(0, 2), 500, p(환.버퍼.pollFirst()), 7));
            환.기록.add("C" + (환.결과들.size() - 1));
            return 단계.진행;
        }
    }

    // ── 동시성25 액터 · 메시지 = (행동효과를 상속한 타입, 값). 우편함 상한, 값 타입 확인 ──
    static sealed abstract class 메시지 extends 행동효과 {
        abstract void 처리(액터 a, List<Object> 값);

        @Override Object 재처리(판정틀 d, List<Object> 값) { throw new 설정위험(); }
    }

    static final class 판정요청 extends 메시지 {
        static final 판정요청 유일 = new 판정요청();

        private 판정요청() {}

        @Override void 처리(액터 a, List<Object> 값) {
            if (값.size() != 2 || !(값.get(0) instanceof Double q) || !(값.get(1) instanceof 액터 답장)) throw new 설정위험();
            a.보내기(답장, 결과보고.유일, q, a.판정기.판정(z(0, 2), 500, p(q), 7));
        }
    }

    static final class 결과보고 extends 메시지 {
        static final 결과보고 유일 = new 결과보고();

        private 결과보고() {}

        @Override void 처리(액터 a, List<Object> 값) {
            if (값.size() != 2 || !(값.get(0) instanceof Double q) || !(값.get(1) instanceof 결과 r)) throw new 설정위험();
            a.모음.put(q, r);
        }
    }

    static final class 액터환경 {
        int 미처리;
        final List<String> 기록 = new ArrayList<>();
    }

    record 편지(메시지 t, List<Object> 값) {
        편지 { 값 = List.copyOf(값); }
    }

    static final class 액터 implements 작업<액터환경> {
        final String 이름;
        private final 액터환경 환;
        private final ArrayDeque<편지> 우편함 = new ArrayDeque<>();
        final 판정틀 판정기 = new 판정틀();
        final Map<Double, 결과> 모음 = new TreeMap<>();

        액터(String 이름, 액터환경 환) {
            this.이름 = 이름;
            this.환 = 환;
        }

        void 보내기(액터 받는이, 메시지 t, Object... 값) {
            if (받는이.우편함.size() >= 상한.우편함) throw new 우편함초과();
            받는이.우편함.addLast(new 편지(t, List.of(값)));
            환.미처리++;
        }

        @Override public 단계 한단계(액터환경 e) {
            if (우편함.isEmpty()) return e.미처리 == 0 ? 단계.끝 : 단계.대기;
            편지 m = 우편함.pollFirst();
            e.미처리--;
            e.기록.add(이름 + ":" + m.t().getClass().getSimpleName());
            m.t().처리(this, m.값());
            return 단계.진행;
        }
    }

    // ── 동시성26 작업자 풀 · 작업자 한 단계 = 네 칸 한 바퀴. 배분은 점화식 차례 ──
    record 일(연산자식 연산자, int 횟수, 확률 확률, int 기준) {}

    static final class 풀환경 {
        final ArrayDeque<Map.Entry<Integer, 일>> 대기열 = new ArrayDeque<>();
        final Map<Integer, 결과> 결과들 = new TreeMap<>();
        final Map<Integer, String> 담당 = new TreeMap<>();
    }

    static final class 풀작업자 implements 작업<풀환경> {
        private final String 이름;
        private final 판정틀 판정기 = new 판정틀();

        풀작업자(String 이름) { this.이름 = 이름; }

        @Override public 단계 한단계(풀환경 환) {
            Map.Entry<Integer, 일> e = 환.대기열.pollFirst();
            if (e == null) return 단계.끝;
            일 w = e.getValue();
            환.결과들.put(e.getKey(), 판정기.판정(w.연산자(), w.횟수(), w.확률(), w.기준()));
            환.담당.put(e.getKey(), 이름);
            return 단계.진행;
        }
    }

    // ── 동시성27 리액터 · 외부 사건 로그 재생. 순서·값 검증, 훅 교체는 허용된 규칙 타입만 (R12) ──
    static sealed abstract class 사건 extends 행동효과 {
        abstract void 처리(리액터 r, List<Object> 값);

        @Override Object 재처리(판정틀 d, List<Object> 값) { throw new 설정위험(); }
    }

    static final class 판정사건 extends 사건 {
        static final 판정사건 유일 = new 판정사건();

        private 판정사건() {}

        @Override void 처리(리액터 r, List<Object> 값) {
            if (값.size() != 1 || !(값.get(0) instanceof Double q)) throw new 설정위험();
            r.결과들.add(r.판정기.판정(z(0, 2), 500, p(q), 7));
        }
    }

    static final class 기준변경사건 extends 사건 {
        static final 기준변경사건 유일 = new 기준변경사건();

        private 기준변경사건() {}

        @Override void 처리(리액터 r, List<Object> 값) {
            if (값.size() != 1 || !(값.get(0) instanceof Integer k)) throw new 설정위험();
            r.판정기.규칙 = new 배수제외(k);
        }
    }

    record 배수제외(int k) {
        배수제외 { if (k < 1 || k > 상한.최대기준) throw new 설정위험(); }
    }

    static final class 리액터판정기 extends 판정틀 {
        volatile 배수제외 규칙;

        @Override protected boolean[] 허용(int n, int 기준) {
            배수제외 r = 규칙;
            if (r == null) return super.허용(n, 기준);
            boolean[] m = new boolean[n + 1];
            for (int N = 0; N <= n; N++) m[N] = N % r.k() != 0;
            return m;
        }
    }

    record 사건항목(int 도착, 사건 t, List<Object> 값) {
        사건항목 { if (도착 < 0 || t == null) throw new 설정위험(); 값 = List.copyOf(값); }
    }

    static final class 리액터 implements 작업<Object> {
        private final List<사건항목> 로그;
        private int 커서, 시계;
        final 리액터판정기 판정기 = new 리액터판정기();
        final List<결과> 결과들 = new ArrayList<>();
        final List<String> 처리기록 = new ArrayList<>();

        리액터(List<사건항목> 로그) {
            if (로그.size() > 상한.사건) throw new 상한초과();
            for (int i = 1; i < 로그.size(); i++) if (로그.get(i).도착() < 로그.get(i - 1).도착()) throw new 사건순서위험();
            this.로그 = List.copyOf(로그);
        }

        @Override public 단계 한단계(Object 환경) {
            while (커서 < 로그.size() && 로그.get(커서).도착() <= 시계) {
                사건항목 e = 로그.get(커서++);
                e.t().처리(this, e.값());
                처리기록.add(시계 + ":" + e.t().getClass().getSimpleName());
            }
            시계++;
            return 커서 == 로그.size() ? 단계.끝 : 단계.진행;
        }
    }

    // ═══════════════════════════════ v3조합: 다중 상속 대신 칸 선언 + 생성 시점 충돌 거부 ═══════════════════════════════
    enum 칸 { 구독자, 요청, 집계, 허용, 연산자열, 차수, 기각 }

    enum 기능 {
        관찰(칸.구독자), 기록(칸.요청), 녹화(칸.요청), 최빈(칸.집계), 해석(칸.허용), 소수(칸.허용), 합성(칸.연산자열), 상태(칸.차수), 완화(칸.기각);

        final 칸 자리;

        기능(칸 자리) { this.자리 = 자리; }
    }

    static final Set<칸> 협력형 = Collections.unmodifiableSet(EnumSet.of(칸.요청, 칸.구독자));

    /** 같은 칸을 둘 이상이 바꾸면 만들기 전에 거부 (v3 의 '정의 시점 거부'). */
    static 조합틀 조합(기능... 기능들) {
        EnumSet<기능> 집합 = EnumSet.noneOf(기능.class);
        Map<칸, 기능> 본 = new EnumMap<>(칸.class);
        for (기능 f : 기능들) {
            if (f == null) throw new 설정위험();
            if (!집합.add(f) || 협력형.contains(f.자리)) continue;
            if (본.putIfAbsent(f.자리, f) != null) throw new 칸충돌();
        }
        return new 조합틀(집합);
    }

    static final class 조합틀 extends 판정틀 {
        final Set<기능> 기능들;
        final List<Double> 관찰값 = Collections.synchronizedList(new ArrayList<>());
        기록통로 기록통;
        녹화통로 녹화통;
        private 적응상태 상태 = 적응상태.탐색;
        private Double 직전;

        private 조합틀(EnumSet<기능> fs) {
            기능들 = Collections.unmodifiableSet(EnumSet.copyOf(fs));
            if (있음(기능.관찰)) 구독(v -> { if (관찰값.size() < 상한.이력) 관찰값.add(v); });
            if (있음(기능.기록)) 씌우기(안 -> 기록통 = new 기록통로(안, 256));
            if (있음(기능.녹화)) 씌우기(안 -> 녹화통 = new 녹화통로(안, 256));
            if (있음(기능.상태)) 구독(this::전이);
        }

        private boolean 있음(기능 f) { return 기능들.contains(f); }

        @Override public int 차수() { return 있음(기능.상태) ? 상태.차수 : super.차수(); }

        private void 전이(double 값) {
            double 변화 = 직전 == null ? 0.0 : Math.abs(값 - 직전);
            상태 = 상태.다음(변화);
            직전 = 값;
        }

        @Override protected List<쌍> 연산자열(연산자식 e, 문맥 c) {
            if (있음(기능.합성) && e instanceof 극점 p) {
                복소 zz = p.z();
                return 극점검사(List.of(new 쌍(0.5, zz), new 쌍(0.5, zz.켤레()), new 쌍(1.0, new 복소(-0.5, 0))), c);
            }
            return super.연산자열(e, c);
        }

        @Override protected boolean[] 허용(int n, int 기준) {
            if (있음(기능.해석)) {
                boolean[] m = new boolean[n + 1];
                for (int N = 0; N <= n; N++) m[N] = 수치.gcd(N, 기준) == 1 && N % 2 == 1;
                return m;
            }
            if (있음(기능.소수)) return 수치.소수체(n);
            return super.허용(n, 기준);
        }

        @Override protected double 집계(double[] 가중, double 합, double[] 해) {
            return 있음(기능.최빈) ? 해[수치.최대위치(가중)] : super.집계(가중, 합, 해);
        }

        @Override protected int 완화한도() { return 있음(기능.완화) ? 3 : 0; }

        @Override protected 기각 기각만들기(int 기준, int 길이) {
            return 있음(기능.완화) ? new 완화기각(기준, 길이) : super.기각만들기(기준, 길이);
        }
    }

    // ═════════════════════════════════════ 검사 (테스트) ═════════════════════════════════════
    //  여기부터는 자체 검사 코드다. 정적 검사는 이 줄 위(제품 코드)만 본다.

    static void 확인(boolean 조건, String 무엇) { if (!조건) throw new AssertionError(무엇); }

    static void 근사(double 실제, double 기대, double 허용, String 무엇) {
        if (!(Math.abs(실제 - 기대) <= 허용)) throw new AssertionError(무엇 + ": " + 실제 + " ≠ " + 기대);
    }

    static double 값(결과 r) {
        if (r instanceof 통과 t) return t.값();
        throw new AssertionError("통과 아님: " + r);
    }

    static Map<String, Object> 표(Object... kv) {
        Map<String, Object> m = new LinkedHashMap<>();
        for (int i = 0; i < kv.length; i += 2) m.put((String) kv[i], kv[i + 1]);
        return m;
    }

    /** v3(Python) 실측 참값. 같은 입력에서 Java 판과 1e-9 안에서 일치해야 한다. */
    static final double V3_기본 = 0.36205371034211775, V3_감쇠 = 0.7408571120660103, V3_이질 = 0.8250015028389337,
            V3_동일 = 0.8249891099192219, V3_차수1 = 0.36205408304695025, V3_완화 = 0.9998000066665778,
            V3_최빈 = 0.3642211066906468, V3_최악 = 0.08070844845483338, V3_소수길이 = 0.3612715610161323,
            V3_분산 = 0.0014575992222362268, V3_중첩 = 1.102910822408128;
    static final double 허용오차 = 1e-9;

    static Map<String, Object> 시연01() {
        double 진동 = 값(new 진동판정기().판정(null, 2000, p(0.3), 6));
        double 감쇠 = 값(new 감쇠판정기().판정(null, 2000, p(0.3), 6));
        확인(-1 < 진동 && 진동 < 1 && 0 < 감쇠 && 감쇠 < 1, "범위");
        근사(진동, V3_기본, 허용오차, "v3 진동");
        근사(감쇠, V3_감쇠, 허용오차, "v3 감쇠");
        return 표("진동", 진동, "감쇠", 감쇠);
    }

    static Map<String, Object> 시연02() {
        스킴군 동 = new 동일확률군(), 이 = new 이질확률군();
        double a = 값(동.판정기().판정(z(0, 2), 1000, 동.확률(1000, 0.3), 6));
        double b = 값(이.판정기().판정(z(0, 2), 1000, 이.확률(1000, 0.3), 6));
        확인(Math.abs(a - b) < 0.05, "군 차이");
        근사(a, V3_동일, 허용오차, "v3 동일");
        근사(b, V3_이질, 1e-8, "v3 이질(FFT 대 점화식)");
        return 표("동일", a, "이질", b);
    }

    static Map<String, Object> 시연03() {
        var s = new 판정설정빌더().연산자(z(0, 2)).시행(2000, 0.3).기준(6).차수(3).만들기();
        확인(s.isPresent() && new 판정설정빌더().시행(10, 1.5).만들기().isEmpty(), "빌더 검증");
        확인(new 판정설정빌더().시행(-3, 0.5).만들기().isEmpty() && new 판정설정빌더().차수(99).만들기().isEmpty(), "빌더 입구 규칙 공유");
        return 표("결과", 값(판정설정빌더.실행(s.get())));
    }

    static Map<String, Object> 시연04() {
        List<Double> 기록 = new ArrayList<>();
        판정틀 원형 = new 판정틀().구독(기록::add);
        판정틀 거친 = 원형.복제().h(2e-3);
        double a = 값(원형.판정(z(0, 2), 1000, p(0.5), 7));
        double b = 값(거친.판정(z(0, 2), 500, p(0.5), 7));
        확인(원형.h() == 1e-3 && 기록.size() == 2 && Math.abs(a - b) < 1e-2, "프로토타입");
        기록통로[] 감시 = new 기록통로[1];
        원형.씌우기(안 -> 감시[0] = new 기록통로(안, 16));
        원형.복제().판정(z(0, 2), 100, p(0.5), 7);
        확인(감시[0].기록().isEmpty(), "복제는 원본의 데코레이터를 쓰지 않음");
        return 표("원형", a, "복제", b);
    }

    static Map<String, Object> 시연05() {
        분포저장소.유일.비우기();
        분포전략 s = 분포저장소.유일.통해(기본분포.점화식);
        double a = 값(new 판정틀().전략(s).판정(z(0, 2), 2000, p(0.3), 6));
        double b = 값(new 판정틀().전략(s).판정(z(0, 3), 2000, p(0.3), 6));
        확인(분포저장소.유일.크기() == 1, "하나의 저장소");
        new 판정틀().전략(분포저장소.유일.통해(기본분포.순수)).판정(z(0, 2), 2000, p(0.3), 6);
        확인(분포저장소.유일.크기() == 2, "다른 구현은 다른 key (싱글턴+브리지)");
        return 표("a", a, "b", b, "저장된_분포", 분포저장소.유일.크기());
    }

    static Map<String, Object> 시연06() {
        double a = 값(new 판정틀().차수(1).판정(z(0, 2), 2000, p(0.3), 6));
        double b = 값(new 어댑터판정기().판정(z(0, 2), 2000, p(0.3), 6));
        확인(Math.abs(a - b) < 1e-10, "파데(1,1) = 크랭크-니콜슨");
        근사(a, V3_차수1, 허용오차, "v3 차수1");
        return 표("파데(1,1)", a, "외부행렬", b);
    }

    static Map<String, Object> 시연07() {
        double a = 값(new 판정틀().전략(기본분포.점화식).판정(z(0, 2), 2000, p(0.3), 6));
        double b = 값(new 판정틀().전략(기본분포.순수).판정(z(0, 2), 2000, p(0.3), 6));
        확인(Math.abs(a - b) < 1e-10, "브리지");
        return 표("점화식구현", a, "순수구현", b);
    }

    static Map<String, Object> 시연08() {
        판정틀 d = new 합성판정기();
        합성 대칭 = 합성.of(new 가지(0.5, z(0, 2)), new 가지(0.5, z(0, -2)));
        합성 중첩 = 합성.of(new 가지(1.0, 대칭), new 가지(1.0, z(-0.5, 0)));
        double a = 값(d.판정(z(0, 2), 2000, p(0.3), 6)), b = 값(d.판정(대칭, 2000, p(0.3), 6)), c = 값(d.판정(중첩, 2000, p(0.3), 6));
        확인(Math.abs(a - b) < 1e-12 && Math.abs(c - (a + 값(d.판정(z(-0.5, 0), 2000, p(0.3), 6)))) < 1e-12, "컴포지트");
        근사(c, V3_중첩, 허용오차, "v3 중첩");
        확인(new 판정틀().판정(대칭, 100, p(0.3), 6) instanceof 거부, "기본 판정틀은 합성 형식을 거부");
        return 표("잎", a, "대칭", b, "중첩", c);
    }

    static Map<String, Object> 시연09() {
        기록통로[] 기록 = new 기록통로[1];
        시간통로[] 시간 = new 시간통로[1];
        판정틀 d = new 판정틀().씌우기(안 -> 기록[0] = new 기록통로(안, 64)).씌우기(안 -> 시간[0] = new 시간통로(안));
        double r = 값(d.판정(z(0, 2), 2000, p(0.3), 6));
        확인(기록[0].기록().equals(List.of("판정예외.효과.생성효과.점화식요청", "판정예외.효과.행동효과.시행", "판정예외.효과.행동효과.통지")), "기록 " + 기록[0].기록());
        확인(시간[0].소요().size() == 3, "시간");
        return 표("결과", r, "기록", 기록[0].기록());
    }

    static Map<String, Object> 시연10() {
        판정답 a = 판정하기(2.0, 2000, p(0.3), 6, false), b = 판정하기(2.0, 10, p(1.0), 10, false);
        double[] 교대 = new double[300];
        for (int i = 0; i < 300; i++) 교대[i] = i % 2 == 0 ? 0.2 : 0.4;
        판정답 c = 판정하기(2.0, 300, new 이질(교대), 6, true);
        확인(a.통과함() && !b.통과함() && c.통과함(), "퍼사드");
        return 표("값", a.결과값(), "기각", b.결과값(), "이질", c.결과값());
    }

    static Map<String, Object> 시연11() {
        판정틀 d = new 판정틀();
        long 전 = 효과.생성수.get();
        int 횟수 = 0;
        for (int i = 0; i < 100; i++)
            for (연산자식 e : List.of(z(0, 2), z(0, 3), z(-0.5, 0))) {
                d.판정(e, 500, p(0.4), 7);
                횟수++;
            }
        확인(효과.생성수.get() == 전, "효과 인스턴스 0개");
        확인(기본분포.점화식.만들기(500, p(0.4)) == 기본분포.점화식.만들기(500, p(0.4)), "같은 분포 공유");
        return 표("판정", 횟수, "효과요청", 횟수 * 3, "새효과인스턴스", 효과.생성수.get() - 전);
    }

    static Map<String, Object> 시연12() {
        프록시저장소 공유 = new 프록시저장소();
        DB프록시 p1 = new DB프록시(new 판정틀(), 공유);
        List<결과> a = new ArrayList<>();
        for (int i = 0; i < 5; i++) a.add(p1.판정(z(0, 2), 2000, p(0.3), 6));
        결과 b = p1.판정(z(0, 2), 10, p(1.0), 10);
        확인(p1.계산횟수 == 2 && new HashSet<>(a).size() == 1, "프록시 캐시");
        확인(b.equals(new 기각됨("판정예외.기각.서로소아님", 10, 10)), "기각 값");
        DB프록시 p4 = new DB프록시(new 판정틀().차수(4), 공유);
        DB프록시 p1b = new DB프록시(new 판정틀().차수(1), 공유);
        확인(!p4.판정(z(0, 2), 2000, p(0.3), 6).equals(p1b.판정(z(0, 2), 2000, p(0.3), 6)), "설정 다르면 key 다름");
        return 표("결과", a.get(0), "기각", b, "실제계산", p1.계산횟수);
    }

    static Map<String, Object> 시연13() {
        완화판정기 살림 = new 완화판정기(3);
        결과 r = 살림.판정(z(0, 2), 10, p(1.0), 10);
        확인(살림.마지막경로.equals(List.of("10→5", "5→2", "2→1")), "완화경로");
        근사(값(r), V3_완화, 허용오차, "v3 완화값");
        결과 못살림 = new 완화판정기(1).판정(z(0, 2), 10, p(1.0), 10);
        확인(못살림.equals(new 기각됨("판정예외.기각.서로소아님.완화기각", 5, 10)), "한도초과 " + 못살림);
        확인(살림.판정(z(0, 2), 10, p(1.0), 10).equals(r), "재사용해도 같은 결과");
        return 표("완화경로", 살림.마지막경로, "값", r, "한도초과", 못살림);
    }

    static Map<String, Object> 시연14() {
        녹화판정기 원본 = new 녹화판정기(1024);
        원본.판정(z(0, 2), 2000, p(0.3), 6);
        List<Object> 거친 = 재생(원본.녹화.녹화(), new 판정틀()), 고운 = 재생(원본.녹화.녹화(), new 판정틀().차수(3));
        확인(!거친.get(0).equals(고운.get(0)) && ((분포) 거친.get(1)).같은값((분포) 고운.get(1)), "배율만 다르고 분포는 같다");
        녹화판정기 작은 = new 녹화판정기(2);
        for (int i = 0; i < 10; i++) 작은.판정(z(0, 2), 100, p(0.3), 7);
        확인(작은.녹화.녹화().size() == 2, "메모리 상한");
        return 표("명령", 원본.녹화.녹화().stream().map(x -> x.t().getClass().getSimpleName()).toList());
    }

    static Map<String, Object> 시연15() {
        식 조건 = new 서로소식(6).그리고(new 짝수식().아님()).그리고(new 이상식(2));
        boolean[] m = 조건.해석(12);
        List<Integer> 허용목록 = IntStream.rangeClosed(0, 12).filter(i -> m[i]).boxed().toList();
        확인(허용목록.equals(List.of(5, 7, 11)), "허용 " + 허용목록);
        double r = 값(new 조건판정기(조건).판정(z(0, 2), 2000, p(0.3), 0));
        근사(r, V3_기본, 허용오차, "v3 인터프리터");
        return 표("허용(0~12)", 허용목록, "결과", r);
    }

    static Map<String, Object> 시연16() {
        확률훑기 훑기 = new 확률훑기(new 판정틀(), List.of(0.1, 0.3, 0.5, 0.7, 0.9));
        Iterator<Map.Entry<Double, 결과>> it = 훑기.iterator();
        List<Map.Entry<Double, 결과>> 앞둘 = List.of(it.next(), it.next());
        확인(훑기.계산수 == 2, "지연");
        List<Map.Entry<Double, 결과>> 전체 = new ArrayList<>();
        for (Map.Entry<Double, 결과> e : 훑기) 전체.add(e);
        확인(전체.size() == 5 && 전체.subList(0, 2).equals(앞둘), "관용구");
        return 표("훑기", 전체);
    }

    static Map<String, Object> 시연17() {
        판정위원회 위원회 = new 판정위원회(1e-6);
        for (int 차수 : new int[] {2, 3, 4}) 위원회.등록("파데" + 차수, new 판정틀().차수(차수)).판정(z(0, 2), 2000, p(0.3), 6);
        확인(위원회.합의(), "합의");
        return 표("보고", Map.copyOf(위원회.보고));
    }

    static Map<String, Object> 시연18() {
        판정틀 d = new 판정틀();
        double 전 = 값(d.판정(z(0, 2), 300, p(0.3), 6));
        스냅샷 s = 메멘토저장(d);
        d.h(5e-3).차수(1).전략(기본분포.이질분포);
        d.구독(v -> {});
        double 실험 = 값(d.판정(z(0, 2), 300, 이질.반복(0.3, 300), 6));
        메멘토복원(d, s);
        double 후 = 값(d.판정(z(0, 2), 300, p(0.3), 6));
        확인(전 == 후 && 실험 != 전 && d.구독자수() == 0, "메멘토");
        return 표("전", 전, "실험", 실험, "복원후", 후);
    }

    static Map<String, Object> 시연19() {
        List<Double> 기록 = new ArrayList<>();
        구독자 기록자 = 기록::add;
        통계구독자 통계 = new 통계구독자();
        판정틀 d = new 판정틀().구독(기록자).구독(통계);
        for (double q : new double[] {0.2, 0.4, 0.6}) d.판정(z(0, 2), 1000, p(q), 7);
        d.해지(기록자);
        d.판정(z(0, 2), 1000, p(0.8), 7);
        d.판정(z(0, 2), 10, p(1.0), 10);
        확인(기록.size() == 3 && 통계.개수 == 4, "옵저버");
        return 표("기록", 기록, "평균", 통계.합 / 통계.개수);
    }

    static Map<String, Object> 시연20() {
        적응판정기 d = new 적응판정기();
        for (double q : new double[] {0.30, 0.31, 0.60, 0.605, 0.606}) d.판정(z(0, 2), 2000, p(q), 7);
        확인(d.이력.equals(List.of("탐색", "탐색", "탐색", "정밀", "정밀")) && d.상태() == 적응상태.탐색, "상태 " + d.이력);
        return 표("상태이력", d.이력);
    }

    static Map<String, Object> 시연21() {
        Map<String, Object> r = new LinkedHashMap<>();
        Map<String, 집계전략> 전략들 = new LinkedHashMap<>();
        전략들.put("기댓값", 기댓값);
        전략들.put("최빈", 최빈);
        전략들.put("최악", 최악);
        전략들.forEach((이름, s) -> r.put(이름, 값(new 전략판정기(s).판정(z(0, 2), 2000, p(0.3), 6))));
        double 기 = (double) r.get("기댓값"), 빈 = (double) r.get("최빈"), 악 = (double) r.get("최악");
        확인(악 <= 기 && 악 <= 빈, "최악이 가장 작다");
        근사(기, V3_기본, 허용오차, "v3 기댓값");
        근사(빈, V3_최빈, 허용오차, "v3 최빈");
        근사(악, V3_최악, 허용오차, "v3 최악");
        return r;
    }

    static Map<String, Object> 시연22() {
        double a = 값(new 판정틀().판정(z(0, 2), 2000, p(0.3), 6));
        double b = 값(new 소수길이판정기().판정(z(0, 2), 2000, p(0.3), 6));
        double c = 값(new 분산판정기().판정(z(0, 2), 2000, p(0.3), 6));
        확인(a != b && c >= 0, "템플릿");
        근사(b, V3_소수길이, 허용오차, "v3 소수길이");
        근사(c, V3_분산, 1e-12, "v3 분산");
        return 표("기본", a, "소수길이", b, "분산", c);
    }

    static Map<String, Object> 시연23() {
        녹화판정기 d = new 녹화판정기(1024);
        d.판정(z(0, 2), 2000, p(0.3), 6);
        List<Map.Entry<Class<? extends 판정예외>, List<Object>>> 녹화 = new ArrayList<>();
        for (녹화항목 r : d.녹화.녹화()) 녹화.add(Map.entry(r.t().getClass(), r.값()));
        녹화.add(Map.entry(서로소아님.class, List.of(6, 10)));
        List<Object> 비용 = 녹화.stream().map(e -> 받기(e.getKey(), new 비용추정(), e.getValue())).toList();
        List<Object> 문장 = 녹화.stream().map(e -> 받기(e.getKey(), new 설명(), e.getValue())).toList();
        확인(비용.equals(List.of(1, 2000, 1, 0)) && 문장.get(문장.size() - 1).equals("서로소아님"), "비지터 " + 비용);
        return 표("비용", 비용, "설명", 문장);
    }

    static Object[] 생산소비돌리기(int 간격) {
        생산소비환경 환 = new 생산소비환경(2);
        List<Double> 확률들 = IntStream.rangeClosed(1, 8).mapToObj(k -> 0.1 * k).toList();
        스케줄결과 r = 스케줄(List.<작업<생산소비환경>>of(new 소비자(), new 생산자(확률들)), 점화식차례(2, 간격), 환, 상한.최대단계);
        return new Object[] {환, r};
    }

    static Map<String, Object> 시연24() {
        Object[] a = 생산소비돌리기(4), b = 생산소비돌리기(4);
        생산소비환경 ea = (생산소비환경) a[0], eb = (생산소비환경) b[0];
        확인(ea.기록.equals(eb.기록) && ea.결과들.equals(eb.결과들) && ea.결과들.size() == 8, "재현");
        스케줄결과 r = (스케줄결과) a[1];
        return 표("순서", ea.기록, "단계", r.단계수(), "대기", r.대기수());
    }

    static Object[] 액터돌리기() {
        액터환경 환 = new 액터환경();
        액터 a = new 액터("판정1", 환), b = new 액터("판정2", 환), 집계 = new 액터("집계", 환);
        double[] 확률들 = {0.2, 0.4, 0.6, 0.8};
        for (int i = 0; i < 확률들.length; i++) 집계.보내기(i % 2 == 0 ? a : b, 판정요청.유일, 확률들[i], 집계);
        스케줄(List.of(a, b, 집계), 점화식차례(3, 2), 환, 상한.최대단계);
        return new Object[] {환, 집계.모음};
    }

    @SuppressWarnings("unchecked")
    static Map<String, Object> 시연25() {
        Object[] x = 액터돌리기(), y = 액터돌리기();
        액터환경 ex = (액터환경) x[0], ey = (액터환경) y[0];
        Map<Double, 결과> mx = (Map<Double, 결과>) x[1], my = (Map<Double, 결과>) y[1];
        확인(ex.기록.equals(ey.기록) && mx.equals(my) && mx.size() == 4, "액터 재현");
        return 표("순서", ex.기록, "모음", mx);
    }

    static 풀환경 풀돌리기(int K, List<일> 일들) {
        풀환경 환 = new 풀환경();
        for (int i = 0; i < 일들.size(); i++) 환.대기열.addLast(Map.entry(i, 일들.get(i)));
        List<풀작업자> 작업자들 = IntStream.range(0, K).mapToObj(i -> new 풀작업자("W" + i)).toList();
        스케줄(작업자들, 점화식차례(K), 환, 상한.최대단계);
        return 환;
    }

    static Map<String, Object> 시연26() {
        List<일> 일들 = IntStream.rangeClosed(1, 12).mapToObj(i -> new 일(z(0, 2), 400, p(0.05 * i), 7)).toList();
        풀환경 환 = 풀돌리기(3, 일들);
        Map<Integer, 결과> 순차 = new TreeMap<>();
        for (int i = 0; i < 일들.size(); i++) 순차.put(i, new 판정틀().판정(일들.get(i).연산자(), 일들.get(i).횟수(), 일들.get(i).확률(), 일들.get(i).기준()));
        확인(환.결과들.equals(순차) && 풀돌리기(3, 일들).담당.equals(환.담당), "작업자풀");
        return 표("담당", 환.담당);
    }

    static 리액터 리액터돌리기(List<사건항목> 로그) {
        리액터 r = new 리액터(로그);
        스케줄(List.of(r), 점화식차례(1), null, 상한.최대단계);
        return r;
    }

    static Map<String, Object> 시연27() {
        List<사건항목> 로그 = List.of(new 사건항목(0, 판정사건.유일, List.of(0.3)), new 사건항목(3, 판정사건.유일, List.of(0.5)),
                new 사건항목(3, 기준변경사건.유일, List.of(4)), new 사건항목(7, 판정사건.유일, List.of(0.5)));
        리액터 a = 리액터돌리기(로그), b = 리액터돌리기(로그);
        확인(a.처리기록.equals(b.처리기록) && a.결과들.equals(b.결과들) && !a.결과들.get(1).equals(a.결과들.get(2)), "리액터");
        return 표("처리", a.처리기록, "결과", a.결과들);
    }

    static final Map<String, Supplier<Map<String, Object>>> 패턴들 = new LinkedHashMap<>();

    static {
        패턴들.put("생성01_팩토리메서드", 판정보안::시연01);
        패턴들.put("생성02_추상팩토리", 판정보안::시연02);
        패턴들.put("생성03_빌더", 판정보안::시연03);
        패턴들.put("생성04_프로토타입", 판정보안::시연04);
        패턴들.put("생성05_싱글턴", 판정보안::시연05);
        패턴들.put("구조06_어댑터", 판정보안::시연06);
        패턴들.put("구조07_브리지", 판정보안::시연07);
        패턴들.put("구조08_컴포지트", 판정보안::시연08);
        패턴들.put("구조09_데코레이터", 판정보안::시연09);
        패턴들.put("구조10_퍼사드", 판정보안::시연10);
        패턴들.put("구조11_플라이웨이트", 판정보안::시연11);
        패턴들.put("구조12_프록시", 판정보안::시연12);
        패턴들.put("행동13_책임연쇄", 판정보안::시연13);
        패턴들.put("행동14_커맨드", 판정보안::시연14);
        패턴들.put("행동15_인터프리터", 판정보안::시연15);
        패턴들.put("행동16_이터레이터", 판정보안::시연16);
        패턴들.put("행동17_중재자", 판정보안::시연17);
        패턴들.put("행동18_메멘토", 판정보안::시연18);
        패턴들.put("행동19_옵저버", 판정보안::시연19);
        패턴들.put("행동20_상태", 판정보안::시연20);
        패턴들.put("행동21_전략", 판정보안::시연21);
        패턴들.put("행동22_템플릿메서드", 판정보안::시연22);
        패턴들.put("행동23_비지터", 판정보안::시연23);
        패턴들.put("동시성24_생산자소비자", 판정보안::시연24);
        패턴들.put("동시성25_액터", 판정보안::시연25);
        패턴들.put("동시성26_작업자풀", 판정보안::시연26);
        패턴들.put("동시성27_리액터", 판정보안::시연27);
    }

    // ── v3 위험변수 → 대응 확인 ──
    static final Set<String> 공개구역 = Set.of("입력", "필드", "자원", "수치", "스케줄", "조합", "내부");

    static String 거부구역(결과 r) {
        if (r instanceof 거부 g) return g.구역();
        throw new AssertionError("거부 아님: " + r);
    }

    static String 던짐(Runnable f, Class<? extends 판정예외> 기대) {
        try {
            f.run();
        } catch (판정예외 e) {
            if (기대.isInstance(e)) return "거부(" + e.getClass().getSimpleName() + ")";
            throw new AssertionError("다른 위험: " + e.getClass().getSimpleName());
        }
        throw new AssertionError("거부되지 않음");
    }

    static Map<String, Supplier<String>> 위험대응() {
        Map<String, Supplier<String>> m = new LinkedHashMap<>();
        m.put("입력.연산자_증가극점", () -> "거부(" + 거부구역(new 판정틀().판정(z(500, 0), 20000, p(0.3), 7)) + ")");
        m.put("입력.연산자_nan", () -> "거부(" + 거부구역(new 판정틀().판정(z(Double.NaN, 0), 100, p(0.3), 7)) + ")");
        m.put("입력.연산자_파데분모근", () -> "거부(" + 거부구역(new 판정틀().판정(z(3000, 1732.0508075688772), 100, p(0.3), 7)) + ")");
        m.put("입력.연산자_null·모르는형식", () -> 거부구역(new 판정틀().판정(null, 100, p(0.3), 7)) + "/" + 거부구역(new 판정틀().판정(합성.of(new 가지(1, z(0, 2))), 100, p(0.3), 7)));
        m.put("입력.횟수_음수", () -> "거부(" + 거부구역(new 판정틀().판정(z(0, 2), -5, p(0.3), 7)) + ")");
        m.put("자원.횟수_거대", () -> "거부(" + 거부구역(new 판정틀().판정(z(0, 2), 10_000_000, p(0.3), 7)) + ")");
        m.put("입력.확률_음수", () -> "거부(" + 거부구역(new 판정틀().판정(z(0, 2), 100, p(-0.2), 7)) + ")");
        m.put("입력.확률_nan", () -> "거부(" + 거부구역(new 판정틀().판정(z(0, 2), 100, p(Double.NaN), 7)) + ")");
        m.put("입력.확률_1초과", () -> "거부(" + 거부구역(new 판정틀().판정(z(0, 2), 100, p(1.5), 7)) + ")");
        m.put("입력.확률_길이불일치", () -> "거부(" + 거부구역(new 판정틀().전략(기본분포.이질분포).판정(z(0, 2), 10, 이질.반복(0.3, 5), 7)) + ")");
        m.put("입력.확률_tuple_기본전략", () -> "거부(" + 거부구역(new 판정틀().판정(z(0, 2), 10, 이질.반복(0.3, 10), 7)) + ")");
        m.put("입력.기준_영", () -> "거부(" + 거부구역(new 판정틀().판정(z(0, 2), 100, p(0.3), 0)) + ")");
        m.put("입력.기준_음수", () -> "거부(" + 거부구역(new 판정틀().판정(z(0, 2), 100, p(0.3), -6)) + ")");
        m.put("필드.차수_영", () -> 던짐(() -> new 판정틀().차수(0), 설정위험.class));
        m.put("필드.차수_음수", () -> 던짐(() -> new 판정틀().차수(-1), 설정위험.class));
        m.put("필드.차수_200", () -> 던짐(() -> new 판정틀().차수(200), 설정위험.class));
        m.put("필드.h_영", () -> 던짐(() -> new 판정틀().h(0), 설정위험.class));
        m.put("필드.h_음수", () -> 던짐(() -> new 판정틀().h(-1e-3), 설정위험.class));
        m.put("필드.분포전략_None", () -> 던짐(() -> new 판정틀().전략(null), 설정위험.class));
        m.put("필드.구독자_판정예외", () -> {
            기록소 r = new 기록소();
            double v = 값(new 판정틀(r).구독(x -> { throw new 서로소아님(1, 1); }).판정(z(0, 2), 2000, p(0.3), 6));
            근사(v, V3_기본, 허용오차, "격리된 값");
            확인(r.스냅샷().containsKey("판정예외.위험.필드위험.구독자위험"), "구독자위험 기록");
            return "격리(값 유지, 구독자위험 기록)";
        });
        m.put("필드.구독자_일반예외", () -> {
            double v = 값(new 판정틀().구독(x -> { throw new IllegalStateException(); }).판정(z(0, 2), 2000, p(0.3), 6));
            근사(v, V3_기본, 허용오차, "격리된 값");
            return "격리(값 유지)";
        });
        m.put("필드.허용훅_길이불일치", () -> "거부(" + 거부구역(new 판정틀() {
            @Override protected boolean[] 허용(int n, int 기준) { return new boolean[3]; }
        }.판정(z(0, 2), 100, p(0.3), 7)) + ")");
        m.put("필드.허용훅_제자리수정", () -> {
            new 판정틀() {
                @Override protected boolean[] 허용(int n, int 기준) {
                    boolean[] m2 = super.허용(n, 기준);
                    Arrays.fill(m2, false);
                    return m2;
                }
            }.판정(z(0, 2), 2000, p(0.3), 6);
            근사(값(new 판정틀().판정(z(0, 2), 2000, p(0.3), 6)), V3_기본, 허용오차, "캐시 오염 없음");
            return "캐시 안전(복사본)";
        });
        m.put("자원.파데캐시_무한", () -> {
            판정틀 d = new 판정틀();
            for (int i = 0; i < 5000; i++) d.판정(z(0, 1 + i * 1e-3), 4, p(0.3), 1);
            확인(캐시.파데.크기() <= 4096, "상한");
            return "상한 " + 캐시.파데.크기() + "/4096";
        });
        m.put("자원.기각_해시불일치", () -> {
            확인(new HashSet<>(List.of(new 서로소아님(6, 10), new 서로소아님(6, 10))).size() == 1, "해시");
            return "equals·hashCode 일치";
        });
        m.put("조합.상태_프로토타입", () -> 던짐(() -> new 적응판정기().복제(), 설정위험.class));
        m.put("조합.상태_메멘토", () -> 던짐(() -> 메멘토복원(new 적응판정기(), new 스냅샷(1e-3, 2, 기본분포.점화식, 1)), 설정위험.class));
        m.put("조합.데코레이터_프로토타입", () -> { 시연04(); return "복제는 통로를 복사하지 않음"; });
        m.put("조합.프록시_설정무시", () -> { 시연12(); return "key 에 설정 지문"; });
        m.put("조합.책임연쇄_재사용", () -> { 시연13(); return "횟수는 호출 문맥에"; });
        m.put("조합.싱글턴_브리지", () -> { 시연05(); return "key 에 전략 이름"; });
        m.put("스케줄.한단계_None", () -> 던짐(() -> 스케줄(List.<작업<Object>>of(e -> null), 점화식차례(1), null, 100), 설정위험.class));
        m.put("스케줄.최대단계_도달", () -> 던짐(() -> 스케줄(List.<작업<Object>>of(e -> 단계.진행), 점화식차례(1), null, 100), 최대단계도달.class));
        m.put("스케줄.리액터_비정렬", () -> 던짐(() -> new 리액터(List.of(new 사건항목(5, 판정사건.유일, List.of(0.3)), new 사건항목(1, 판정사건.유일, List.of(0.3)))), 사건순서위험.class));
        m.put("스케줄.작업수_영", () -> 던짐(() -> 점화식차례(0), 설정위험.class));
        m.put("스케줄.우편함_초과", () -> 던짐(() -> {
            액터환경 환 = new 액터환경();
            액터 a = new 액터("a", 환), b = new 액터("b", 환);
            for (int i = 0; i <= 상한.우편함; i++) a.보내기(b, 결과보고.유일, 0.1 * i, new 통과(0));
        }, 우편함초과.class));
        m.put("스케줄.리액터_사건값", () -> 던짐(() -> 리액터돌리기(List.of(new 사건항목(0, 기준변경사건.유일, List.of(0)))), 설정위험.class));
        m.put("자원.합성_깊이폭탄", () -> {
            연산자식 e = z(0, 2);
            for (int i = 0; i < 1000; i++) e = 합성.of(new 가지(1, e));
            return "거부(" + 거부구역(new 합성판정기().판정(e, 100, p(0.3), 7)) + ")";
        });
        m.put("자원.합성_폭폭탄", () -> {
            연산자식 e = z(0, 2);
            for (int i = 0; i < 30; i++) e = 합성.of(new 가지(0.5, e), new 가지(0.5, e));   // 잎 2³⁰개
            return "거부(" + 거부구역(new 합성판정기().판정(e, 100, p(0.3), 7)) + ")";
        });
        m.put("자원.인터프리터_깊이", () -> 던짐(() -> {
            식 e = new 짝수식();
            for (int i = 0; i < 100; i++) e = e.아님();
        }, 상한초과.class));
        m.put("자원.녹화_상한", () -> {
            녹화판정기 d = new 녹화판정기(8);
            for (int i = 0; i < 100; i++) d.판정(z(0, 2), 10, p(0.3), 7);
            확인(d.녹화.녹화().size() == 8, "녹화");
            return "상한 8";
        });
        m.put("자원.구독자_상한", () -> 던짐(() -> {
            판정틀 d = new 판정틀();
            for (int i = 0; i <= 상한.구독자; i++) d.구독(x -> {});
        }, 설정위험.class));
        m.put("동적.재생_위조", () -> 던짐(() -> 재생(List.of(new 녹화항목(점화식요청.유일, List.of("악성"))), new 판정틀()), 연산자위험.class));
        m.put("동적.액터_메시지위조", () -> 던짐(() -> 판정요청.유일.처리(new 액터("a", new 액터환경()), List.of("x", "y")), 설정위험.class));
        return m;
    }

    // ── 퍼징: 모든 조합 × 적대적 입력 ──
    record 입력(String 이름, 연산자식 e, int n, 확률 q, int k) {}

    static List<입력> 적대입력() {
        연산자식 깊은 = z(0, 2);
        for (int i = 0; i < 200; i++) 깊은 = 합성.of(new 가지(1, 깊은));
        return List.of(
                new 입력("정상", z(0, 2), 200, p(0.3), 6), new 입력("정상_감쇠", z(-0.5, 0), 200, p(0.5), 7),
                new 입력("정상_목록", new 극점목록(List.of(new 복소(0, 2), new 복소(-0.5, 0))), 200, p(0.3), 6),
                new 입력("기각", z(0, 2), 10, p(1.0), 10), new 입력("확정", z(0, 2), 10, new 확정(), 3),
                new 입력("null연산자", null, 100, p(0.3), 6), new 입력("빈목록", new 극점목록(List.of()), 100, p(0.3), 6),
                new 입력("nan극점", z(Double.NaN, 1), 100, p(0.3), 6), new 입력("inf극점", z(Double.POSITIVE_INFINITY, 0), 100, p(0.3), 6),
                new 입력("증가극점", z(500, 0), 20000, p(0.3), 7), new 입력("파데분모근", z(3000, 1732.0508075688772), 100, p(0.3), 7),
                new 입력("깊은합성", 깊은, 100, p(0.3), 6),
                new 입력("횟수음수", z(0, 2), -5, p(0.3), 6), new 입력("횟수최소", z(0, 2), Integer.MIN_VALUE, p(0.3), 6),
                new 입력("횟수최대", z(0, 2), Integer.MAX_VALUE, p(0.3), 6), new 입력("횟수0", z(0, 2), 0, p(0.3), 6),
                new 입력("확률nan", z(0, 2), 100, p(Double.NaN), 6), new 입력("확률음수", z(0, 2), 100, p(-0.2), 6),
                new 입력("확률초과", z(0, 2), 100, p(1.5), 6), new 입력("확률null", z(0, 2), 100, null, 6),
                new 입력("확률0", z(0, 2), 100, p(0.0), 6), new 입력("확률거의1", z(0, 2), 100, p(1 - 1e-12), 6),
                new 입력("이질길이", z(0, 2), 100, 이질.반복(0.3, 7), 6), new 입력("이질nan", z(0, 2), 3, new 이질(0.1, Double.NaN, 0.2), 6),
                new 입력("이질정상", z(0, 2), 50, 이질.등간격(0.1, 0.5, 50), 6),
                new 입력("기준음수", z(0, 2), 100, p(0.3), -1), new 입력("기준0", z(0, 2), 100, p(0.3), 0),
                new 입력("기준거대", z(0, 2), 100, p(0.3), Integer.MAX_VALUE));
    }

    static List<판정틀> 퍼징대상() {
        List<판정틀> out = new ArrayList<>();
        기능[] 모든 = 기능.values();
        for (int mask = 0; mask < (1 << 모든.length); mask++) {
            List<기능> fs = new ArrayList<>();
            for (int i = 0; i < 모든.length; i++) if ((mask & (1 << i)) != 0) fs.add(모든[i]);
            try {
                out.add(조합(fs.toArray(기능[]::new)));
            } catch (칸충돌 거부됨) {
                // 생성 시점 거부 (조합 검사에서 따로 센다)
            }
        }
        out.addAll(List.of(new 진동판정기(), new 감쇠판정기(), new 어댑터판정기(), new 합성판정기(), new 완화판정기(3),
                new 조건판정기(new 서로소식(6).그리고(new 짝수식().아님())), new 적응판정기(), new 전략판정기(최빈), new 전략판정기(최악),
                new 소수길이판정기(), new 분산판정기(), new 리액터판정기(), new 판정틀().전략(기본분포.이질분포), new 판정틀().전략(기본분포.순수),
                new 녹화판정기(16)));
        return out;
    }

    // ── 정적 검사: 제품 코드에서 주석·문자열을 걷어 내고 금지 패턴을 찾는다 ──
    static String 코드만(String src) {
        StringBuilder out = new StringBuilder();
        int i = 0, n = src.length();
        while (i < n) {
            char c = src.charAt(i);
            if (c == '/' && i + 1 < n && src.charAt(i + 1) == '/') {
                while (i < n && src.charAt(i) != '\n') i++;
            } else if (c == '/' && i + 1 < n && src.charAt(i + 1) == '*') {
                i += 2;
                while (i + 1 < n && !(src.charAt(i) == '*' && src.charAt(i + 1) == '/')) {
                    if (src.charAt(i) == '\n') out.append('\n');
                    i++;
                }
                i += 2;
            } else if (c == '"' || c == '\'') {
                out.append(c);
                i++;
                while (i < n && src.charAt(i) != c) {
                    if (src.charAt(i) == '\\') i++;
                    i++;
                }
                out.append(c);
                i++;
            } else {
                out.append(c);
                i++;
            }
        }
        return out.toString();
    }

    static final String 검사표지 = "═════ 검사 (테스트) ═════";

    static Map<String, String> 정적검사(Path 소스) throws IOException {
        Map<String, String> r = new LinkedHashMap<>();
        String 전체 = Files.readString(소스, StandardCharsets.UTF_8);
        int 끝 = 전체.indexOf("// ═════════════════════════════════════ 검사 (테스트)");
        확인(끝 > 0, "검사 표지");
        String 제품원문 = 전체.substring(0, 끝), 제품 = 코드만(제품원문);
        String[] 금지 = {"Runtime.getRuntime", "ProcessBuilder", "ScriptEngine", "ObjectInputStream", "readObject", "setAccessible",
                "sun.misc.Unsafe", "System.exit", "printStackTrace", "getMessage()", "Method.invoke", ".invoke(", "javax.script",
                "URLClassLoader", "defineClass", "catch (Exception", "catch (Throwable", "catch (Error"};
        List<String> 위반 = new ArrayList<>();
        for (String g : 금지) if (제품.contains(g)) 위반.add(g);
        Matcher fm = Pattern.compile("Class\\.forName\\(([^)]*)\\)").matcher(제품원문);
        while (fm.find()) if (!fm.group(1).equals("\"org.sqlite.JDBC\"")) 위반.add("Class.forName(" + fm.group(1) + ")");
        if (제품원문.toUpperCase().contains("\"SELECT") || 제품원문.toUpperCase().contains(" SELECT ")) 위반.add("조회 SQL");
        Matcher sm = Pattern.compile("prepareStatement\\(\"[^\"]*\"\\s*\\+\\s*([^+]+?)\\s*\\+").matcher(제품원문);
        while (sm.find()) if (!sm.group(1).trim().equals("t.name()")) 위반.add("SQL 결합: " + sm.group(1));
        확인(위반.isEmpty(), "금지 패턴 " + 위반);
        r.put("금지패턴", "위반 0 (" + 금지.length + "종 + Class.forName·SQL 규칙)");
        String[] 줄 = 제품.split("\n", -1);
        int tryN = 0;
        for (int i = 0; i < 줄.length; i++) {
            if (줄[i].matches(".*\\btry\\s*[({].*")) {
                tryN++;
                StringBuilder 잡는것 = new StringBuilder();
                for (int j = i; j < Math.min(줄.length, i + 25); j++) {
                    Matcher cm = Pattern.compile("catch \\(([^)]*?)\\s+\\S+\\)").matcher(줄[j]);
                    while (cm.find()) 잡는것.append(잡는것.isEmpty() ? "" : ", ").append(cm.group(1));
                    if (j > i && 줄[j].matches(".*\\btry\\s*[({].*")) break;
                }
                r.put("try.판정보안.java:" + (i + 1), "{\"잡는예외\": \"" + 잡는것 + "\"}");
            }
        }
        확인(tryN == 6, "try 문은 여섯 곳 (실제 " + tryN + ")");
        r.put("try개수", String.valueOf(tryN));
        return r;
    }

    // ── main ──
    public static void main(String[] args) throws Exception {
        Path 폴더 = Path.of(args.length > 0 ? args[0] : ".").toAbsolutePath().normalize();
        Files.createDirectories(폴더);
        Map<표, Map<String, String>> 결과표 = new EnumMap<>(표.class);
        for (표 t : 표.values()) 결과표.put(t, new TreeMap<>());
        List<String> 실패 = new ArrayList<>();

        // 1. 패턴 27개
        패턴들.forEach((이름, f) -> {
            try {
                결과표.get(표.패턴검증).put(이름, "통과 " + f.get());
            } catch (Throwable t) {
                실패.add("패턴 " + 이름 + ": " + t);
                결과표.get(표.패턴검증).put(이름, "실패 " + t);
            }
        });

        // 2. v3 위험변수 대응
        위험대응().forEach((이름, f) -> {
            try {
                결과표.get(표.위험대응).put(이름, f.get());
            } catch (Throwable t) {
                실패.add("위험 " + 이름 + ": " + t);
                결과표.get(표.위험대응).put(이름, "실패 " + t);
            }
        });

        Map<String, String> 보안 = 결과표.get(표.보안검증);

        // 3. 조합 충돌
        int 허용 = 0, 거부수 = 0;
        for (int mask = 0; mask < (1 << 기능.values().length); mask++) {
            List<기능> fs = new ArrayList<>();
            for (int i = 0; i < 기능.values().length; i++) if ((mask & (1 << i)) != 0) fs.add(기능.values()[i]);
            boolean 기대충돌 = fs.contains(기능.해석) && fs.contains(기능.소수);
            try {
                조합(fs.toArray(기능[]::new));
                if (기대충돌) 실패.add("충돌인데 허용: " + fs);
                허용++;
            } catch (칸충돌 e) {
                if (!기대충돌) 실패.add("충돌 아닌데 거부: " + fs);
                거부수++;
            }
        }
        보안.put("조합충돌", "{\"허용\": " + 허용 + ", \"생성시점거부\": " + 거부수 + "}");

        // 4. 퍼징 (병렬)
        long 효과전 = 효과.생성수.get();
        List<입력> 입력들 = 적대입력();
        List<판정틀> 대상 = 퍼징대상();
        List<String> 퍼징실패 = Collections.synchronizedList(new ArrayList<>());
        AtomicLong 호출 = new AtomicLong(), 통과수 = new AtomicLong(), 기각수 = new AtomicLong(), 거부총 = new AtomicLong();
        대상.parallelStream().forEach(d -> {
            for (입력 x : 입력들) {
                호출.incrementAndGet();
                try {
                    결과 r = d.판정(x.e(), x.n(), x.q(), x.k());
                    switch (r) {
                        case 통과 t -> { if (!Double.isFinite(t.값())) 퍼징실패.add("비유한 통과 " + x.이름()); 통과수.incrementAndGet(); }
                        case 기각됨 g -> 기각수.incrementAndGet();
                        case 거부 g -> { if (!공개구역.contains(g.구역())) 퍼징실패.add("구역 누출 " + g.구역()); 거부총.incrementAndGet(); }
                        case null -> 퍼징실패.add("null 결과 " + x.이름());
                    }
                } catch (Throwable t) {
                    퍼징실패.add(d.getClass().getSimpleName() + " ← " + x.이름() + ": " + t.getClass().getSimpleName());
                }
            }
        });
        if (!퍼징실패.isEmpty()) 실패.add("퍼징 " + 퍼징실패.subList(0, Math.min(5, 퍼징실패.size())));
        if (효과.생성수.get() != 효과전) 실패.add("퍼징 중 효과 인스턴스 생성");
        보안.put("퍼징", "{\"판정기\": " + 대상.size() + ", \"입력\": " + 입력들.size() + ", \"호출\": " + 호출 + ", \"통과\": " + 통과수
                + ", \"기각\": " + 기각수 + ", \"거부\": " + 거부총 + ", \"새어나옴\": " + 퍼징실패.size() + "}");
        보안.put("캐시상한", "{\"파데\": " + 캐시.파데.크기() + ", \"분포\": " + 캐시.분포들.크기() + ", \"분포바이트\": " + 캐시.분포들.총무게()
                + ", \"마스크\": " + 캐시.마스크.크기() + "}");

        // 5. 예외목록 (sealed 계층에서 자동 수집)
        Map<String, String> 예외 = 결과표.get(표.예외목록);
        for (Class<?> c : 모든예외()) {
            String 종류 = 효과.class.isAssignableFrom(c) ? "효과" : 기각.class.isAssignableFrom(c) ? "기각" : 위험.class.isAssignableFrom(c) ? "위험" : "기반";
            예외.put(판정예외.경로(c), "{\"종류\": \"" + 종류 + "\", \"처리기\": \"" + 판정예외.처리기.get(c) + "\", \"상속됨\": " + !판정예외.처리선언(c)
                    + ", \"재개\": " + 효과.class.isAssignableFrom(c) + ", \"닫힘\": " + (c.isSealed() || Modifier.isFinal(c.getModifiers())) + "}");
        }
        확인(모든예외().stream().allMatch(c -> c.isSealed() || Modifier.isFinal(c.getModifiers())), "열린 예외 타입 없음");
        보안.put("예외계층", "{\"타입\": " + 모든예외().size() + ", \"열린타입\": 0}");

        // 6. 기록소: 입력값 없음 · 권한 0600 · 실패해도 판정 계속
        try {
            Path 임시 = Files.createTempDirectory("판정보안");
            기록소 r = new 기록소();
            판정틀 d = new 판정틀(r);
            d.판정(z(1234.5678, Double.NaN), 100, p(0.3141), 6);              // 연산자위험
            d.판정(z(0, 2), 100, p(Double.NaN), 6);                              // 확률위험
            d.판정(z(0, 2), 10, p(1.0), 10);                                     // 정상 기각: 기록 대상 아님
            확인(r.비우기(new 파일저장소(임시)) == 2, "기록 두 종류 " + r.스냅샷());
            Path f = 임시.resolve("판정보안.판정기록.tsv");
            String 내용 = Files.readString(f);
            확인(!내용.contains("1234") && !내용.contains("0.3141") && !내용.contains("NaN"), "입력값 없음");
            if (FileSystems.getDefault().supportedFileAttributeViews().contains("posix"))
                확인(PosixFilePermissions.toString(Files.getPosixFilePermissions(f)).equals("rw-------"), "권한 0600");
            PrintStream 원래 = System.err;
            ByteArrayOutputStream 버퍼 = new ByteArrayOutputStream();
            System.setErr(new PrintStream(버퍼, true, StandardCharsets.UTF_8));
            int 쓴수;
            try {
                쓴수 = r.비우기(new 파일저장소(f));                                   // 파일을 폴더로 → 실패
            } finally {
                System.setErr(원래);
            }
            String 오류 = 버퍼.toString(StandardCharsets.UTF_8);
            확인(쓴수 == 0 && 오류.contains("[기록 실패]") && !오류.contains(임시.toString()), "실패 경로 비노출");
            확인(값(d.판정(z(0, 2), 2000, p(0.3), 6)) == 값(new 판정틀().판정(z(0, 2), 2000, p(0.3), 6)), "기록 실패 후에도 판정");
            보안.put("기록소", "{\"입력값노출\": 0, \"파일권한\": \"0600\", \"실패시\": \"판정 계속·경로 비노출\"}");
        } catch (Throwable t) {
            실패.add("기록소: " + t);
        }

        // 7. 정적 검사
        Path 소스 = Path.of("판정보안.java");
        if (Files.exists(소스)) {
            try {
                보안.putAll(정적검사(소스));
            } catch (Throwable t) {
                실패.add("정적: " + t);
            }
        } else 보안.put("정적검사", "건너뜀 (현재 폴더에 판정보안.java 없음)");

        보안.put("실패", String.valueOf(실패.size()));

        // 저장 (출력 전용)
        저장소 s = Sqlite저장소.가능() ? new Sqlite저장소(폴더.resolve("판정보안.db")) : new 파일저장소(폴더);
        for (표 t : List.of(표.예외목록, 표.패턴검증, 표.위험대응, 표.보안검증)) s.쓰기(t, 결과표.get(t));

        System.out.println("패턴     " + (27 - 실패.stream().filter(x -> x.startsWith("패턴")).count()) + "/27 통과 (v3 참값과 1e-9 안에서 일치)");
        System.out.println("위험대응 " + (결과표.get(표.위험대응).size() - 실패.stream().filter(x -> x.startsWith("위험")).count()) + "/" + 결과표.get(표.위험대응).size());
        System.out.println("조합     허용 " + 허용 + " · 생성 시점 거부 " + 거부수);
        System.out.println("퍼징     " + 보안.get("퍼징"));
        System.out.println("예외     " + 보안.get("예외계층"));
        System.out.println("정적     " + 보안.getOrDefault("금지패턴", 보안.get("정적검사")) + " · try " + 보안.getOrDefault("try개수", "-") + "곳");
        System.out.println("저장     " + (s instanceof Sqlite저장소 ? "판정보안.db" : "판정보안.<표>.tsv") + " → " + 폴더);
        if (!실패.isEmpty()) {
            System.out.println("\n실패 " + 실패.size() + "건");
            실패.forEach(x -> System.out.println("  " + x));
            throw new AssertionError("자체 검사 실패");
        }
        System.out.println("\n모두 통과");
    }
}
