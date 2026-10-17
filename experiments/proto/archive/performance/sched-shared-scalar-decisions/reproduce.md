# Reproduction without timing

Read the retained RT component/native ELF/image in place, using `identities.csv`.
No canonical IR, BTF or image is copied. Build the two focused variants:

```
python3 experiments/proto/archive/performance/sched-shared-scalar-decisions/run.py --out results/<fresh> --stage build
```

The preceding normalization builder reconstructs the exact baseline; its
older host/model binaries are setup diagnostics, not new selection evidence.
The new C++ pass transforms four helper select pairs before the existing exact
loop-recognizer inlines it. The complete-product rewrite is unchanged. LLVM18.1.3
emits BPFv3 for both component variants and both new standalone arithmetic
fixtures, avoiding the preceding default-target fixture's separate ISA scope.

Run `--stage dump --form narrowed` and `shared`, then `--stage math --form
native`, `base` and `shared`. Run at most two guests concurrently, with fresh
guest directories. The controller compares both result words on65536 identical
deterministic inputs, including all normalization counts0–31 and three invalid
controls. Separate native code uses the original x86 DIV operation. These are
arithmetic comparisons, not a real Linux scheduler-state differential.

```
python3 experiments/proto/archive/performance/sched-shared-scalar-decisions/run.py --out results/<fresh> --stage switch --form shared
python3 experiments/proto/archive/performance/sched-shared-scalar-decisions/report.py --out results/<fresh>
```

The dump loader never invokes the source body and reads ordinary JIT/BPF bytes,
BTF source-line addresses and admissions. The report dumps native body/callees
and complete original caller functions, verifies their call-site bytes, compares
all unaffected component code after direct-call normalization and records every
machine edit. RT's BusyBox controller uses its existing one journal and zero
hit observers, then restores native. No duration/repeat/timing commands are used.
Raw build logs, verifier outputs, code, arithmetic records and group entries
stay compressed until the analysis and small CSVs are pushed.
