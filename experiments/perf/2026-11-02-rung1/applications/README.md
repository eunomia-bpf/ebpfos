# Larger rung-1 applications and batch cost attribution

Question: does the previously observed 2.583x/3.067x AOT/native BusyBox/virtio batch wall ratio persist, and which executable workload components consume its time? This is supporting M5 evidence on the existing EPYC 7R12 host, 16 visible CPUs and no PCID/INVPCID. It does not change a paper RQ or the six-number framework.

The frozen Native49/AOT51 images and read-only disk are reused from the parent experiment. Their recorded kernel identity is 2145f9d7f175faab45921609747a2d2a9bf5f246 plus shared drafts, not a clean source snapshot. No kernel, backend, image, runner or design document is changed. Four-vCPU/2048-MiB guests use the existing guest module and stable TSC path. Five fresh native/AOT pairs rotate arm order; the first real pair is retained as repetition 1 after complete output checks. Case order rotates by one within each subsequent pair and is identical for that pair's images.

`config.json` uses the existing name/argv workload-case format. `tools.eval.whole_image.image_workloads.workload_script` generates the script; `tools.kvm_guest.guest` runs it with `require_tsc=True`. Compare stdout using the existing `compare_output`, stderr and console by equality, and rc against zero. Low-level workload CSV output compares columns 0/1/2; its nanosecond column remains recorded separately.

BusyBox time writes `%e,%U,%S,%w,%c,%F,%R` to each separate NAME.metrics file: wall/user/system seconds, voluntary/involuntary context switches, major/minor faults. On failure, parse the final numeric CSV line and preserve any preceding diagnostic. The 10-ms displayed durations and CONFIG_HZ=250 sampled CPU accounting limit short-child attribution. Aggregate descendant CPU may exceed elapsed wall with parallel pipelines. Component controls overlap in functionality and are not additive; do not subtract their walls to manufacture a kernel-function cost.

The original 256-job cases are unchanged apart from the standard time format. Controls isolate external true, nested-shell startup, cat and sort pipelines, a 512-byte block read, the existing checksum operation, console writes and sysfs reads. The unchanged low_level_workload.c supplies syscall, page-fault and pinned context-switch controls. It is built in this Workspace with:

```sh
gcc -static -O2 -o /workspaces/perf-inputs/2026-11-02-rung1/applications/low-level runtime/measure/low_level_workload.c
```

Four application workloads use the same frozen 8-MiB ASCII corpus (65,536 lines, 4,096 distinct lines) and 128-file tree. Eight gzip round trips use cmp against original bytes; four tar/extract jobs use recursive diff; eight sort/uniq jobs compare a frozen independently Python-sorted oracle and validate unique/total counts; eight awk log scans compare an independently computed count/byte sum. setup.json records input sizes and expected values. Input files and the executable remain in /workspaces/perf-inputs/2026-11-02-rung1/applications. Guest tree extraction and initial disk seeding are outside the timed windows.

The parent README contains the direct guest invocation. For this config also stage its `files`, run its setup before /workloads.sh, and save /proc/stat and /proc/uptime after the set even on failure. Host child rusage, host elapsed duration, host load and boot-id are recorded for each whole guest invocation in host.csv. Those host spans include staging/boot/export/shutdown and cannot be substituted for individual workload walls. Guest stat snapshots bracket the complete set. Initial/default cgroup CPU state is read-only evidence, never changed.

The original old windows lack CPU-time or host per-task scheduling data; new measurements can test reproducibility and localize current workload cost but cannot retroactively identify every second in those historical windows. If large current excess remains after these comparisons, use existing kernel perf tooling in a separate instrumented diagnostic, retaining its overhead and scope. Never include profiled timings in the uninstrumented performance table.

Rung-2 B was still a queued_spin_lock_slowpath boot failure in the TEST record observed at entry. Reuse the parent's network case only after an actual B pass; a completed build/export or native-only network result does not meet that dependency. No measurement command is run by PERF. Raw receipts are under results/perf-2026-11-02-rung1/applications; compact CSVs and analysis are committed, and redundant logs are deleted after publication.

Concrete replay of the unprofiled workload set, including every staged input:

```sh
python3 - <<'PYRUN'
import json
from pathlib import Path
from tools.kvm_guest import guest
from tools.eval.whole_image.image_workloads import workload_script
c=json.loads(Path('experiments/perf/2026-11-02-rung1/applications/config.json').read_text())
w=Path('/workspaces/perf-inputs/2026-11-02-rung1/applications/replay'); w.mkdir(parents=True,exist_ok=True)
r=Path('results/perf-2026-11-02-rung1/applications-replay'); r.mkdir(parents=True,exist_ok=True)
for cycle in range(c['cycles']):
    s=w/f'workloads-{cycle}.sh'; s.write_text(workload_script(c['workloads'][cycle:]+c['workloads'][:cycle]))
    for arm in (('native','aot') if cycle%2==0 else ('aot','native')):
        label=f'{cycle:02d}-{arm}'; args=list(c['extra_qemu_args'])
        args[args.index('null,id=rungconsole')]='file,id=rungconsole,path='+str((r/(label+'-console.bytes')).resolve())
        launch='\n'.join(['/bin/busybox ln -s busybox /bin/sh','set -e',*c['setup'],'set +e','/bin/busybox sh /workloads.sh','status=$?','/bin/busybox cat /proc/stat > /output/proc-stat-after','/bin/busybox cat /proc/uptime > /output/uptime-after','exit "$status"'])
        files={n:Path(f) for n,f in dict(c['files'],**{'workloads.sh':str(s)}).items()}
        guest(w/label,r,Path(c[arm+'_image']),files,launch,label,memory_mib=c['memory_mib'],timeout_seconds=c['timeout_seconds'],extra_qemu_args=args,retire_staging=True,require_tsc=True)
PYRUN
```

Diagnostics use the same direct guest invocation and files staging with profile-config.json, trace-config.json, stat-config.json or software-stat-config.json, each with cycles=1 and fresh work/raw directories. Raw roots are profile/, trace/, trace-check/, stat/ and software-stat/ beside applications/. Hardware-stat order is native then AOT; software-stat reverses it. trace-check runs the first AOT trace case under `sh -x`. Diagnostic-attempts records command outcomes, counter-results preserves original perf values/runtime/scaling, and trace-spans preserves matched native elapsed observations. These diagnostics never contribute rows to the unprofiled results.csv.

The diagnostic CLI is reproducible with the existing tools source:

```sh
mkdir -p /var/tmp/ebpfos-perf-tool-20261102
make -C kernel/tools/perf O=/var/tmp/ebpfos-perf-tool-20261102/ LDFLAGS=-static NO_LIBPYTHON=1 NO_JEVENTS=1
cp /var/tmp/ebpfos-perf-tool-20261102/perf /workspaces/perf-inputs/2026-11-02-rung1/applications/perf
strip --strip-debug /workspaces/perf-inputs/2026-11-02-rung1/applications/perf
```

Delete the rebuildable object tree after the build exits and no reader uses it. Retain small output/rc/clock/counter/trace receipts. The fresh build and all diagnostics occur after the coordinator's pause; the clean application data completed before it. Profiling-capability failures are recorded literally and are not successful application comparisons.

Corpus/oracle/tree regeneration recipe (the retained input directory is the current passing record):

```python
from pathlib import Path
import io, tarfile
p=Path('/workspaces/perf-inputs/2026-11-02-rung1/applications')
lines=[]
for i in range(4096):
    s=f'key={i:04d} status={500 if i%7==0 else 200} bytes={i%1024:04d} group={i%16:02d} '
    lines.append((s+'payload='+'abcdefghij'*16)[:127]+'\n')
data=''.join(lines*16).encode()
(p/'corpus.txt').write_bytes(data)
(p/'sorted.expected').write_bytes(b''.join(sorted(data.splitlines(keepends=True))))
count=sum(i%7==0 for i in range(4096))*16
size=sum(i%1024 for i in range(4096) if i%7==0)*16
(p/'query.expected').write_text(f'{count} {size}\n')
with tarfile.open(p/'tree.tar','w') as out:
    for i in range(128):
        entry=tarfile.TarInfo(f'f-{i:03d}'); entry.size=65536; entry.mode=0o644
        out.addfile(entry,io.BytesIO(data[i*65536:(i+1)*65536]))
```

The OpenSSL/Git/bzip2 extension is in extended-config.json, extended-results.csv and extended-comparison.csv. Replay with the same concrete staged-files command above, selecting extended-config.json and fresh paths. The fixed cipher reference is generated with the exact OpenSSL enc command from that config on the host; modified.expected replaces status=500 with status=503 in the frozen corpus. extended-setup.json records executable/library source versions, and its files map points to the snapshotted bytes. No package installation or new repository is involved. Git expected rc=1 is retained in raw git-diff.returncodes; the case returns zero only after the count/output oracle succeeds.

Set-level host observation uses the existing on_serial hook and reads /proc/<QEMU descendant>/task/<tid>/schedstat runtime_ns with host monotonic timestamps at PERF_SET_BEGIN/END. JSON preserves original observations; CSV joins only common tids. It does not enable host scheduler stats or infer runnable delay. All five missing end markers, actual callback gaps and thread churn remain explicit. vCPU identity is unavailable because the captured comm values do not identify vCPU threads; common_vcpu_seconds is not a measured zero. Primary performance replay does not require this optional observer and includes the same corpus/application commands.

Matched sampled-config.json runs three pairs with the direct-build CLI below. The first raw pair uses native/aot labels; later pairs use 01-/02- labels. callchain-config.json runs one additional -g pair and exports perf script stacks. Reports request all self rows (--percent-limit 0) and retain samples/nominal periods. Use the same existing guest/files/setup replay with fresh sampled or callchain raw paths; do not pool these records into clean timing CSVs.

```sh
mkdir -p /var/tmp/ebpfos-perf-tool-20261103
make -C kernel/tools/perf -f Makefile.perf O=/var/tmp/ebpfos-perf-tool-20261103/ -j$(nproc) LDFLAGS=-static NO_LIBPYTHON=1 NO_JEVENTS=1 feature-eventfd=0
cp /var/tmp/ebpfos-perf-tool-20261103/perf /workspaces/perf-inputs/2026-11-02-rung1/applications/extended/perf
strip --strip-debug /workspaces/perf-inputs/2026-11-02-rung1/applications/extended/perf
```

The direct Makefile entry is necessary: the top wrapper lost the hyphenated feature variable and produced feature-eventfd=1. The actual direct-build FEATURE-DUMP reports 0. This selects an existing upstream recorder path for the guest's missing eventfd; it does not patch the tool or kernel. Both completed object trees were removed after readers exited; the passing CLI remains an input. Missing schedstat and all sample-loss/stack limitations remain literal in the analysis.
