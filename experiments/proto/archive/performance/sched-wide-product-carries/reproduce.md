# Focused reproduction

Read the retained RT paths in `identities.csv` in place. Do not copy the
canonical component, BTF, native ELF or image. Build products are small derived
objects in the specified raw directory. The existing divider prototype supplies
the exact baseline and inlined divider; its standalone host/math build is only
setup, not evidence of another scheduler timing run.

```
python3 experiments/proto/archive/performance/sched-wide-product-carries/run.py --out results/<new-run> --stage build
```

Run `--stage dump --form baseline`, `carry`, `inline` and `composed`, then
`--stage math --form native`, `compiled` and `transformed`. Run at most two
KVM guests concurrently. Each command needs a fresh guest work directory.
`compiled` runs the directly written formula; `transformed` runs legacy partial
products rewritten by the very same LLVM matcher used for the scheduler.
The initial direct-form fixture used the filename `math.bpf.cpp`; it is retained
as `direct.bpf.cpp` here, so debug filename identity changes on reproduction.

For the existing RT group protocol:

```
python3 experiments/proto/archive/performance/sched-wide-digit-division/run.py --out results/<new-run> --stage switch --form composed
python3 experiments/proto/archive/performance/sched-wide-product-carries/report.py --out results/<new-run>
```

No source body is invoked by the code-dump loader. Arithmetic execution uses
ordinary syscall-type BPF test-run, without repeats or duration. Separate native
and compiled guests use identical deterministic scalar inputs and compare both
output words, not just checksums. This is an arithmetic differential, not a
scheduler-state differential. The RT switch uses its existing BusyBox workload,
no hit observers, and closes its rollback journal. No timing commands are used.

The raw directory retains compressed build logs, complete verifier logs, BPF
and JIT bytes, full native and caller disassemblies, arithmetic records, switch
entries and the derived build work. All CSVs here are at most1MB. The report
checks unaffected functions after normalizing direct-call relocations; only the
source body and load-driver map addresses may differ within each comparison.
