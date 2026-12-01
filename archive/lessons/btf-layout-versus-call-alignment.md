# Equal BTF layouts did not establish a native call convention

A size-and-offset type comparison is not always enough to establish a callable machine ABI. Layout-identical aggregates can carry alignment requirements missing from BTF and therefore use different argument or return placement.

## What happened

On 2026-10-06 [176cca97](https://github.com/eunomia-bpf/ebpfos/commit/176cca97) found that the old native-boundary model accepted BTF-identical layouts with different register/MEMORY, hidden-return or stack-padding conventions. The repair conservatively rejected ambiguous placements and added nested over-alignment/stack-padding controls. Its historical four-vCPU KVM run reported all twelve new cases and lifecycle regressions passing, with old-image diagnostic failures retained and no unsafe signature invoked. Raw: `results/s-record-alignment-20261006.tar.gz`; [the retained performance/runtime archive](../history/retired-archive/history/retired-experiments/s-composed-perf/README.md) describes that removed architecture.

Earlier that day, [44c47edf](https://github.com/eunomia-bpf/ebpfos/commit/44c47edf) found the same missing-information problem in bitfield containers: a naturally aligned eight-byte record nested at byte one of a packed record selected registers although native code passed it in memory. Actual Clang IR and libbpf showed layout-identical natural/packed records with different argument and return ABIs. The old KVM model accepted the argument but the regression stopped before an unsafe substituted call; return divergence was host evidence only. Conservative container-alignment classification retained definite supported cases and refused ambiguity. Nine four-vCPU KVM model cases passed (five positive, four deliberate refusals), with unchanged 985/1,031 coverage and no attributed BusyBox gain. Raw: `results/s-bitfield-native-20261006.tar.gz`; [complete report](https://github.com/eunomia-bpf/ebpfos/blob/44c47edf/experiments/s-composed-perf/README.md#reject-btf-ambiguous-bitfield-call-conventions-2026-10-06).

Native lease/argument bridges are retired. This workstream did not repeat the historical controls, and they establish no end-state component admission or speedup.

## Root cause

The boundary model treated BTF member layout as complete ABI information, although alignment affected native calling placement and was absent from that representation.

## Options and trade-offs

Trusting size/offset equality is cheap but can misbind a call. Refusing ambiguous native signatures preserves safety with lower historical coverage; retaining exact LLVM DataLayout/calling-convention facts costs compiler/linker effort and can resolve supported cases. Recreating native argument helpers is excluded. For the current compiled path, P2/P4/P5 require matching actual source/physical ABIs and type users, while the stock verifier checks the resulting BPF interface. No runtime performance improvement follows from the historical model repair.

## Decision and rule location

[Design Compilation and loading/linking](../../docs/design.md) own real type/ABI agreement; Not part of the design removes native bridges. [CONTRIBUTING.md](../../CONTRIBUTING.md) preserves the historical result without restoring its runtime.

## Notice it early

Include nested over-aligned aggregates, packed bitfield containers and hidden-return cases when testing type compatibility; compare actual LLVM ABI placement, not only printed BTF fields.

## Related lessons

[bpf call abi](bpf-call-abi.md), [stale pointee layouts](stale-pointee-layouts.md), [native caller bridges](native-caller-bridges.md), [debug type recovery](debug-type-recovery.md).


## Actual scalar record registers, 2026-10-14

The [native value-register report/CSV](../../experiments/v-verifier/NATIVE-VALUE-REGISTERS-20261014.md)
finds 11 actual optimized entries in the 55-callee census whose scalar-only
records occupy integer registers. Full unsigned debug fragments must cover
those same bit positions; pointer members, incomplete fragments and unsupported
physical shapes remain refused. The entry calls the unchanged actual body;
534 original definitions compare equal. Source BTF alone did not describe
this native call ABI. The subsequent compiled-global address/packet passes
also rewrote two native import prototypes: `.ksyms` declarations must keep
their matching-image C interface. The corrected family matches 4,096 separate
native records, but all 21 scoped roots retain blockers; containing WK gains
remain pending.

## INTEGER-record encoder and depth controls, 2026-10-19

The [P whole-class entry repair/CSVs](../experiments/p-asm-files/integer-record-entry-20261019/analysis.md)
found that plain `pahole -J` encoded the floating negative as BTF INT.
The independent Clang SysV signature still used floating registers and caught
the fixture error. Encoding with `--btf_gen_floats`, as Linux Makefile.btf
already does, retains FLOAT and the refusal; production BTF was not rewritten.
The same control initially used a nonzero union-member offset (the existing
[union-builder trap](btf-union-members-start-at-zero.md)); both failed attempts
remain raw under `results/p-integer-records-20261019/`. Forty-two synthetic
controls, eleven actual Clang layouts and 36 existing wrappers pass. Depth counts
records before descending, preserving the old 17-wrapper acceptance and
18-wrapper refusal. Classifier parity alone is insufficient: compare the
frontend's actual physical argument/result ABI and the target encoder's
structured BTF. Native ABI family execution remains distinct from named
eBPF-body execution.

The expanded negative found an eight-byte outer record containing two packed
three-byte elements: the first element's fields align, but the second
element's 16-bit field is unaligned. Clang passes it through memory while the
initial recursive classifier admitted one INTEGER register. The final rule
checks repeated-element stride modulo derived alignment;
`record-parity-stride-first.json.gz` retains the observed false acceptance.
No intermediate candidate was executed. A resume also retained the shared
image builder's existing-output refusal; use a fresh image output directory
when reusing compiled native objects.
