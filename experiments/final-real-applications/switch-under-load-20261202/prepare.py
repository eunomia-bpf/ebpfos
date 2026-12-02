"""Prepare observed upstream clients and bind the retained fair component to AOT.

Only application objects and component objects are compiled. The existing
application build trees, source producer outputs, binding and packing are reused.
No guest, kernel build, image build or performance run is performed here.
"""
import argparse
from concurrent.futures import ThreadPoolExecutor
import difflib
import json
import os
from pathlib import Path
import subprocess
import sys
import time

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
sys.path.insert(0, str(ROOT))


def replace_once(text, before, after):
    count = text.count(before)
    if count != 1:
        raise ValueError(f"source anchor count {count}: {before!r}")
    return text.replace(before, after, 1)


def client_inputs(cfg, dry_run):
    build = Path(cfg['applications']) / '_build'
    redis = build / 'redis-7.2.5/src'
    wrk = build / 'wrk-4.2.0'
    redis_source = (redis / 'redis-benchmark.c').read_text()
    wrk_source = (wrk / 'src/wrk.c').read_text()
    header = '#include "' + str(HERE / 'request_log.h') + '"\n'
    # Keep the benchmark's own first-read latency definition. P=1 means one
    # observation is one response, not a pipeline amortization.
    redis_changed = replace_once(redis_source, '#define UNUSED(V)', header + '#define UNUSED(V)')
    redis_changed = replace_once(redis_changed,
        '                freeReplyObject(reply);',
        '                if (!c->prefix_pending)\n'
        '                    switchpause_record(config.title, (uint64_t)c->latency * 1000ULL, r->type == REDIS_REPLY_ERROR);\n'
        '                freeReplyObject(reply);')
    # Preserve error replies before the upstream early exit as well.
    redis_changed = replace_once(redis_changed,
        '                if (r->type == REDIS_REPLY_ERROR) {',
        '                if (r->type == REDIS_REPLY_ERROR) {\n'
        '                    if (!c->prefix_pending) switchpause_record(config.title, (uint64_t)c->latency * 1000ULL, 1);')
    redis_changed = replace_once(redis_changed,
        '    benchmarkThread *thread = (benchmarkThread *)clientData;',
        '    if (switchpause_finished()) { aeStop(eventLoop); return AE_NOMORE; }\n'
        '    benchmarkThread *thread = (benchmarkThread *)clientData;')
    redis_changed = replace_once(redis_changed,
        '    config.totlatency = mstime()-config.start;',
        '    config.totlatency = mstime()-config.start;\n'
        '    { int issued, finished; atomicGet(config.requests_issued, issued);\n'
        '      atomicGet(config.requests_finished, finished);\n'
        '      fprintf(stderr, "SWITCHPAUSE_REDIS_END completion_ns=%llu issued=%d finished=%d outstanding=%d\\n",\n'
        '              (unsigned long long)switchpause_now_ns(), issued, finished, issued - finished); }')
    wrk_changed = replace_once(wrk_source, 'static volatile sig_atomic_t stop = 0;',
        header + 'static volatile sig_atomic_t stop = 0;')
    wrk_changed = replace_once(wrk_changed,
        '    int status = parser->status_code;',
        '    int status = parser->status_code;\n'
        '    switchpause_record("HTTP", (now - c->start) * 1000ULL, status);')
    redis_mk = '''switchpause_redis_objects = $(filter-out redis-benchmark.o,$(REDIS_BENCHMARK_OBJ)) redis-benchmark-switchpause.o
redis-benchmark-switchpause: $(switchpause_redis_objects)
\t$(REDIS_LD) -o $@ $^ ../deps/hiredis/libhiredis.a ../deps/hdr_histogram/libhdrhistogram.a $(FINAL_LIBS) $(TLS_CLIENT_LIBS)
redis-benchmark-switchpause.o: redis-benchmark-switchpause.c
\t$(REDIS_CC) -MMD -o $@ -c $<
'''
    wrk_mk = '''wrk-switchpause: $(filter-out obj/wrk.o,$(OBJ)) obj/wrk-switchpause.o
\t$(CC) $(LDFLAGS) -static -no-pie -o $@ $^ $(LIBS)
obj/wrk-switchpause.o: src/wrk-switchpause.c
\t$(CC) $(CFLAGS) -Isrc -c -o $@ $<
'''
    inputs = [(redis / 'redis-benchmark-switchpause.c', redis_changed),
              (wrk / 'src/wrk-switchpause.c', wrk_changed),
              (redis / 'switchpause.mk', redis_mk), (wrk / 'switchpause.mk', wrk_mk)]
    raw = Path(cfg['preparation_run'])
    raw.mkdir(parents=True, exist_ok=True)
    for name, original, changed in [('redis', redis_source, redis_changed), ('wrk', wrk_source, wrk_changed)]:
        (raw / (name + '.patch')).write_text(''.join(difflib.unified_diff(
            original.splitlines(True), changed.splitlines(True), fromfile=name, tofile=name + '-switchpause')))
    for path, text in inputs:
        if not path.exists() or path.read_text() != text:
            path.write_text(text)
    jobs = str(len(os.sched_getaffinity(0)))
    commands = [
        (redis, ['make', '-f', 'Makefile', '-f', 'switchpause.mk', '-j' + jobs,
                 'MALLOC=libc', 'CFLAGS=-isystem ' + str(build / 'uapi'),
                 'LDFLAGS=-static -no-pie', 'redis-benchmark-switchpause']),
        (wrk, ['make', '-f', 'Makefile', '-f', 'switchpause.mk', '-j' + jobs, 'VER=4.2.0', 'wrk-switchpause'])]
    def run(item):
        cwd, command = item
        if dry_run: command = command[:1] + ['-n'] + command[1:]
        name = 'redis' if cwd == redis else 'wrk'
        with (raw / (name + ('-dry-run.log' if dry_run else '-build.log'))).open('w') as log:
            done = subprocess.run(command, cwd=cwd, stdout=log, stderr=subprocess.STDOUT)
        return dict(client=name, cwd=str(cwd), command=command, returncode=done.returncode)
    with ThreadPoolExecutor(max_workers=2) as pool:
        results = list(pool.map(run, commands))
    if any(row['returncode'] for row in results):
        raise RuntimeError(json.dumps(results))
    return results, {'redis-benchmark': str(redis / 'redis-benchmark-switchpause'), 'wrk': str(wrk / 'wrk-switchpause')}


def component_inputs(cfg, dry_run):
    from tools.aot.bind_koperations import TargetBindings, prepare as bind
    from runtime.link.image import prepare as package
    tree = Path(cfg['tree'])
    source = Path(cfg['component'])
    out = Path(cfg['raw']) / 'component-aot'
    entries = json.loads((source / 'component/prepared/entries.json').read_text())
    targets = json.loads((source / 'bound/entries.json').read_text())
    wanted = {(e['target'], e['program']) for e in targets}
    entries = [e for e in entries if (e['target'], e['program']) in wanted]
    observed = {(e['target'], e['program']) for e in entries}
    if observed != wanted:
        raise ValueError('retained producer entries missing: ' + str(sorted(wanted - observed)))
    image = tree / 'inputs/aot.vmlinux'
    image.stat()
    # Binding consumes each existing load.bc; restoring compression does not
    # compile another frontend unit or copy a kernel source tree.
    irs = sorted({Path(e.get('load_ir') or e.get('ir') or str(Path(e['object']).parent / 'load.bc')) for e in entries})
    for path in irs:
        if not path.exists() and not path.with_name(path.name + '.gz').exists():
            raise FileNotFoundError(path)
    info = dict(image=str(image), source=str(source), entries=len(entries),
                text_entries=sum(e.get('text_target', True) for e in entries), retained_ir_files=len(irs), out=str(out))
    if dry_run: return info
    # The binding API restores the IR and object inputs through its existing
    # retained-output machinery, and packs the resulting component normally.
    resolver = TargetBindings(image, census=tree / 'compiler/census-unit', ids=tree / 'compiler/koperation-ids')
    originals = json.loads((source / 'component/original/prepared/entries.json').read_text())
    bind(entries, resolver, out / 'bound', codegen=tree / 'compiler/bpf-codegen',
         bind_pools=True, original_entries=originals, jobs=len(os.sched_getaffinity(0)))
    bound = json.loads((out / 'bound/entries.json').read_text())
    package(bound, out / 'package', native_image=image, pack_objects=True)
    (out / 'package/entries.json').write_text(json.dumps(bound, indent=2) + '\n')
    return info


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--dry-run', action='store_true')
    args = parser.parse_args()
    cfg = json.loads((HERE / 'config.json').read_text())
    cfg['preparation_run'] = str(Path(cfg['raw']) / 'preparation' / str(time.time_ns()))
    records, binaries = client_inputs(cfg, args.dry_run)
    component = component_inputs(cfg, args.dry_run)
    result = dict(dry_run=args.dry_run, guest=False, image_build=False,
                  clients=records, binaries=binaries, component=component,
                  code_commit=subprocess.check_output(['git', 'rev-parse', 'HEAD'], cwd=ROOT, text=True).strip())
    result['raw'] = cfg['preparation_run']
    out = Path(cfg['preparation_run'])
    (out / ('dry-run.json' if args.dry_run else 'prepared.json')).write_text(json.dumps(result, indent=2) + '\n')
    print(json.dumps(result), flush=True)


if __name__ == '__main__':
    main()
