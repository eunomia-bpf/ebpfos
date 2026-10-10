# The verifier checked a different program from the one executed

A verdict for substituted values, missing calls or removed loop edges does not establish safety or Linux equivalence for the original program. Recording a future restoration obligation does not implement the restoration.

## What happened

On 2026-09-18 [8f53c072](https://github.com/eunomia-bpf/ebpfos/commit/8f53c072) found 144 pointer-copy sites holding zero in the verifier request. [b751ac4e](https://github.com/eunomia-bpf/ebpfos/commit/b751ac4e) corrected which artifact ran: the successor interpreter read the original copies from `successor-code.bin`, while the upstream JIT compiled the substituted request. Neither observation established equivalence. The proposed Python range analysis admitted `r3 *= 0; r2 += r3; if r2 == 0`, even though the verifier could fold the branch using the substituted zero. [0868e10c](https://github.com/eunomia-bpf/ebpfos/commit/0868e10c) deleted that analysis; [f793b0c2](https://github.com/eunomia-bpf/ebpfos/commit/f793b0c2) withdrew the claimed 1096→1859 instruction advance. The honest run, `results/upstream-jit-soundfix-kvm-20260918/`, stopped at 1106 instructions ([ab95956e](https://github.com/eunomia-bpf/ebpfos/commit/ab95956e)).

On 09-19 [ad2b770d](https://github.com/eunomia-bpf/ebpfos/commit/ad2b770d) found no runtime consumer for any of twenty `publication_requires_*` restoration fields. [8d6e7142](https://github.com/eunomia-bpf/ebpfos/commit/8d6e7142) measured 6,309 projected calls and only 476 real calls in the request. These are contemporary audits, not current compiler measurements.

## Root cause

The compilation path separated the verifier's subject from the runtime's subject. Its second range analysis disagreed with the real verifier. Inference: metadata stating an obligation made an absent implementation look more complete than it was.

## Options and trade-offs

Substitution cheaply reduces proof work but can remove source effects and invalidate the verdict. Restoring arbitrary original instructions after verification requires a sound argument the old route lacked; a private analysis adds substantial maintenance and is prohibited today. Faithful LLVM idiom lowering keeps the admitted code's behavior and the stock verifier's rules together, at greater compiler effort. Smaller units can reduce proof cost without substituting behavior, but their actual callees still need admission. No measured performance gain justifies divergent programs.

## Decision and rule location

[AGENTS.md](../../AGENTS.md) prohibits private verifier analyses and structure-hiding repairs; [design P2–P4](../design.md) requires automatic, statically safe, faithful compilation. The successor route is retired; general faithful pointer and loop lowering remains open.

## Notice it early

Follow the actual bytes from LLVM through load and execution. Test a call's writes and returns and a loop's full effects. Search for consumers of an obligation before treating its presence as implementation.

## Related lessons

[Successor verifier frontier](successor-verifier-frontier.md), [source-less admissions](source-less-admissions.md), [two pipelines](two-pipelines.md).
