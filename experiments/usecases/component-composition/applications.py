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
import os
from pathlib import Path
import shutil
import subprocess
import sys

# name -> (tarball, extracted dir prefix, build command as a shell script body)
# Each body runs with cwd = the extracted tree and must leave the binary at $OUT/name.
PROGRAMS = {
    'nginx': ('nginx.tar.gz', 'nginx-', r'''
./configure --with-cc=/usr/bin/musl-gcc --with-ld-opt='-static' \
  --without-http_rewrite_module --without-http_gzip_module \
  --prefix=/usr/local/nginx --with-http_stub_status_module > configure.log 2>&1 &&
make -j"$JOBS" > make.log 2>&1 && cp objs/nginx "$OUT/nginx"
'''),
    'redis-server': ('redis.tar.gz', 'redis-', r'''
make -j"$JOBS" MALLOC=libc CC=/usr/bin/musl-gcc \
  LDFLAGS='-static' redis-server > make.log 2>&1 && cp src/redis-server "$OUT/redis-server"
'''),
    'redis-benchmark': ('redis.tar.gz', 'redis-', r'''
make -j"$JOBS" MALLOC=libc CC=/usr/bin/musl-gcc \
  LDFLAGS='-static' redis-benchmark > make-bench.log 2>&1 && cp src/redis-benchmark "$OUT/redis-benchmark"
'''),
    'sqlite3': ('sqlite.tar.gz', 'sqlite-autoconf-', r'''
./configure CC=/usr/bin/musl-gcc CFLAGS='-O2 -static' \
  --disable-shared --enable-static > configure.log 2>&1 &&
make -j"$JOBS" > make.log 2>&1 && cp sqlite3 "$OUT/sqlite3"
'''),
    'wrk': ('wrk.tar.gz', 'wrk-', r'''
make -j"$JOBS" CC=/usr/bin/musl-gcc LDFLAGS='-static' > make.log 2>&1 &&
cp wrk "$OUT/wrk"
'''),
    'postgres': ('pg.tar.bz2', 'postgresql-', r'''
./configure --without-readline --without-zlib --disable-shared \
  CFLAGS='-O2 -static' LDFLAGS='-static' > configure.log 2>&1 &&
make -j"$JOBS" -C src/backend > make-backend.log 2>&1 &&
make -j"$JOBS" -C src/bin/pgbench > make-pgbench.log 2>&1 &&
make -j"$JOBS" -C src/bin/initdb > make-initdb.log 2>&1 &&
make -j"$JOBS" -C src/bin/pg_ctl > make-pgctl.log 2>&1 &&
cp src/backend/postgres "$OUT/postgres" &&
cp src/bin/pgbench/pgbench "$OUT/pgbench" &&
cp src/bin/initdb/initdb "$OUT/initdb" &&
cp src/bin/pg_ctl/pg_ctl "$OUT/pg_ctl"
'''),
}


def extract(tarball, prefix, build):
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
    env = dict(os.environ, OUT=str(output), JOBS=str(jobs), PATH='/usr/bin:/bin')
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
    reports = {}
    with multiprocessing.pool.ThreadPool(len(names)) as pool:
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