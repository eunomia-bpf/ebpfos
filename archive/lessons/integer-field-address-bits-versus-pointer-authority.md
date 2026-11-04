# Integer-field address observations needed value transport

An argument whose address bits are only recorded in declared integer fields does not need a readable pointee contract for those observations. Requiring one rejected an otherwise expressible Linux body; treating every integer store as such an observation would instead erase pointer-field, padding and write-authority obligations.

## What happened

On 2026-10-10, [05f8da2a](https://github.com/eunomia-bpf/ebpfos/commit/05f8da2aa3f0adf9cc0283e2976ae81742e8e004) added a C++ terminal for complete declared integer fields and nested fixed arrays at constant displacements. The [analysis and CSV](../../experiments/v-verifier/INTEGER-FIELD-OBSERVATIONS-20261010.md) identify one measured candidate among WK `073245`'s 91 reference-size failures: `bpf_image_ksym_init`. Its baseline reproduces the unknown-size refusal after five processed instructions; the changed Linux body independently admits in scoped canonical stock KVM after fifteen. That diagnostic entry was never executed; a stale nonzero errno alongside successful rc does not change the verdict.

Separate native/eBPF KVM guests compare 4,096 pairs over six output words, with zero differences and 3,297 distinct returns. Three construct/capture/observe exports independently verify; the final fixture processes 53 instructions. Two earlier loaded fixtures execute zero BPF cases because they select the wrong root. Host controls retain six positive profiles, fifteen exclusions, 480 matching field/effect pairs, one producer evaluation, extraction, changed-descriptor rechecks and repeat behavior. LLVM 18.1.3/BPF v3 and actual guest identities remain in the CSV. Raw `results/v-integer-observations-20261010.tar.gz` retains every attempt. No containing WK delta, pointer-read/writer/per-CPU change or typed-store kernel patch follows. [Exact outcomes](../../experiments/v-verifier/INTEGER-FIELD-OBSERVATIONS-20261010.csv).

## Root cause

The numeric argument classifier lacked a terminal for storing observed bits into a source integer member. The source conversion supplies a value, while the separately retained destination pointer supplies the memory contract. The compiler now distinguishes those roles through the declared field graph. Inferring arbitrary pointer authority from integer-valued IR stores would be unsound; the published exclusions keep pointer members, unions, padding, partial fields, bitfields, const/annotations, atomics and reconstructed addresses outside the rule. [Implemented field walk](../../tools/componentizer/idioms/integer_field_observations.h).

## Options and trade-offs

Keeping the argument as a sized pointer is conservative but blocks this numeric-only use. Converting every stored pointer-derived integer to a scalar tail is simpler but ignores source member meaning and subsequent address uses. Proving exact field/width/displacement and every argument use costs compiler analysis and negative controls while reusing the existing scalar transport. Both original stores, caller evaluation and logical linking prototype stay intact; destination safety is still checked. This fits [Design P2/P3/P4](../../docs/design.md) without a native helper or verifier change. The measured admission is local; runtime performance and whole-image gain remain unmeasured.

## Decision and rule location

[integer_field_observations.h](../../tools/componentizer/idioms/integer_field_observations.h) supplies a terminal consumed only by [address_value_arguments.h](../../tools/componentizer/idioms/address_value_arguments.h). The [tagged-pointer idiom](../history/idioms/tagged-pointers.md) owns the numeric observation argument; [Design](../../docs/design.md) retains source write authority and logical component types. Pointer-read analysis and the held typed-store rollout remain separate.

## Notice it early

Follow every executable use of the address value, then inspect the declared destination field rather than the IR store type alone. Include nested arrays, aliases, untouched pointer members and producer effects, along with partial/padding/annotated/reconstructed negatives. Check the actual independently safe export and executed-case count before crediting a loaded fixture.

## Related lessons

The [October 13 VMA path check/CSV](../../experiments/v-verifier/VMA-REAL-CALLERS-20261013.md)
finds a related nullability refusal: the required-memory proof rejected all
pointer-to-integer uses, including parent/color address stores after a mandatory
input access. Accept only stored bits and constant bit operations in this use
walk; retain refusals for numeric comparisons, returned bits and reconstructed
addresses. This changes an input requirement, not the separate stored-value
proof or whole-image non-null inference. Callback 151 clears `mem_or_null` but
then rejects the scalar parent reload; callback 152 and the enclosing-object
caller still fail. The generic family compares 2,048 separate-native pairs
with zero differences; baseline rejects. Its first runner invocation used the
source name instead of the emitted BTF name, so admission alone executed no
BPF cases. Original VMA admissions remain zero.

The same saved three-object check distinguishes the callers from the diagnostic
entry: callback 151 fails at instruction 12 after loading the integer parent
word at 9; callback 152 fails at 12 after loading its child from `PTR_TO_MEM`
at 10. Neither reaches rotate. The existing pointer/tag KOperation returns its
supplied pointer unchanged; its scalar mask cannot establish a pointer from
either reload. A nonzero branch is insufficient. The adjacent VMA CSV records
these exact instructions from the retained KVM log; no new execution or
admission is claimed.

[Narrowed numeric displacement](narrowed-alignment-displacement.md), [numeric storage refusal](numeric-code-storage-origin.md), [mixed-plugin helpers](mixed-plugin-inline-helper-interposition.md), [typedef widths](debug-typedef-width-follows-base.md), [global execution attribution](global-verification-attribution.md).

The [October19 alias follow-up/CSV](../../experiments/v-verifier/ENTRY-OBJECT-ALIASES-20261019/analysis.md) exposes an integer read interpreted through an overlapping pointer member. `can_change_pte_writable` loads a volatile64-bit page word and tests bit0;the verifier sees an untrusted-or-NULL `list_head` pointer at that load and rejects the AND. Source `_compound_head` sends a zero tag through the original-page arm. An extra NULL trap on that word would change that source branch;the pointer/null diagnostic alone cannot justify it. The rejection remains,with source widths,volatility and the later reconstructed-address obligations intact. This is a recorded representation barrier,not an accepted scalar-read or lifetime proof.

The [October25 stack-flag replay/CSV](../../experiments/p-asm-files/change-stack-flags-20261025/analysis.md) extends the existing integer-field terminal to fixed stack objects with agreeing complete source declarations or whole-object assignment markers. It preserves every store and all destination obligations; pointer fields, qualifiers, atomics, padding, partial fields and field-only debug markers do not establish this local layout. The real try_to_unmap_one flags input then reaches its body and a scoped checked retry, both still refused. A whole-object barrier keeps the representative record intact after the first fixture was correctly refused for fragmented allocation descriptions; its final control admits and compares 4,096 native/eBPF KVM pairs. Current argument-storage controls separately retain existing unowned pointer copies and numeric byte-storage rules; those broader destinations do not relax this new stack-field terminal.
