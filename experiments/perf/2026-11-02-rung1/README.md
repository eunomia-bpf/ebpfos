# Rung-1 performance on existing hardware

Question: how do the retained rung-1 native and AOT images compare on the same BusyBox/virtio inputs, and which additional BusyBox operations match?

Setup: Native49 and AOT51 use the recorded kernel commit `2145f9d7f175faab45921609747a2d2a9bf5f246` plus contemporaneous shared drafts. These are the retained matching cohort selected by `experiments/measure/rungs/01-minimal/config.json`, not a clean source snapshot. The two retained `native.o` files compare byte for byte. No image was rebuilt for this experiment. Frozen images and read-only virtio disk are in `/workspaces/perf-inputs/2026-11-02-rung1/`; original inputs remain with their owners. `hardware.json` records the live observation.

Hardware: existing KVM boot host, AMD EPYC 7R12, 16 visible CPUs, neither PCID nor INVPCID exposed. Guests use the existing module defaults: KVM, CPU host, four vCPUs and 2048 MiB. Native and AOT run serially, with order rotated each repetition. These are fresh guest boots, not cold hardware/cache trials. Other lanes remain running; observed host load was 45.79/41.13/35.19 across 16 visible CPUs.

The unchanged `workload_script` and `compare_output` in `tools/eval/whole_image/image_workloads.py` generate cases and compare stdout/stderr byte for byte. The declared virtio console stream is also compared. BusyBox `time -f %e -o /output/NAME.seconds` records wall seconds outside compared output. It prints two decimals: zero is unresolved below its 10 ms display resolution. The original two workloads are retained, and each also has a 256-invocation batch with the same argv. Batch walls include shell iteration and process creation; they are not isolated function-call costs. No new runner was added.

Commands, from `/workspaces/repository`:

```sh
python3 -m tools.eval image-workloads --config experiments/perf/2026-11-02-rung1/boot-config.json --out results/perf-2026-11-02-rung1/boot
```

`boot-config.json` starts an actual interactive BusyBox shell with piped input. Its first command saves `/proc/uptime` immediately after the first shell prompt accepts input, then exits. This is guest elapsed boot time (10 ms printed resolution), including init, mounts and shell startup, not host QEMU-launch wall time or time to a login/getty prompt. The separate `boot-first-measurement-shell` rows describe the noninteractive baseline controller's readiness and are not substituted for prompt time. The guest module skips its TSC-calibration wait for output-only cases; actual clocksource before/after is retained with each boot. BusyBox wall time is a guest elapsed duration, not CPU cycles.

For timed boots, call the same guest module with its existing `require_tsc=True` path. The general image-workloads command intentionally skips that wait for output-only cases, so it is used above only for prompt timing. Replay timed boots with:

```sh
python3 - <<'PYRUN'
import json
from pathlib import Path
from tools.kvm_guest import guest
from tools.eval.whole_image.image_workloads import workload_script
c = json.loads(Path('experiments/perf/2026-11-02-rung1/config.json').read_text())
work = Path('/workspaces/perf-inputs/2026-11-02-rung1/replay')
work.mkdir(parents=True, exist_ok=True)
out = Path('results/perf-2026-11-02-rung1/replay'); out.mkdir(parents=True, exist_ok=True)
script = work/'workloads.sh'; script.write_text(workload_script(c['workloads']))
for cycle in range(c['cycles']):
    for arm in (('native', 'aot') if cycle % 2 == 0 else ('aot', 'native')):
        label = f'{cycle:02d}-{arm}'
        args = list(c['extra_qemu_args'])
        capture = str((out/(label+'-chardev-rungconsole.bytes')).resolve())
        args[args.index('null,id=rungconsole')] = 'file,id=rungconsole,path='+capture
        launch = '\n'.join(['/bin/busybox ln -s busybox /bin/sh', *c.get('setup', []), '/bin/busybox sh /workloads.sh'])
        guest(work/label, out, Path(c[arm+'_image']), {'workloads.sh': script}, launch,
              label, memory_mib=c['memory_mib'], timeout_seconds=c['timeout_seconds'],
              extra_qemu_args=args, retire_staging=True, require_tsc=True)
PYRUN
```

Read each exported `NAME.seconds.gz` and `NAME.rc.gz` with Python `gzip.decompress`; the final numeric line of the former is in seconds. BusyBox time also writes a preceding status diagnostic for a failed command; preserve that raw file but use only its final numeric line in the CSV seconds field. Compare each pair's decompressed stdout using the existing `compare_output`, stderr by exact equality, return codes against zero, and console bytes by equality. `comparison.csv` is that compact extract. Timed run raw paths use `stable/`. Initial output-only timing attempts under `baseline/` are retained in `exploratory-results.csv`/`exploratory-comparison.csv`; clock transitions make that whole initial cohort ineligible for the performance table. No initial sample is silently replaced or pooled.

`results.csv` uses `phase` to distinguish baseline, first-prompt, breadth and prototype view cohorts, and has one row per image/workload/repetition with wall seconds and exit code. `comparison.csv` retains the original differential results. Small compressed per-case receipts and commands remain under `results/perf-2026-11-02-rung1/`. Redundant serial/archive/controller logs are removed after their extracts and analysis are pushed; original compressed per-case outputs, return codes, times, clocks, capability/check/cost tables and prompt transcripts remain. Nothing uses the NUMS-owned six-number measurement command. This supporting experiment does not complete M3 or M5.

For the breadth run, use the timed guest command above with `breadth-config.json`, two cycles, and fresh `breadth` work/output directories. Every case is run even if a previous case fails: the existing workload script saves each rc and finishes the set; the guest module still exports a nonzero launch result. Compare/save all cases, including failures, instead of letting the general image-workloads command stop after the first failed native case. Raw timing extracts are in `breadth/timings.csv`, and the committed rows are in `results.csv`. The six added definitions are independently reusable from `workloads.json`; the shared rung config was already dirty and was left intact.

Current-hardware view-switch commands (a separate retained L8b kernel; see `view-config.json`):

```sh
/workspaces/.agent-state/full-test/venv/bin/python -m tools.eval.ptview_pcid --inputs /workspaces/perf-inputs/2026-11-02-rung1/view --raw results/perf-2026-11-02-rung1/view-pti-on-retry --pti on --cpu host --csv experiments/perf/2026-11-02-rung1/view-summary.csv
/workspaces/.agent-state/full-test/venv/bin/python -m tools.eval.ptview_pcid --inputs /workspaces/perf-inputs/2026-11-02-rung1/view --raw results/perf-2026-11-02-rung1/view-pti-off --pti off --cpu host --csv experiments/perf/2026-11-02-rung1/view-summary.csv
```

Use fresh raw paths/CSV when replaying because the existing extractor appends. The successful runs' `pytest.log` records four passing tests each. Exact micro/read windows, checks and capability readbacks remain as compressed per-file exports. The system-Python failed attempt is retained separately. `results.csv` includes actual trial windows from these runs; its prototype image labels are deliberately distinct from native/AOT rung-1 labels.

The [larger application and batch-attribution follow-up](applications/analysis.md) reuses these frozen images, records five further native/AOT pairs and independent diagnostics, and qualifies the coordinator-declared pause window. Its results do not overwrite this historical cohort.

After the current rung-2 B passed, the [separate network comparison](../2026-11-03-rung2/analysis.md) reused the prepared network cases on Native42/AOT45. Its results are not pooled with rung 1.
