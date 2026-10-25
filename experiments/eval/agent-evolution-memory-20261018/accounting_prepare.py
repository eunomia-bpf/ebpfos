"""Prepare an accounting proposal with the shared configured-source pipeline."""
from pathlib import Path
from datetime import datetime,timezone
import gzip,json,subprocess,sys,time

ROOT=Path(__file__).resolve().parents[3]
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(ROOT))
from runtime.measure.measurement import table


def main():
    stamp=datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%SZ')
    raw=ROOT/'results'/('wk-agent-accounting-'+stamp)
    work=ROOT/'.build/wk-whole-kernel'/raw.name
    out=HERE/'accounting'
    raw.mkdir();work.mkdir()
    state=dict(raw=str(raw),build=str(work),out=str(out),phase='configured source preparation; no application timing')
    (ROOT/'.build/wk-whole-kernel/agent-accounting-current.json').write_text(json.dumps(state))
    out.mkdir(exist_ok=True)
    (out/'analysis.md').write_text('''# Accounting proposal: initial-user-namespace GID conversion

Raw: `'''+str(raw.relative_to(ROOT))+'''/`. A second already-linked hook-free component, `__x64_sys_getgroups`, is selected for the same agent-evolution workflow. The unmodified configured `kernel/groups.c` is the reference. The proposal retains the existing paired-copy/fault-recovery implementation and specializes conversion only for `init_user_ns`; other namespaces call the original conversion, and the invalid GID retains overflowgid handling. Source facts: `kernel/kernel/user.c` initializes the full identity extent, and `kernel/kernel/user_namespace.c` refuses another map write after nr_extents is nonzero. This is a proposed source change, not a source-equivalence proof or a verifier hint.

Shared source preparation/verification/entry preparation is pending. No new admission, entry selection, application benefit, keep decision or per-call price is claimed. Existing syscall timing alone is insufficient to establish application benefit. Actual baseline/proposal graphs and all callee bodies use the ordinary shared pipeline; checked native calls remain explicit. No canonical IR/BTF/image is copied, and limits stay unchanged. This attempt remains inside the current PoC8 window ending03:26UTC;full acceptance remains open.
''')
    table(out,'progress',[dict(component='__x64_sys_getgroups',stage='preparation',status='pending',
                              KVM_boots=0,application_speedup='unmeasured')])
    previous=ROOT/'results/rt-distinct-components-20261018-01'
    command=json.loads(gzip.decompress((previous/'pairs-command-start.json.gz').read_bytes()))['argv']
    entries=json.loads((previous/'pairs-sources.json').read_text())
    baseline=dict(entries[0],id=1,source=str(ROOT/'.build/rt-entry-contracts-20261018-03/kernel-source/kernel/groups.c'))
    proposal=dict(entries[0],id=2,source=str(out/'proposal.c'))
    manifest=work/'sources.json';manifest.write_text(json.dumps([baseline,proposal]))
    image=ROOT/'.build/rt-distinct-components-image-20261018-01/image-imports71'
    # Borrow the retained image and the exact existing configured compiler tools.
    command[1]=str(ROOT/'tools/rt.py')
    for flag,value in [('--manifest',manifest),('--btf',image/'vmlinux'),('--image',image/'arch/x86/boot/bzImage'),
                       ('--native-inline-ir',image/'kernel/ebpfos/native_inline.o'),
                       ('--work',work/'source'),('--out',raw/'source'),('--runtime-out',raw/'runtime'),('--jobs','2')]:
        command[command.index(flag)+1]=str(value)
    begin=time.monotonic_ns();result=subprocess.run(command,cwd=ROOT,capture_output=True)
    (raw/'command.json.gz').write_bytes(gzip.compress(json.dumps(dict(argv=command,rc=result.returncode,
        elapsed_ns=time.monotonic_ns()-begin)).encode()+b'\n'+result.stdout+result.stderr,mtime=0))
    (raw/'reader-source.py.gz').write_bytes(gzip.compress(Path(__file__).read_bytes(),mtime=0))
    print(json.dumps(dict(rc=result.returncode,**state)),flush=True)
    if result.returncode:print((result.stdout+result.stderr).decode(errors='replace')[-2500:])


if __name__=='__main__':
    main()
