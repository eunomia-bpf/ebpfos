#!/usr/bin/env python3
"""Recheck the four observed scheduler admission losses without a full epoch."""
from pathlib import Path
import csv, datetime, gzip, json, subprocess, sys

ROOT = Path(__file__).resolve().parents[3]
HERE = Path(__file__).resolve().parent
STATE = ROOT / '.build/wk-whole-kernel/scheduler-loss-refresh-current.json'
NAMES = ['__bpf_trace_sched_compute_energy_tp', 'sched_cpu_wait_empty',
         'pick_next_task_fair', 'fair_server_pick_task']


def execute(state, work, raw):
    sys.path.insert(0, str(HERE.parent))
    from publication import submit
    submit(ROOT, [HERE / 'run.py', HERE / 'analysis.md', HERE / 'baseline.csv'],
           note='WK: start a scoped check of four observed scheduler losses')
    if (work / 'controller.log').exists():
        raise RuntimeError('Preserve the previous compiler attempt')
    with (work / 'controller.log').open('wb') as log:
        result = subprocess.run(state['argv'], cwd=ROOT, stdout=log, stderr=subprocess.STDOUT)
    (raw / 'controller.log.gz').write_bytes(gzip.compress((work / 'controller.log').read_bytes(), mtime=0))
    (raw / 'exit.json.gz').write_bytes(gzip.compress(json.dumps(dict(rc=result.returncode)).encode(), mtime=0))
    state.update(json.loads(STATE.read_text()))
    state.update(rc=result.returncode, phase='scoped check complete' if result.returncode == 0 else 'scoped check stopped; retain the failure')
    STATE.write_text(json.dumps(state))
    print(json.dumps(state), flush=True)


def main():
    if sys.argv[1:] == ['--repair-manifest']:
        state=json.loads(STATE.read_text());work,raw=Path(state['build']),Path(state['raw'])
        assert state['rc']==1 and "KeyError: 'unit'"in (work/'controller.log').read_text()
        saved=raw/'host-attempt-0';saved.mkdir()
        common={'setup.json.gz','runner.py.gz','baseline.csv.gz','host-orchestrator-repair.json.gz',
                'native-undefined-operands.json.gz','canonical-copy-discovery.json.gz'}
        for path in list(raw.iterdir()):
            if path==saved or path.name in common or path.name.startswith('retired-'):continue
            path.rename(saved/path.name)
        source=subprocess.check_output(['git','show',state['revision']+':experiments/wk-module-cut/large-members.csv'],cwd=ROOT,text=True)
        rows=[r for r in csv.DictReader(source.splitlines())if r['function']in NAMES]
        assert len(rows)==4 and all(r['unit']for r in rows)
        with(work/'members.csv').open('w')as stream:
            writer=csv.DictWriter(stream,fieldnames=list(rows[0]),lineterminator='\n');writer.writeheader();writer.writerows(rows)
        inline=work/'inputs/native-inline.bc'
        canonical=Path('/workspaces/canonical/wk-live-20261017/runtime358/image/kernel/ebpfos/native_inline.o').resolve()
        assert inline.read_bytes()==canonical.read_bytes()
        inline.unlink();inline.symlink_to(canonical)
        controller=ROOT/'.build/wk-whole-kernel'/(raw.name+'-scoped.py')
        controller.write_bytes((ROOT/'experiments/wk-busybox-open/scoped.py').read_bytes())
        (raw/'scoped-controller.py.gz').write_bytes(gzip.compress(controller.read_bytes(),mtime=0))
        state['argv'][2]=str(controller)
        (work/'controller.log').rename(work/'host-attempt-0-controller.log')
        state.update(phase='source-unit manifest repaired;same compiler pin andcached preparation',canonical_inputs_copied=2,
                     canonical_input_current_regular_copies=1,canonical_input_copy_scope='old attempt created2copies;scratch replaced by equal canonical symlink;compressed raw retained until push')
        STATE.write_text(json.dumps(state))
        (raw/'manifest-repair.json.gz').write_bytes(gzip.compress(json.dumps(dict(
            failure="KeyError: 'unit'",members=rows,per_function_compilation_calls_before_failure=0,KVM_calls_before_failure=0,
            compiler_pin_unchanged=True,host_controller='frozen existing scoped runner withcanonical-input borrowing repair',
            canonical_inline_bytes_equal=True)).encode(),mtime=0))
        execute(state,work,raw)
        return
    if sys.argv[1:] == ['--resume-host']:
        state = json.loads(STATE.read_text())
        work, raw = Path(state['build']), Path(state['raw'])
        if (work / 'controller.log').exists():
            raise RuntimeError('A compiler attempt exists; host-only resume is inapplicable')
        (raw / 'host-orchestrator-repair.json.gz').write_bytes(gzip.compress(json.dumps(dict(
            observed_error='TypeError: submit() takes 2 positional arguments but 3 were given',
            repair='pass the existing note keyword; preserve identical scoped arguments',
            compiler_calls=0, KVM_calls=0)).encode(), mtime=0))
        execute(state, work, raw)
        return
    if STATE.exists():
        raise RuntimeError('Preserve the previous scoped attempt; do not start a duplicate')
    baseline = HERE.parent / 'open-image/wk-open-image-20261019T033119Z/delta/regressions.csv'
    rows = [r for r in csv.DictReader(baseline.open()) if r['function'] in NAMES]
    if {r['function'] for r in rows} != set(NAMES):
        raise RuntimeError('The four measured losses are no longer in the baseline')
    stamp = datetime.datetime.now(datetime.timezone.utc).strftime('%Y%m%dT%H%M%SZ')
    name = 'wk-scheduler-loss-refresh-' + stamp
    work, raw = ROOT / '.build/wk-whole-kernel' / name, ROOT / 'results' / name
    work.mkdir(); raw.mkdir()
    with (HERE / 'baseline.csv').open('w') as stream:
        writer = csv.DictWriter(stream, fieldnames=list(rows[0]), lineterminator='\n')
        writer.writeheader(); writer.writerows(rows)
    members = work / 'members.csv'
    with members.open('w') as stream:
        writer = csv.writer(stream, lineterminator='\n')
        writer.writerow(['function', 'module','unit'])
        source=subprocess.check_output(['git','show','HEAD:experiments/wk-module-cut/large-members.csv'],cwd=ROOT,text=True)
        units={r['function']:r['unit']for r in csv.DictReader(source.splitlines())}
        writer.writerows((n, 'kernel/sched',units[n]) for n in NAMES)
    revision = subprocess.check_output(['git', 'rev-parse', 'HEAD'], cwd=ROOT, text=True).strip()
    image = Path('/workspaces/canonical/wk-live-20261017/runtime358')
    argv = [sys.executable, '-P', ROOT / 'experiments/wk-busybox-open/scoped.py',
            '--build', work, '--raw', raw, '--revision', revision,
            '--jobs', '4', '--load-jobs', '2', '--kernel-build', image / 'image',
            '--native-set', image / 'selected-compiler-v2.def',
            '--definition-json', image / 'selected-candidate-definition-v2.json.gz',
            '--module-members', members, '--module-name', 'kernel/sched',
            '--original-inventory', '/workspaces/canonical/20261006-2d3e88d9f/inventory/functions.tsv',
            '--inventory-reader', ROOT / '.build/wk-whole-kernel/pinned-inputs/ignored-pointer-eb3ba4d6c/units']
    argv = list(map(str, argv))
    state = dict(build=str(work), raw=str(raw), revision=revision, argv=argv,
                 phase='four measured losses; scoped preparation pending',
                 whole_image_epochs_started=0, canonical_inputs_copied=0)
    STATE.write_text(json.dumps(state))
    for label, value in [('setup.json', json.dumps(state).encode()),
                         ('runner.py', Path(__file__).read_bytes()),
                         ('baseline.csv', (HERE / 'baseline.csv').read_bytes())]:
        (raw / (label + '.gz')).write_bytes(gzip.compress(value, mtime=0))
    (HERE / 'analysis.md').write_text(f'''# Four current scheduler admission losses

Raw: `{raw.relative_to(ROOT)}/`. Compiler `{revision}`; the same borrowed aa8331 L1 image, 4 CPUs/4 GiB and unchanged 1M instruction limit (inherited 2048-subprogram ceiling, upstream 256). The four names are measured own-body and complete-load regressions in the running whole-image prefix, not four lost links. [Baseline first stops and owners](baseline.csv).

This is a four-function scoped cut using the existing common compiler and content-addressed compile/verdict caches. Real internal compiled bodies remain global subprograms; unavailable bodies are dependency-not-compiled. Outside calls require matching-image checked native contracts. The cut differs from the full run's individual open-boundary recipe, so any delta needs its exact stop and dependency scope reported. No placeholder, verifier change, new KOperation or full epoch is introduced. Committed compiler source is frozen independently of foreign working-tree edits. Canonical IR/BTF/images stay in place.

Preparation is pending; no new compiler success, KVM verdict, linked name, execution witness or application gain is claimed. The sole full-image controller continues. This diagnostic does not replace the published agent-usefulness results or claim recovery before measurement.
''')
    execute(state, work, raw)


if __name__ == '__main__':
    main()
