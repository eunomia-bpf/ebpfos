# F: per-function verifier experiment

Run `python3 experiments/f-per-function/run.py --out results/f-<run>`.
The arch port compiles unchanged `fs/eventfd.c`, `fs/pipe.c`, and
`drivers/block/brd.c`. The LLVM pass emits paired BPF objects for each
function materialized by the `-O2` front end. `closure` retains reachable
in-translation-unit definitions; `function` retains only the selected
definition. Each has one synthetic socket-filter entry that calls the selected
global BPF subprogram. Its zero arguments are visible to the stock verifier.
The probe loads programs but does not attach or execute them.

`results/f-current-kernel-20261001/` contains the four-vCPU KVM run on the
repository's Linux 7.1.8+ image. `per-function.tsv` has one row per mode and
function, with first failure, verifier instructions processed when available,
and generated ELF instruction count. `guest.log` is the raw libbpf/verifier
output; `aggregate.json` holds counts. `results/f-final-20261001/` repeats the
objects on upstream Linux 7.1.8. LLVM is Ubuntu clang 18.1.3.

Of 64 materialized functions per mode, four verify in either mode. Five per
mode reach the verifier and fail on argument/pointer types; 55 stop before
verification, chiefly on unresolved kernel imports. Twenty-seven closure
objects are larger, up to 1,621 BPF instructions versus a maximum 433 in
per-function mode, but none of those 27 reach the verifier. This experiment
therefore does not isolate closure size as the reason for rejection. It tests
verifier admission only, not component semantics or takeover. No arena safety
claim follows; arena compat would provide isolation, not verification.
