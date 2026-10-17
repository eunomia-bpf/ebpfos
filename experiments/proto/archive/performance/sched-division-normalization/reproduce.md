# Reproduce without timing

Read the exact retained RT inputs listed in `identities.csv` in place. No
canonical IR, BTF, native ELF or image is copied. Build small derived objects:

```
python3 experiments/proto/archive/performance/sched-division-normalization/run.py --out results/<fresh> --stage build
```

The earlier wide-division builder reconstructs the baseline and inlined
divider. Its host arithmetic setup is diagnostic only. The new builder compiles
the32-bit normalization helper, inlines it through the same checked recurrence
shape, applies the unchanged complete-product matcher to both versions, and
emits BPFv3 with LLVM18.1.3. Product code remains unchanged. Later P BPFv4/U
source changes are not silently substituted for this retained comparison.

Run `--stage dump --form composed` and `narrowed`; then `--stage math --form
native`, `compiled` and `old`. Run at most two guests concurrently, with fresh
guest directories. The old and new BPF arithmetic fixtures each compare both
quotient and remainder against the separate native x86 DIV oracle. The first
4096 records systematically cover all32 normalization counts; total65536 cases.
Both standalone arithmetic objects use Clang's default BPF target without an
explicit CPU option; their full-result code sizes are separate from the
explicit BPFv3 quotient-only component. Three invalid-input controls retain
the error status and untouched outputs.
These are scalar arithmetic checks, not scheduler-state execution.

```
python3 experiments/proto/archive/performance/sched-division-normalization/run.py --out results/<fresh> --stage switch --form narrowed
python3 experiments/proto/archive/performance/sched-division-normalization/report.py --out results/<fresh>
```

The switch uses RT's existing BusyBox controller, no hit observers, and its
single publication/rollback journal. The code-dump loader does not invoke the
source body. It additionally reads ordinary BPF/JIT line-info through libbpf's
C API to expose compiler source attribution. No JIT or verifier is replaced.
The report commits small CSVs, full selected native/JIT/caller instructions,
all machine edits, normal admissions and functional results. Complete raw
logs/code remain compressed until analysis and extracts are pushed.
