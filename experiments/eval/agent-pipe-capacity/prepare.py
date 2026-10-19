"""Prepare a third already-linked hook-free policy through the shared source pipeline."""
from pathlib import Path
from datetime import datetime, timezone
import gzip, json, subprocess, sys, time

ROOT = Path(__file__).resolve().parents[3]
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT))
from runtime.measurement import table


def main():
    stamp = datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%SZ')
    raw = ROOT / 'results' / ('wk-agent-pipe-' + stamp)
    work = ROOT / '.build/wk-whole-kernel' / raw.name
    raw.mkdir()
    work.mkdir()
    state = dict(raw=str(raw), build=str(work), out=str(HERE), phase='two source bodies pending',
                 started_UTC=datetime.now(timezone.utc).isoformat(), started_monotonic_ns=time.monotonic_ns())
    (ROOT / '.build/wk-whole-kernel/agent-pipe-current.json').write_text(json.dumps(state))
    (raw / 'start.json.gz').write_bytes(gzip.compress(json.dumps(state).encode(), mtime=0))
    plan = dict(function='round_pipe_size', proposal='64 KiB requests receive 1 MiB; original fallback retained',
        workload='unmodified BusyBox dd | cmp on an 8 MiB file', native_tuned_control='same pipeline requesting 1 MiB',
        native_default_request=65536, proposal_capacity=1048576, stream_bytes=8388608,
        rounds=4, samples=6, warmups=1, future_jobs=5000, minimum_gain=.05, minimum_win_fraction=.75,
        clock='CLOCK_MONOTONIC', scope='global native entry activation;not per-process private-helper selection',
        safety='existing pipe_set_size limits/accounting/allocation checks unchanged;no new verifier contract',
        limitation='native userspace can already request 1 MiB;control must prevent a novel-kernel-only benefit claim')
    (HERE / 'proposal.json').write_text(json.dumps(plan, indent=2) + '\n')
    (HERE / 'analysis.md').write_text('''# Pipe capacity policy: source preparation

Raw: `''' + str(raw.relative_to(ROOT)) + '''/`. This third already-linked hook-free target is round_pipe_size. The reference is unmodified configured fs/pipe.c. The proposed policy returns1MiB for a64KiB request and retains the original fallback. F_SETPIPE_SZ return values intentionally differ;this is a capacity policy,not a semantics-equivalence claim. Its caller retains max-size checks,user accounting,allocation and occupancy refusal. No resource sysctl,verifier semantics orbudget is changed.

The declared workload is unmodified BusyBox dd piped into cmp against an8MiB file. A separate native1MiB-request workload is mandatory:Linux already exposes this tuning knob. A default-native improvement cannot establish a benefit unavailable through ordinary userspace tuning. The fixed5,000-job horizon,5% gain and75% win requirement are declared before timing. Global activation is distinct from the existing accounting per-process demonstration. No source load,link,execution,speedup or full PoC8 acceptance is yet claimed.
''')
    table(HERE, 'progress', [dict(function='round_pipe_size', compiled='pending', own_body_admitted='pending',
        complete_load_admitted='pending', new_linked_names=0, application_benefit='unmeasured')])
    old = ROOT / 'results/wk-agent-accounting-20261019T001555Z/command.json.gz'
    command = json.loads(gzip.decompress(old.read_bytes()).split(b'\n', 1)[0])['argv']
    source_tree = ROOT / '.build/rt-entry-contracts-20261018-03/kernel-source'
    entries = [dict(id=1, function='round_pipe_size', source=str(source_tree / 'fs/pipe.c'),
                    source_build='/var/tmp/sc-native-inline-cr4-20261012/image',
                    source_command='fs/.pipe.o.cmd', module='fs/pipe')]
    entries.append(dict(entries[0], id=2, source=str(HERE / 'proposal.c')))
    manifest = work / 'sources.json'
    manifest.write_text(json.dumps(entries))
    image = Path('/workspaces/canonical/wk-live-20261017/runtime358/image')
    for flag, value in [('--manifest', manifest), ('--btf', image / 'vmlinux'),
        ('--image', image / 'arch/x86/boot/bzImage'), ('--native-inline-ir', image / 'kernel/ebpfos/native_inline.o'),
        ('--native-set', image.parent / 'selected-compiler-v2.def'), ('--work', work / 'source'),
        ('--out', raw / 'source'), ('--runtime-out', raw / 'runtime'), ('--jobs', '2')]:
        command[command.index(flag) + 1] = str(value)
    (raw / 'source-runner.py.gz').write_bytes(gzip.compress(Path(__file__).read_bytes(), mtime=0))
    (raw / 'source-command-start.json.gz').write_bytes(gzip.compress(json.dumps(dict(argv=command)).encode(), mtime=0))
    begin = time.monotonic_ns()
    result = subprocess.run(command, cwd=ROOT, capture_output=True)
    (raw / 'source-command.json.gz').write_bytes(gzip.compress(json.dumps(dict(argv=command,
        rc=result.returncode, elapsed_ns=time.monotonic_ns()-begin, clock='CLOCK_MONOTONIC')).encode()
        + b'\n' + result.stdout + result.stderr, mtime=0))
    print(json.dumps(dict(rc=result.returncode, **state)), flush=True)
    print((result.stdout + result.stderr).decode(errors='replace')[-2500:], flush=True)


if __name__ == '__main__':
    main()
