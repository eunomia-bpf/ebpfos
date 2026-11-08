# A native tail prototype did not cover every caller storage domain

A decoded assembly write address and one native tail prototype do not establish how the tail's effects reach all source objects passed by the caller. Dropping other source identities could make a callback target set look closed while omitting reachable writes. [Refused scheduler control](../archive/experiments/sc-static-calls/native-write-footprint.md).

## What happened

The October 13 [fixed native scalar effects/CSV](../../experiments/p-asm-files/native-scalar-effects-20261013.md)
retains complete source-body accesses after import without projecting away any
caller storage domain. Fixed primitive footprints reduce 550 false writer
obligations across 57 scoped callers, while short buffers and callback overlays
remain possible writes. A host overlay control first placed its declaration at
the call itself; that declaration did not dominate the access. Moving the
source-view instruction before the call makes the intended refusal apply.
The failed and corrected controls are retained under
`results/p-native-scalar-effects-20261013/`. Forty-five host controls pass;
caller instructions remain identical. Other writers stay open and no new
admission or KVM result is claimed.

On 2026-10-10 [95b9d689](https://github.com/eunomia-bpf/ebpfos/commit/95b9d68906263d2aeca1001828a2e7c3c63842f0) decoded canonical `__switch_to_asm` in place and checked only its `__schedule` caller at instruction 625. Both arguments have complete 2,368-byte source domains containing BTF identities 228, 54422 and 54423; the tail prototype selects 54422. The C++ candidate refuses to discard the other identities. All product edits are withdrawn; effects and closed target sets stay unchanged. Raw `results/sc-native-write-footprint-20261010.tar.gz` retains `scoped.jsonl`, commands, diagnostic sources, build logs and the withdrawn patch. [Analysis and small CSV](../archive/experiments/sc-static-calls/native-write-footprint.md).

This is a host compiler diagnostic, with no KVM, verifier admission or differential execution. Existing WK `035509` APIC/clock ranks block 8,915/8,910 compiled closures; their overlapping counts are not predicted gains from this trial. [Recorded scope](../archive/experiments/sc-static-calls/native-write-footprint.md).

## Root cause

Knowing where MC instructions write does not justify their mapping onto every caller-side source type. The tail's selected prototype is narrower than the recorded source domains. Inference: keeping only the selected identity would understate effects and could falsely remove an unknown writer from target discovery; the refused candidate installed no such closure. [Actual domains and refusal](../archive/experiments/sc-static-calls/native-write-footprint-20261010.csv).

## Options and trade-offs

Keeping unknown effects preserves the unresolved Linux writes with no semantic substitution, but blocks target closure and adds no admission. Selecting one native BTF identity is cheap and lacks source-domain coverage. Retaining instruction writes independently of an unknown stored value can help analysis, but still needs a justified input/offset mapping for every possible source object. A faithful body or generic source-domain relation costs C++ analysis and context work before stock verification; it must preserve aliases and exact fields. A runtime fallback or invented no-write contract cannot supply the static proof. No runtime cost or speed gain was measured. [Design Compilation/Types/function-pointer calls/P3–P6](../../docs/design.md), [withheld trial](../archive/experiments/sc-static-calls/native-write-footprint.md).

## Decision and rule location

The candidate is withheld. [Function-pointer idiom](../history/idioms/function-pointer-calls.md) owns closed target/effect obligations; [Design function/type safety](../../docs/design.md) owns exact source write authority. [SC status](../archive/experiments/sc-static-calls/STATUS.md) retains the assembly/context prerequisite and zero gain, rather than using the footprint as a substitute body.

## Notice it early

Compare actual caller storage domains, native tail inputs and each transferred write before merging effects. Preserve multiple source identities and unknown writers when the mapping is unproved. Keep physical ABI compatibility, complete instruction decoding and effect coverage as separate questions. These are inferred review steps from the refused candidate, not newly executed controls. [Source/command record](../archive/experiments/sc-static-calls/native-write-footprint.md).

## Related lessons

[Unavailable callee effects](unavailable-callee-effects-keep-bindings-open.md), [source census authority](source-census-authority.md), [native caller address escapes](native-caller-address-escapes.md), [indirect calls](indirect-callx.md), [zero-gain probes](zero-gain-probes.md).
