# An entry-name substring replacement changed an integer type

Replacing an entry-name fragment throughout C++ source can also change unrelated type identifiers. This orchestration error prevented the harness from compiling, so it must remain distinct from a compiler transformation failure, verifier rejection or guest result.

## What happened

On 2026-10-10, [afffaf21](https://github.com/eunomia-bpf/ebpfos/commit/afffaf2118fcf533eaf1601e352286ed8de87dbe) published the failed attempt and the separate corrected KVM comparison.

While adapting the [ordinal-width prototype](../experiments/proto/archive/loops/bpf-loop-paired-ordinal-width/README.md),
a Python substitution of `t32` with `n32` also matched the substring in
`uint32_t`. The C++ harness then failed with unknown type `uinn32_t` before
any KVM execution. [The diagnostic extract](../experiments/proto/archive/loops/bpf-loop-paired-ordinal-width/failed-build.csv)
records return code 1 and zero guest runs. Original source snapshots and
compressed compiler output remain in
`results/proto-bpf-loop-paired-ordinal-width-20261010/`.

Restoring `uint32_t` allowed a separate completed run. When adapting fixture
entry names, restrict replacement to the intended identifier prefixes or
explicit names and review the source difference. A compile failure caused by
orchestration is a host diagnostic, not a verifier rejection. Both attempts
are cited in the prototype analysis; raw is retained until that analysis and
its adjacent small extracts are pushed.

## Root cause

The substitution matched character sequences rather than the intended entry identifiers. The literal diagnostic and retained source snapshots establish the changed type; they do not imply a bad BPF object. [Failure data](../experiments/proto/archive/loops/bpf-loop-paired-ordinal-width/failed-build.csv).

## Options and trade-offs

Explicit entry-name or identifier-prefix edits cost little orchestration work and preserve unrelated C++ types. Unrestricted replacement is shorter but caused this observed failure. A full syntax-aware renamer would offer broader coverage at unnecessary effort for these few fixture names; product transformations already belong in C++ LLVM passes. None changes Linux runtime semantics or stock-verifier rules, and no performance improvement was measured. Keeping the actual failed source and rebuilding the corrected harness fits [Design compilation and measurement](../../docs/design.md) and keeps the native/BPF control honest.

## Decision and rule location

The corrected fixture source and [prototype runner](../../experiments/proto/archive/loops/bpf-loop-paired-ordinal-width/run.py) retain the intended names and `uint32_t`. [CONTRIBUTING.md](../../CONTRIBUTING.md) owns truthful build/execution scope. No compiler rule or new gate follows from a harness rename.

## Notice it early

Inspect the source difference after changing fixture names, then compile the harness before launching a guest. Record return code and zero guest runs for this attempt; attribute the later comparison to its separate run.

## Related lessons

[Workload label replacement](workload-label-replacement-changed-library-identifier.md), [wide paired-loop ordinals](px2-wide-paired-ordinal-keeps-frame-and-states.md), [prototype symbol collision](prototype-posix-link-name-collision.md).
