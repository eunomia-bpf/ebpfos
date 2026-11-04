# proto-bpf-loop-four-outline-dispatch-20261010

Raw: `results/proto-bpf-loop-four-outline-dispatch-20261010`. Date, storage and raw availability: [inventory](INDEX.md).

This bounded fixture compares inline record dispatch with an ordinary separately verified global function at the same remainder-last bound 40. Clang/LLVM 18.1.3 emits BPF v3 with the saved overflow flag. Real KVM uses the canonical October 6 Linux 7.1.8 `#10` image and unchanged stock verifier rules/work limits.

The [admission CSV](proto-bpf-loop-four-outline-dispatch-20261010.admission.csv) keeps both loads and their actual work/state statistics. Inline dispatch exhausts processed work; the ordinary global-function form admits. Saved BPF checks for the admitted form and separate native/oracle checks agree. No BPF execution or JIT result is attributed to the rejected inline form. Ordinary compiler function boundaries change what the stock verifier checks; the result does not establish a universal pruning cause, generic Linux rewrite, WK delta or performance improvement.

The original CSV retains compiler inputs, generated-code observations, checker outputs and execution summary. Final fixture values and unchanged inputs remain bounded checks rather than an intermediate-effect, concurrency or fault proof. This review ran no compiler or guest.

CSV extracts: [proto-bpf-loop-four-outline-dispatch-20261010.001.csv](proto-bpf-loop-four-outline-dispatch-20261010.001.csv), [proto-bpf-loop-four-outline-dispatch-20261010.admission.csv](proto-bpf-loop-four-outline-dispatch-20261010.admission.csv).

Reader inspection version: 9.
Table format revision: 2.
