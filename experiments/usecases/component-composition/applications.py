"""Build the static applications the case studies run, into one reportable base.

The case studies (docs/implementation.md, 2026-11-14) run nginx, redis, SQLite and
PostgreSQL inside the guest, driven by wrk, redis-benchmark and pgbench. The guest
has no dynamic loader contract of ours - tools/kvm_guest builds its initramfs from
/busybox plus the files a caller names - so every one of these must be a single
static binary, and the four servers plus three tools must be built once and kept
with the base rather than rebuilt per run.

Why static, concretely: the guest root is a cpio of the caller's own files, so
there is no /lib and no ld.so. A dynamically linked nginx appears on PATH and then
dies with "no such file or directory" for its interpreter, which reads like a
missing binary and wastes a boot.

Build is musl-gcc where the program accepts it (nginx, redis, sqlite, wrk) and gcc
-static for PostgreSQL, whose configure wants glibc's NSS. Each build records its
own log, version line and size; a failure is reported per program and does not stop
the others, so a partial base is still usable and the report says what is missing.

    applications.py --sources DIR --output DIR [--jobs N] [--only nginx,redis]

--sources holds the fetched tarballs (the operator keeps raw downloaded data); the
trees are extracted under --output/_build so nothing is fetched twice.
"""
import argparse
import json
import multiprocessing
from multiprocessing.pool import ThreadPool
import os
from pathlib import Path
import shutil
import subprocess
import threading
import sys

# Every body runs with cwd = the extracted tree, must leave its binary at $OUT/name,
# and may use $JOBS and $UAPI (see musl_includes below).
#
# musl-gcc compiles with -nostdinc, so it sees only its own headers: it has no
# linux/ or asm/ UAPI headers at all, and glibc's crypt.h pulls glibc's
# sys/cdefs.h. Adding glibc's arch include dir wholesale breaks musl (its
# sys/types.h then wants __time64_t), so the farm holds exactly the UAPI trees
# plus a crypt.h stub. nginx includes crypt.h unconditionally and only uses it
# for basic auth, which the stub satisfies.
#
# nginx validates --with-ld-opt and rejects a bare -static; -Wl,-static passes
# and, with -no-pie, produces a static executable. Its cc-opt -static alone
# does not reach the link line.
PROGRAMS = {
    'cyclictest': ('rt-tests.tar.gz', 'rt-tests-', r'''
make -j"$JOBS" cyclictest LDFLAGS=-static > make.log 2>&1
cp cyclictest "$OUT/cyclictest"
'''),
    'stress-ng': ('stress-ng.tar.gz', 'stress-ng-', r'''
make -j"$JOBS" STATIC=1 > make.log 2>&1
cp stress-ng "$OUT/stress-ng"
'''),
    'nginx': ('nginx.tar.gz', 'nginx-', r'''
./configure --with-cc=/usr/bin/musl-gcc --with-cc-opt="-isystem $UAPI" \
  --with-ld-opt='-Wl,-static -no-pie' \
  --without-http_rewrite_module --without-http_gzip_module \
  --prefix=/usr/local/nginx --with-http_stub_status_module > configure.log 2>&1 &&
make -j"$JOBS" > make.log 2>&1 && cp objs/nginx "$OUT/nginx"
'''),
    'redis-server': ('redis.tar.gz', 'redis-', r'''
make -j"$JOBS" MALLOC=libc CC=/usr/bin/musl-gcc \
  CFLAGS="-isystem $UAPI" LDFLAGS='-static -no-pie' \
  redis-server > make.log 2>&1 && cp src/redis-server "$OUT/redis-server"
'''),
    'redis-benchmark': ('redis.tar.gz', 'redis-', r'''
make -j"$JOBS" MALLOC=libc CC=/usr/bin/musl-gcc \
  CFLAGS="-isystem $UAPI" LDFLAGS='-static -no-pie' \
  redis-benchmark > make-bench.log 2>&1 && cp src/redis-benchmark "$OUT/redis-benchmark"
'''),
    'redis-cli': ('redis.tar.gz', 'redis-', r'''
make -j"$JOBS" MALLOC=libc CC=/usr/bin/musl-gcc \
  CFLAGS="-isystem $UAPI" LDFLAGS='-static -no-pie' \
  redis-cli > make-cli.log 2>&1 && cp src/redis-cli "$OUT/redis-cli"
'''),
    'sqlite3': ('sqlite.tar.gz', 'sqlite-autoconf-', r'''
./configure CC=/usr/bin/musl-gcc CFLAGS="-O2 -isystem $UAPI" \
  LDFLAGS='-static -no-pie' --disable-shared --enable-static > configure.log 2>&1 &&
# -all-static is libtool's spelling; handing it to the compiler breaks configure.
make -j"$JOBS" LDFLAGS='-all-static -no-pie' > make.log 2>&1 && cp sqlite3 "$OUT/sqlite3"
'''),
    # wrk bundles its own OpenSSL and LuaJIT and must build both; with musl-gcc
    # its OpenSSL pulls gcc's libgcc_eh.a, whose _Unwind_Find_FDE wants
    # _dl_find_object from the glibc loader, so wrk is built with gcc -static.
    # obj/lib must be named explicitly: overriding LDFLAGS drops wrk's own -L.
    'wrk': ('wrk.tar.gz', 'wrk-', r'''
make -j"$JOBS" CC=gcc LDFLAGS='-static -no-pie -Lobj/lib' > make.log 2>&1 &&
cp wrk "$OUT/wrk"
'''),
    # PostgreSQL wants glibc for NSS and locale, so gcc -static, no farm. Its
    # subdirectory makefiles need src/common, src/port and src/timezone built
    # first (and generated-headers for the backend), and with -static in LDFLAGS
    # the shared-library links fail; none of them is needed, so the client tools
    # are built with -o submake-libpq against the libpq.a that does build.
    'postgres': ('pg.tar.bz2', 'postgresql-', r'''
./configure --without-readline --without-zlib --without-icu --without-perl \
  --without-python CFLAGS='-O2' LDFLAGS='-static -no-pie' > configure.log 2>&1 &&
make -j"$JOBS" -C src/common > make-common.log 2>&1 &&
make -j"$JOBS" -C src/port > make-port.log 2>&1 &&
make -j"$JOBS" -C src/timezone > make-timezone.log 2>&1 &&
# Generated headers once, serially: PostgreSQL's several header-generating
# submake paths race under -j and one loses with
# "ln ... errcodes.h: File exists" (job 844). Body compilation stays parallel.
make -j1 -C src/backend generated-headers > make-headers.log 2>&1 &&
make -j"$JOBS" -C src/backend > make-backend.log 2>&1 &&
make -j"$JOBS" -C src/interfaces/libpq libpq.a > make-libpq.log 2>&1 &&
make -o submake-libpq -j"$JOBS" -C src/bin/pgbench > make-pgbench.log 2>&1 &&
make -o submake-libpq -j"$JOBS" -C src/bin/initdb > make-initdb.log 2>&1 &&
make -o submake-libpq -j"$JOBS" -C src/bin/pg_ctl > make-pgctl.log 2>&1 &&
cp src/backend/postgres "$OUT/postgres" &&
cp src/bin/pgbench/pgbench "$OUT/pgbench" &&
cp src/bin/initdb/initdb "$OUT/initdb" &&
cp src/bin/pg_ctl/pg_ctl "$OUT/pg_ctl" &&
# initdb -L reads postgres.bki, system_views.sql and friends; PostgreSQL's own
# install targets are the only thing that assemble that share directory, and
# the backend's alone is not enough: initdb also runs snowball_create.sql and
# CREATE EXTENSION plpgsql, so the snowball and pl subtrees install their own
# SQL and control files (measured on job 846's base, where initdb stopped at
# "could not open file .../snowball_create.sql").
make -C src/backend DESTDIR="$PWD/stage" install > make-install.log 2>&1 &&
make -C src/backend/snowball DESTDIR="$PWD/stage" install-script >> make-install.log 2>&1 &&
# src/pl and the snowball libraries link shared objects, which a static build
# has none of; their SQL and control files are plain data, so they are the
# install's own copy. Measured: plain `install` in either subtree fails at
# ld with undefined references / "file not recognized".
mkdir -p stage/usr/local/pgsql/share/extension &&
cp src/pl/plpgsql/src/plpgsql.control src/pl/plpgsql/src/plpgsql--1.0.sql \
   stage/usr/local/pgsql/share/extension/ &&
cp -R stage/usr/local/pgsql/share "$OUT/pg-share"
'''),
    'ycsb': ('ycsb-cpp-6c94fdb5.tar.gz', 'YCSB-cpp-', r"""
assets=$(dirname "$OUT")
leveldb="$OUT/_build/leveldb-1.23"
if [ ! -f "$leveldb/CMakeLists.txt" ]; then tar -xzf "$assets/leveldb-1.23.tar.gz" -C "$OUT/_build"; fi
if [ ! -f HdrHistogram_c/CMakeLists.txt ]; then
 mkdir -p HdrHistogram_c
 tar -xzf "$assets/hdrhistogram-c-733b470e.tar.gz" --strip-components=1 -C HdrHistogram_c
fi
cmake -S "$leveldb" -B "$leveldb/build" -DCMAKE_BUILD_TYPE=Release -DBUILD_SHARED_LIBS=OFF -DLEVELDB_BUILD_TESTS=OFF -DLEVELDB_BUILD_BENCHMARKS=OFF -DHAVE_SNAPPY=OFF -DHAVE_TCMALLOC=OFF > leveldb-configure.log 2>&1
cmake --build "$leveldb/build" -j"$JOBS" > leveldb-build.log 2>&1
cmake -S HdrHistogram_c -B HdrHistogram_c -DCMAKE_BUILD_TYPE=Release -DHDR_HISTOGRAM_BUILD_PROGRAMS=OFF -DHDR_HISTOGRAM_BUILD_SHARED=OFF > hdr-configure.log 2>&1
cmake --build HdrHistogram_c -j"$JOBS" --target hdr_histogram_static > hdr-build.log 2>&1
make -j"$JOBS" BIND_LEVELDB=1 EXTRA_CXXFLAGS="-I$leveldb/include" EXTRA_LDFLAGS="-static -no-pie -L$leveldb/build -lz -ldl -lm" > make.log 2>&1
cp ycsb "$OUT/ycsb"
g++ -O2 -std=c++17 -static -no-pie -pthread -I"$leveldb/include" /workspaces/repository/experiments/usecases/uc1-specialized/leveldb_integrity.cc "$leveldb/build/libleveldb.a" -o "$OUT/leveldb-integrity"
"""),
    'memtier_benchmark': ('memtier-2.6.1.tar.gz', 'memtier_benchmark-', r"""
assets=$(dirname "$OUT")
event_source="$OUT/_build/libevent-2.1.12-stable"
event_prefix="$event_source/install"
if [ ! -f "$event_source/CMakeLists.txt" ]; then tar -xzf "$assets/libevent-2.1.12-stable.tar.gz" -C "$OUT/_build"; fi
cmake -S "$event_source" -B "$event_source/build" -DCMAKE_BUILD_TYPE=Release -DEVENT__LIBRARY_TYPE=STATIC -DEVENT__DISABLE_OPENSSL=ON -DEVENT__DISABLE_BENCHMARK=ON -DEVENT__DISABLE_TESTS=ON -DEVENT__DISABLE_REGRESS=ON -DEVENT__DISABLE_SAMPLES=ON -DCMAKE_INSTALL_PREFIX="$event_prefix" > event-configure.log 2>&1
cmake --build "$event_source/build" -j"$JOBS" > event-build.log 2>&1
cmake --install "$event_source/build" > event-install.log 2>&1
autoreconf -ivf > autoreconf.log 2>&1
PKG_CONFIG_PATH="$event_prefix/lib/pkgconfig" ./configure --disable-tls CPPFLAGS="-I$event_prefix/include" LDFLAGS="-static -no-pie -L$event_prefix/lib" > configure.log 2>&1
make -j"$JOBS" > make.log 2>&1
cp memtier_benchmark "$OUT/memtier_benchmark"
"""),
}

CRYPT_STUB = '''#ifndef _CRYPT_H
#define _CRYPT_H
#ifdef __cplusplus
extern "C" {
#endif
struct crypt_data { int initialized; char __buf[256]; };
char *crypt(const char *key, const char *salt);
char *crypt_r(const char *key, const char *salt, struct crypt_data *data);
void encrypt(char block[64], int edflag);
void setkey(const char *key);
#ifdef __cplusplus
}
#endif
#endif
'''


def musl_includes(root):
    """The UAPI trees musl lacks, plus a crypt.h stub, as one include root.

    Symlinks, not copies: /usr/include/linux is large and no build writes here."""
    for name, source in (('linux', '/usr/include/linux'),
                         ('asm', '/usr/include/x86_64-linux-gnu/asm'),
                         ('asm-generic', '/usr/include/asm-generic')):
        directory = root/name
        directory.mkdir(parents=True, exist_ok=True)
        for header in Path(source).iterdir():
            target = directory/header.name
            try:
                target.symlink_to(header)
            except FileExistsError:
                pass  # another thread made it; the same header either way
    (root/'crypt.h').write_text(CRYPT_STUB)
    return root


_extract_locks = {}
_extract_guard = threading.Lock()


def _lock_for(tarball):
    with _extract_guard:
        return _extract_locks.setdefault(str(tarball), threading.Lock())


def extract(tarball, prefix, build):
    """Extract once per tarball, whatever the number of threads.

    Two programs can share a tarball (redis-server and redis-benchmark), and two
    different tarballs unpack into the same directory, so an unsynchronised
    extract lets one thread return a directory another thread is still filling
    (2026-11-14: the redis tree disappeared under its own build)."""
    with _lock_for(tarball):
        matches = sorted(p for p in build.iterdir() if p.is_dir() and p.name.startswith(prefix))
        if matches:
            return matches[0]
        flags = ['-xjf', str(tarball)] if str(tarball).endswith('.bz2') else ['-xzf', str(tarball)]
        subprocess.run(['tar', *flags, '-C', str(build)], check=True,
                       stdout=subprocess.DEVNULL, stderr=subprocess.STDOUT)
        matches = sorted(p for p in build.iterdir() if p.is_dir() and p.name.startswith(prefix))
        if not matches:
            raise RuntimeError('%s: no %s* directory after extract' % (tarball, prefix))
        return matches[0]


def build_one(name, sources, output, jobs):
    tarball_name, prefix, body = PROGRAMS[name]
    tarball = sources/tarball_name
    if not tarball.is_file():
        return name, dict(ok=False, reason='missing source %s' % tarball)
    output.mkdir(parents=True, exist_ok=True)
    build = output/'_build'
    build.mkdir(exist_ok=True)
    try:
        tree = extract(tarball, prefix, build)
    except (RuntimeError, subprocess.CalledProcessError) as error:
        return name, dict(ok=False, reason='extract: %s' % error)
    # The build may share its tree with another program (redis-server and
    # redis-benchmark build from one source directory), so it runs under the same
    # per-tarball lock as the extract. The farm is shared and each symlink is
    # created only when absent.
    uapi = musl_includes(build/'uapi')
    env = dict(os.environ, OUT=str(output), JOBS=str(jobs), UAPI=str(uapi),
               PATH='/usr/bin:/bin')
    with _lock_for(tarball):
        done = subprocess.run(['sh', '-c', 'set -e\n' + body], cwd=tree, env=env,
                              capture_output=True, text=True)
    binary = output/name
    log = (done.stdout or '') + (done.stderr or '')
    if done.returncode or not binary.is_file():
        return name, dict(ok=False, reason='build rc=%d' % done.returncode, log=log[-4000:])
    size = binary.stat().st_size
    return name, dict(ok=True, bytes=size, log=log[-2000:])


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--sources', type=Path, required=True)
    parser.add_argument('--output', type=Path, required=True)
    parser.add_argument('--jobs', type=int, default=multiprocessing.cpu_count())
    parser.add_argument('--only', default='')
    args = parser.parse_args()
    names = [n for n in args.only.split(',') if n] or list(PROGRAMS)
    unknown = [n for n in names if n not in PROGRAMS]
    if unknown:
        raise SystemExit('unknown program(s): ' + ', '.join(unknown))
    args.output.mkdir(parents=True, exist_ok=True)
    # Built once, before any build thread: a program that configures while the farm
    # is still filling sees "C compiler cannot create executables" (2026-11-14).
    musl_includes(args.output/'_build'/'uapi')
    # A base is extended, never rewritten: building one program must not drop
    # the report of the ones already in it (PERF and USECASE read this file).
    previous = args.output/'applications.json'
    reports = json.loads(previous.read_text()).get('applications', {}) if previous.is_file() else {}
    with ThreadPool(len(names)) as pool:
        futures = [pool.apply_async(build_one, (n, args.sources, args.output, args.jobs))
                   for n in names]
        for future in futures:
            name, report = future.get()
            reports[name] = report
            print('%-18s %s' % (name, 'ok %d bytes' % report['bytes'] if report['ok']
                                else 'FAILED: ' + report.get('reason', '')), flush=True)
    report_path = args.output/'applications.json'
    report_path.write_text(json.dumps(dict(
        applications={n: {k: v for k, v in r.items() if k != 'log'} for n, r in reports.items()},
        built=sorted(n for n, r in reports.items() if r['ok']),
        failed=sorted(n for n, r in reports.items() if not r['ok'])), indent=2) + '\n')
    for name, report in reports.items():
        if not report['ok']:
            print('\n--- %s log ---\n%s' % (name, report.get('log', '')), file=sys.stderr)
    return 0 if all(r['ok'] for r in reports.values()) else 1


if __name__ == '__main__':
    sys.exit(main())
