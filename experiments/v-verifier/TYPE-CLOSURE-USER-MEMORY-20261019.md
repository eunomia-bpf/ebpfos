# User-memory closure continuation, October 19

The selector now retains storage named by Linux runtime-constant patch
sections. LLVM operands do not mention `USER_PTR_MAX` at its two inline-asm
read sites, so the earlier selection silently omitted it. The generic MC
dependency decoder now records allocated `runtime_ptr_*` / `runtime_shift_*`
sections; selection retains the actual source variable and its initializer
dependencies. The instruction and patch record remain unchanged. Actual
runtime-constant lowering still independently validates the instruction,
relocation and captured value. A discovered name supplies no value or pointer
authority, and missing storage still refuses selection.

This is **not a completed user-memory transfer pilot**. No original function
is newly admitted and no paired user-memory cases execute.

| Check on original configured source | Result |
| --- | --- |
| Old unconfigured diagnostic | Eleven unresolved assembly sites |
| Current production lowering with the recorded CPU features | Three unresolved sites: two runtime-constant reads and the protected `rep_movs_alternative` call |
| Complete source selection after storage repair | Two definitions, one original storage object; still refuses the missing `rep_movs_alternative` body |
| `check_zeroed_user` alone with repaired storage selection | Retains `USER_PTR_MAX`, but emission refuses the missing boot-captured value |

The last refusal matters: the actual source definition is mutable BSS,
`@USER_PTR_MAX = hidden global i64 0`. Linux sets it in
`arch_cpu_finalize_init`, then patches the instruction immediates once.
Neither zero, the placeholder `0x123456789abcdef`, a later mutable read nor a
guessed architectural limit implements that capture. The existing
[boot-capture lowering](../p-asm-files/runtime-capture-20261012.md) needs its
real initialization producer, which this small selection does not contain.
Its exact refusal is `runtime-constant patch site requires captured-value
binding: runtime_ptr_USER_PTR_MAX`. No usable BPF object is emitted.

The production pass also emits existing fault-load and access-window proof
operations. That is compiler output, not proof that a user address satisfies
their memory/context contracts. Even after the remaining machine dependency
and boot capture compile, admission and fault-prefix behavior remain to be
established. No native function import or prefix-losing helper substitution
is introduced.

Three positive extraction controls cover pointer/shift groups and transitive
pointer initializers. Two unrelated-section controls add no dependency; two
missing-storage controls refuse without selected output. The previous tool's
storage loss is reproduced, and the retained original source instruction and
LLVM module verification are checked. These are host compiler checks, not
Linux execution evidence. The C++ change is shared by the dependency inventory
and selector; Python only drives commands and reports results.

Source is canonical Linux `2d3e88d9fb7725029ffa85e56a6374b204d77a57`, LLVM
18.1.3. The configured diagnostic uses its recorded four-vCPU feature vector;
instruction declarations use frozen
`/workspaces/canonical/rt-single-record-20261018-03/vmlinux`. This combination
is compilation diagnostics only, not a newly executed guest configuration.
Raw evidence is `results/v-type-closure-refresh-20261019/`: `user-product/`
retains the initial missing-header failure, `user-product-final/` the repaired
build, `full-user-*` the configured production attempt,
`user-source-dependencies.*` the complete failed source selection, and
`user-limit-*` the selected storage and captured-value refusal.
`runtime-storage-controls-verified/` holds the final controls;
`compiler-source.zip` retains relative compiler headers and sources.
The adjacent [CSV](TYPE-CLOSURE-USER-MEMORY-20261019.csv) extracts results.
Failed direct full-module extraction and an aborted postprocessing attempt
remain in raw logs; neither reached a guest. The latter continued from
zero-byte failed emission into driver-only linking, then failed on a
`license` symbol/section collision. It supplies no source emission result.
All three continuation reports'
raw member paths are also retained in
`results/v-type-closure-refresh-20261019.tar.gz` after publication.

Remaining work is the real boot-state producer and complete machine closure,
then stock admission of the input-building driver and separate native/eBPF
KVM tests of success, partial copies, faults and destination bytes. The
read-side owner-construction obligation is likewise still open.
