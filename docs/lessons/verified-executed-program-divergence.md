# The verifier checked a different program from the one executed

A verdict for substituted values, missing calls or removed loop edges does not establish safety or Linux equivalence for the original program. Recording a future restoration obligation does not implement the restoration.

## What happened

On 2026-09-18 [8f53c072](https://github.com/eunomia-bpf/ebpfos/commit/8f53c072) found 144 pointer-copy sites holding zero in the verifier request. [b751ac4e](https://github.com/eunomia-bpf/ebpfos/commit/b751ac4e) corrected which artifact ran: the successor interpreter read the original copies from `successor-code.bin`, while the upstream JIT compiled the substituted request. Neither observation established equivalence. The proposed Python range analysis admitted `r3 *= 0; r2 += r3; if r2 == 0`, even though the verifier could fold the branch using the substituted zero. [0868e10c](https://github.com/eunomia-bpf/ebpfos/commit/0868e10c) deleted that analysis; [f793b0c2](https://github.com/eunomia-bpf/ebpfos/commit/f793b0c2) withdrew the claimed 1096→1859 instruction advance. The honest run, `results/upstream-jit-soundfix-kvm-20260918/`, stopped at 1106 instructions ([ab95956e](https://github.com/eunomia-bpf/ebpfos/commit/ab95956e)).

On 09-19 [ad2b770d](https://github.com/eunomia-bpf/ebpfos/commit/ad2b770d) found no runtime consumer for any of twenty `publication_requires_*` restoration fields. [8d6e7142](https://github.com/eunomia-bpf/ebpfos/commit/8d6e7142) measured 6,309 projected calls and only 476 real calls in the request. These are contemporary audits, not current compiler measurements.

The earlier [September 8 v55 repair](https://github.com/eunomia-bpf/ebpfos/blob/07c9c475/results/upstream-jit-busybox-compiler-20260908-real-pointer-loads-v55/repair-evidence.md) restored 3,192 pointer loads that had substituted the containing object’s address for its loaded pointee, and removed 52 dependent traversal projections. A regression against preceding source failed as expected. Real four-vCPU KVM then rejected the actual credential write in alloc_fs_context: the credential load was scalar and the write failed after 483 processed instructions, despite QEMU exit zero. The [v56 record](https://github.com/eunomia-bpf/ebpfos/blob/9ee28726/results/upstream-jit-busybox-compiler-20260908-runtime-pointer-loads-v56/repair-evidence.md) retained two real 23-instruction loader bodies and 222 incoming calls, removing 209 frozen helper loads and eight direct slots; KVM still rejected the loaded allocation-info pointer’s offset-56 read after twelve instructions. Restoring source semantics can expose an earlier honest rejection and must not be scored as regression to a less correct compiler. Other projection families remained and no BusyBox result followed.

The whole [September 6 review](https://github.com/eunomia-bpf/ebpfos/blob/2c22453f63897fbbb1d607c30f1ec3fa21e32bfe/docs/tmp/20260906-verifier-semantics-review.md), removed with the route on [October 1](https://github.com/eunomia-bpf/ebpfos/commit/6c54c861), found producer/assertion references but no other consumers for the Python traversal/scalar-load restoration fields. The request explicitly recorded verifier_backedge_executions=0 and substituted scalar loads with zero; the compiler submitted those instructions to BPF_PROG_LOAD and exported their translated/JIT bytes. The finding therefore concerned certification of the projected request. The same document corrected an overbroad reading: kernel lower_kop_proof_regions/restore_kop_proof_regions did implement a distinct terminal KOperation backedge path, so the missing consumers did not establish that every restoration mechanism was absent. That path's full effect contract was unaudited there, and its reviewed checks showed no target-state-containment test. The review reported no new execution result or general safety proof.

## Root cause

The compilation path separated the verifier's subject from the runtime's subject. Its second range analysis disagreed with the real verifier. Inference: metadata stating an obligation made an absent implementation look more complete than it was.

The exact-field search was valid evidence about those producer fields, but could not establish the absence of unrelated kernel machinery. Inference: artifact separation hid both a real missing consumer and the risk of generalizing one search result beyond its actual subject. [Corrected review scope](https://github.com/eunomia-bpf/ebpfos/blob/2c22453f63897fbbb1d607c30f1ec3fa21e32bfe/docs/tmp/20260906-verifier-semantics-review.md).

## Options and trade-offs

Substitution cheaply reduces proof work but can remove source effects and invalidate the verdict. Restoring arbitrary original instructions after verification requires a sound argument the old route lacked; a private analysis adds substantial maintenance and is prohibited today. Faithful LLVM idiom lowering keeps the admitted code's behavior and the stock verifier's rules together, at greater compiler effort. Smaller units can reduce proof cost without substituting behavior, but their actual callees still need admission. No measured performance gain justifies divergent programs.

Binding hashes identifies bytes; it does not prove two programs equivalent. Actual canonical BPF with source loads, calls and edges makes the stock verdict address the executed behavior, at greater compiler/proof effort. A specialized instruction/proof contract requires its own complete semantics and soundness argument; existence of terminal restoration code cannot justify arbitrary traversal restoration. Searching every consumer of the particular fields is a useful bounded audit, while declaring all restoration absent would discard real machinery without examining it. Today's single-instruction KOperations and generic C++ lowering must satisfy [Design P1/P3/P4](../design.md); custom analyses or rewritten bytecode that hide structure remain excluded. No performance gain was measured by the audit. [Whole review](https://github.com/eunomia-bpf/ebpfos/blob/2c22453f63897fbbb1d607c30f1ec3fa21e32bfe/docs/tmp/20260906-verifier-semantics-review.md).

## Decision and rule location

[AGENTS.md](../../AGENTS.md) prohibits private verifier analyses and structure-hiding repairs; [design P2–P4](../design.md) requires automatic, statically safe, faithful compilation. The successor route is retired; general faithful pointer and loop lowering remains open.

## Notice it early

Follow the actual bytes from LLVM through load and execution. Test a call's writes and returns and a loop's full effects. Search for consumers of an obligation before treating its presence as implementation.

Trace the precise request fields to their actual consumers, then separately inspect other lowering/restoration mechanisms. Identify the instructions the stock checker saw and the instructions execution used. Name the unaudited contract rather than treating metadata or an exact-field grep as a semantic proof. [Historical correction](https://github.com/eunomia-bpf/ebpfos/blob/2c22453f63897fbbb1d607c30f1ec3fa21e32bfe/docs/tmp/20260906-verifier-semantics-review.md).

## Related lessons

[Successor verifier frontier](successor-verifier-frontier.md), [source-less admissions](source-less-admissions.md), [two pipelines](two-pipelines.md).
