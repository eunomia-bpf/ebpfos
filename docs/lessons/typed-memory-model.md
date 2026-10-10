# Repeated narrow contracts signaled a memory-model gap

If each new source record needs another narrow write or pointer contract, the compiler may be adapting to a model that cannot express the intended in-place typed kernel memory.

## What happened

The 2026-10-09 [kernel-write design](../idioms/kernel-writes.md) and [U archive](../history/2026-10-10-u-imports-rounds.md) record optional writers, constructors, pointer markers, record links and targeted stock controls. The archive freezes new narrow contracts while testing the operator-approved typed-object memory model; the `init_rt_rq` pilot had a native run but zero eBPF cases after a wrong BTF name. [Implementation U](../implementation.md) assigns BTF-typed pointers, pointer-chain reads and L1 field authority as the deciding control. The original lessons explicitly calls this a model question.

## Stock control added on 2026-10-10

The [typed-memory control](../../tests/typed-kernel-memory/README.md) admits
ordinary typed pointer chains and a real per-CPU field write, but the same L1
field hook also admits scalar `7` into a pointer slot (six processed
instructions). The unsafe program was never executed and the candidate patch
was reversed. The upstream hook has neither the stored-value register nor the
current subprogram; field identity alone therefore cannot establish safe
pointer updates or per-function authority. Deprecated walked BTF pointers
also do not establish destination lifetime. Keep this as an open model problem,
not a new narrow contract or a union of functions' permissions.

The same raw archive preserves setup traps and their corrections:

- Reusing a NET-enabled L1 build for the NET-disabled canonical cohort changed
  BTF layouts. The final configuration hashes are identical; early missing
  field descriptions are not model verdicts.
- A generated global entry without a named BTF parameter made BTF loading
  fail. Libbpf silently retried without BTF, so load success did not prove
  global typed arguments. The corrected entry names `ctx`, and the diagnostic
  refuses a load whose BTF was discarded.
- Kernel IR's `override-stack-alignment=8` misaligned the native oracle's libc
  call and produced SIGSEGV before its first output. Removing that module flag
  for the separate userspace wrapper restored SysV alignment and 64 matching
  KVM outputs; source function instructions/layouts remain unchanged.
- Alignment one split an original GS eight-byte read into byte loads. Retaining
  the source object's alignment restored the full-width read. Exported JIT
  still calls the stock selector helper: helper typing is not evidence of a
  single-instruction KOperation.

Evidence: `results/u-typed-memory-20261010.tar.gz` (failed attempts, corrected
serial/verifier logs, configuration identity, full-width final BPF code and JIT
exports), retained `results/u-typed-memory-20261010/summary.json`.

## Root cause

Inference: local pattern coverage was growing around the same provenance and write-authority mismatch. The contracts’ scoped successes do not establish a general shared-memory model.

## Options and trade-offs

More narrow rules are practical for closed fixtures but increase effort and exclusions without necessarily preserving general Linux sharing. Broadly trusted memory is convenient and unsound without type, extent, lifetime and exact source writes. A coherent typed-object model with a small stock KVM control clarifies feasibility before compiler rollout; it fits P3/P4 and avoids copies, but acceptance and performance remain open.

## Decision and rule location

[Implementation lane rules and U memory-model task](../implementation.md) require the half-page rule and stock control; [design function/type authority](../design.md) remains the required property.

## Notice it early

When another contract repeats the same bounds/provenance shape, compare the actual stock pointer kind against the intended kernel object model. Do not count a prepared fixture as execution.

## Related lessons

[loaded pointer is scalar](loaded-pointer-is-scalar.md), [percpu delta](percpu-delta.md), [function type safety units](function-type-safety-units.md).
