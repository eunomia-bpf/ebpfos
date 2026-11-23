# Item8 host preparation; producer and guests belong to USECASE

The pair is filemap_splice_read → splice_folio_into_pipe on nginx sendfile of a
resident ext4 file. PostgreSQL and a trusted peer nginx stay active in the
disjoint peer cgroup. This is a specific file-serving operation, not every
PostgreSQL operation. The existing source producer receives four committed
function fragments, versions A/B of both functions. The pinned source is
c6426300d8. Original Linux statements and returns stay in place; only the
requested task-labelled observation records are added. No task fields or
selection state are overwritten. The per-task log key includes task address,
pid/tgid and pipe identity; the host pairs nested entries with outer entry/
return, rather than equating two independent samples or PID reuse.
The inner is a global source definition and carries noinline in both new
versions, so the producer can retain an ordinary independently bound call.
Confirm that actual emitted/JIT call surface in the producer records;
the presence of two source definitions alone does not establish it. The
earlier static filemap_get_pages choice is superseded before any VERIFY
producer or guest run.

Host/source and producer commands (add --dry-run before the producer job):

```
python3 experiments/usecases/component-composition/high_frequency.py sources --out experiments/usecases/component-composition/high-frequency-20261123/versions
python3 experiments/usecases/component-composition/high_frequency.py produce --tree /workspaces/store/trees/edit-loop-native --sources experiments/usecases/component-composition/high-frequency-20261123/versions --out /workspaces/store/trees/edit-loop-native/raw/m10-high-frequency-20261123
```

produce reuses versions.py:build and runtime.link.source_proposal. Only
USECASE invokes it. It builds the two requested component versions in the
existing producer path and writes pair.json/maps; no image/toolchain/Native
rebuild. Preserve all raw errors and actual flags/tier. Confirm the prepared
maps and Native/AOT resident bindings contain both distinct roots. A private
inlined helper is not evidence of two independently switched entries. If an
entry is absent or a trace call cannot bind, return that exact result; do
not silently substitute a different pair or strip the observation calls.

The frozen image has tracing and both __trace_printk/__trace_bprintk in the
compiled inventory. Actual tracefs availability and retained literal/call
binding are run facts. Start tracing before staging so all raw records are
retained, but mark the measured window only after setup and policy creation.

Use the existing guest and real-application setup/data disk; keep the same
configuration in the fixed-A control and the switching arm. Flat selected,
peer, stage-A and stage-B cgroups are disjoint. The selected nginx workers
inherit selected; trusted PostgreSQL/peer workers inherit peer. Enable mono
trace_clock, sched fork/exit and workqueue queue/execute-start/execute-end.
Also enable timer:hrtimer_start/expire_entry/expire_exit/cancel. probe.py
arms ITIMER_REAL/SIGALRM every100ms, so deferred expiry activity is exercised
even during cache-hot serving. The counter uses actual kernel expiry traces;
userspace delayed collection of an already-completed AIO is not counted as
a completion after the switch. Timer cancellation/restart retains its own
generation. Scope-owned completions and the subset owned by a paired outer
operation are separate counts; callback version inheritance remains open.
Record missing event files explicitly. Stream trace_pipe to retained output
and save per-CPU stats before/after, including overrun/commit-overrun/dropped.
Save any previous trace before clearing its ring. At setup, write markers
`M10V1 event=scope pid=TID scope=selected` or `scope=peer` for every cgroup
thread; fork events extend that placement. Unrecorded membership stays
unknown, never peer-zero. No FUSE, loop device or image build is needed.
Use controller.py --cycles 0 --fixed-seconds 80 for the fixed-A observation;
record each arm's actual start/end. Timing is descriptive, not a causal
performance comparison between windows of different actual length.

Load A and B once using the existing image-link binary in stage-A and
stage-B respectively, each holding a command waiting on its own FIFO. For
example (paths are guest-mapped existing artifacts):

```
/image-link --result /output/A.tx.json --jit-metadata --cgroup /sys/fs/cgroup/stage-A /A/image.tsv -- /bin/busybox sh /hold.sh /output/A.ready /run/release-A > /output/A.load.log 2> /output/A.load.stderr &
/image-link --result /output/B.tx.json --jit-metadata --cgroup /sys/fs/cgroup/stage-B /B/image.tsv -- /bin/busybox sh /hold.sh /output/B.ready /run/release-B > /output/B.load.log 2> /output/B.load.stderr &
python3 /controller.py --library /libcomponent.so --a-plan /A/image.tsv --a-log /output/A.load.log --b-plan /B/image.tsv --b-log /output/B.load.log --cgroup /sys/fs/cgroup/selected --cycles 2000 --hold-ms 20 > /output/policy.json
```

Map the committed hold.sh into the guest and create /run/release-A and
/run/release-B FIFOs before staging. Wait for both ready files. The hold
commands wait on those FIFOs until the controller/drain finishes; write a
release token to each afterwards. They perform no experiment logic. The
controller reuses exported rt_cgroup_rule_program/rt_kernel_rule_link/update
and the existing libcomponent/libbpf BTF/program APIs. It compiles nothing.
Pass an already built libcomponent.so and its existing shared libraries,
not build_library or an auto-building default. Staging loaders retain their
programs; the controller opens their real IDs from `loaded` records and uses
the image.tsv target names to read current Native BTF IDs. One cgroup rule
contains both versions and the two functions. Two policies select1/2;2000
cycles yield4000 successful update/rollback transitions, without relinking
or recompiling thousands of objects. Their result markers name every error.

Start selected and peer probe.py instances in their respective cgroups
with --seconds covering setup/window/drain, --interval-ms 1 and --timer-ms 100. Use identical
probe settings in the fixed-A control. After window_end, allow the declared
2-second drain, save stats/kernel/application records, release both staging
FIFOs, and retain their complete restoration receipts. Every observed work
completion keeps its queue generation; reused work addresses are not joined
across unrelated executions. Completion after a fully bracketed transition
is counted; mere overlap is not a proved crossing.

Host report command (data only, --dry-run supported):

```
python3 -m verifier.tools.componentizer.effects.switch_records --input /path/witness.trace.gz --input /path/selected-probe.jsonl.gz --input /path/peer-probe.jsonl.gz --trace-stats /path/trace-stats/after --expected-cpus 4 --out results/m10-high-frequency/report
```

Retain per-CPU files at trace-stats/after/per_cpu/cpuN/stats. The checker
reads overrun, commit-overrun and dropped-events counters for all four CPUs;
missing or nonzero counters leave capture coverage open. Retain the before
snapshots and any raw LOST-event lines too. Report mixed operations/paired-operation denominator,
other-scope entries, incomplete/orphan/unknown records, demonstrable spanning
operations, deferred completions crossing transitions and all update return
codes. Control latency distributions and overlapping probe completion gaps
are separate; neither is relabelled an all-CPU stop. The latter and deferred
callback version inheritance have explicit open fields unless independently
observed. Never claim success from an empty stream. All summaries stay
standalone and report only; image-link and the queue remain unchanged.

Return maps/sources, exact guest commands, complete output, report/counts
and CC/LD/AR counts through Git. Host preparation/check jobs have0/0/0;
the two explicit producer jobs record their actual component compilation
separately. The paper stays frozen. Run Native/AOT arms on the one existing
image at a time in phobos, with no additional Workspace image or source tree.
