# BusyBox pipe-write slice, 2026-10-02

This is a retained report snapshot. Current whole-image admission is tracked by [WK](../wk-whole-kernel/STATUS.md); earlier pilot, fixture or native-route results do not establish end-state closure coverage.

## Recorded result

The matching Clang/LLVM 18.1.3 image has SHA-256
`9870e391b582e2a6ba4a70cee0811765c89538a20da444fb248817737dae056d`.
In a real four-vCPU KVM guest, `busybox sh -c 'echo EBPFOS | cat; cat /hello'`
printed `EBPFOS` and `hello from the initramfs`. The function-graph tracer,
rooted at `ksys_write`, captured the pipe write from `echo`. All four CPU
trace buffers reported zero overruns and drops. Raw console and complete
graph: `results/m2-busybox-slice-20261002/`; reproducible capture:
`experiments/m2-busybox-set/trace-slice.sh`.

This is the **complete ftrace-visible call tree for that one pipe write**,
in entry order (indentation is call depth). Inlined and uninstrumented calls
are outside ftrace's view. Status comes from the latest complete same-image
1,021-function run, `results/m2-busybox-percpu16-20261002/full-local/coverage.tsv`.
The reason column is that run's first preflight stop; a named callee is in
the extracted direct-call closure, and a blank class means the exact x86
form has no classified KOperation yet.

## Open problems and evidence

The recorded scope restrictions, failed attempts and unresolved dependencies remain in the full record. Admission changes require WK; execution claims retain their original KVM scope.

Recorded raw evidence: `results/m2-busybox-slice-20261002/`, `results/m2-busybox-percpu16-20261002/full-local/coverage.tsv`, `results/m2-busybox-constant-callbacks-20261002/full/coverage.tsv`.

[Full technical record and rounds](../../archive/history/2026-10-10-m2-busybox-set-rounds.md#slice).
