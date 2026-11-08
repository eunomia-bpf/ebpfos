# Original pending-signal writer: preparation and context refusal

Select original `recalc_sigpending_tsk` from WK's completed open-boundary
BusyBox table. Preserve its exact byte-sized atomic flag update and derive
its source field contract before verification. Prepare private SYSCALL
versions without executing them outside Linux's signal lock. Submit the
actual TRACING replacement entry; on its real refusal, compiled C reverses
the unpublished preparation and preserves the eight live component journals.

The existing BusyBox components still switch, including a held direct VMA
member. Separate native Linux is the differential oracle. New signal cases
check standard-signal coalescing, realtime multiplicity, empty-queue errors,
pending bits and restored masks. Both guests label this candidate's observed
execution `original_native`; private admission supplies no replacement credit.

```sh
python3 archive/experiments/rt-component-runtime/native-entry/run.py \
  --busybox-anon-member --context-tool /tmp/rt-random-context-fixed \
  --source-group results/rt-busybox-vma-20261014-04/source.bc.gz \
  --out results/NEW-REGRESSION
python3 archive/experiments/rt-component-runtime/native-entry/run.py \
  --busybox-pending --context-tool /tmp/rt-random-context-fixed \
  --source-group results/rt-busybox-vma-20261014-04/source.bc.gz \
  --out results/NEW-RUN
python3 archive/experiments/rt-component-runtime/native-entry/extract_pending.py \
  --run results/NEW-RUN --regression results/NEW-REGRESSION \
  --out /tmp/NEW-TABLES
```

Rebuild the context tool as in [random-README.md](random-README.md). The runner
builds the common C++ source-contract tool with its complete local include
snapshot; the other eight components retain their previous compiler recipe.
Python orchestrates and reports; C++ uses libbpf's C API for transport and
observations. Loading, preparation ownership and inverses execute in verified
compiled C. No new KOperation, native registration or verifier rule is added.

[Analysis and CSVs](pending-analysis.md) retain actual verdicts and limits.
Source layouts remain unchanged; all-user migration and rollback stay open.
