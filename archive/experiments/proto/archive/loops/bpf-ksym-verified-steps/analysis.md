# Measured answer

The unchanged generic LLVM cut admits the actual `bpf_ksym_find` at 434
processed instructions and its sixteen-step group at 497. Both are named
independently verified globals. The unsplit control rejects at instruction
56 after 70 processed instructions with an infinite-loop diagnostic. All
retain the 1,000,000 limit; no verifier, product or KOperation changes.

Separate native/eBPF KVM completes 5,184 original native snapshot calls,
2,592 observed native histories and 5,184 transformed comparisons, zero
errors. Independent lookup/history expectations, final complete source
bytes, results and ordered prefixes agree. The transformed comparisons retain
300,044 ordered reads. Histories change 564 answers, discard 1,584 tentative
positive answers, and expose 6,912 retry/43,096 descent edges. Every single-step
phase count matches those edges; grouped pending counts equal total taken
backedges divided by sixteen. Empty and odd-selected roots, inclusive ends,
unsigned queries and wrapping sequence changes are included.

The descent cut retains the already-read non-NULL child, full sequence,
copy-dependent displacement and query. The retry cut resumes before a fresh
sequence and root sample, replacing any tentative answer. Both cuts occur
after predecessor PHI stores. The [README](README.md),
[boundary CSV](boundaries.csv) and [saved-state CSV](saved-state.csv) give
the exact blocks and twenty-word record for U. This is a new static compiler
measurement; the prior native NMI prototype supplied no BPF load/execution.

Compressed evidence:

- `results/proto-bpf-ksym-20261013-preflight/`: one canonical function,
  original source field offsets and 24-byte root layout; no KVM run.
- `results/proto-bpf-ksym-20261013-01/`: emitted IR/objects and native host
  link failure because source and fixture both define `bpf_tree`; no KVM.
- `results/proto-bpf-ksym-20261013-02/`: frozen C++/reader/controller/cut,
  compiler logs, emitted IR/BPF, owned KVM commands, image hash, both serial
  outputs, three verifier logs, oracle histories and complete comparisons.
  Native fixture binding changes only the global declaration; both original
  and observed function bodies compare byte-identically with the failed
  setup. A first extraction assertion included four trailing writer-control
  cells as trace events. The corrected reader uses the explicit trace count
  and separately verifies the controls; both extractor versions and failure
  log remain. It reparses the same guest outputs with no new execution.

[measurements.csv](measurements.csv), [cases.csv](cases.csv),
[native.csv](native.csv), [native-edges.csv](native-edges.csv) and
[attempts.csv](attempts.csv) retain small extracts. Every CSV is below 1 MB.

LLVM is 18.1.3/BPF v3. The existing dirty GCC 13.3.0 Linux 7.1.8 #63 image
has SHA256 `af0d0727a7a349ad748a572d518170f3f7cd8d576e17fcf53aabe1145a167e39`;
it differs from WK's current L1 image. The native empty compiler barrier is
retained; BPF diagnostic read calls preserve tested ordering without a new
machine operation. Scripted root updates do not establish real concurrent
RCU/NMI lifetime, typed live-object admission or compiled runtime completion.
Original WK admission gain and live BusyBox gain remain zero.
