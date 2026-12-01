# Encoded assembly bytes need the decoder's actual refusal

Assembly byte directives can emit real instructions without the parser's
instruction callbacks. A generic parse failure then conceals the actual
unsupported operation and misdirects compiler work.

## What happened

On 2026-10-10, [3be84b8d](https://github.com/eunomia-bpf/ebpfos/commit/3be84b8d64a43934cc53468e88473fd61025fbe4)
retained LLVM 18.1.3 object-decoder refusals for byte-encoded instructions.
The [encoded-refusal record and CSVs](../history/data/p-encoded-refusals-20261010.tar.gz.md)
and [owner extract](../../experiments/p-asm-files/encoded-refusals-20261010.csv)
identify `delay_halt_tpause` and the corrected `sha256_blocks_phe` selection.
Their requirements now name TPAUSE and XSHA256; both still need effect lowerings
and stop before code generation. Raw: `results/p-encoded-refusals-20261010.tar.gz`.

The scoped old/new intermediate outputs remain equal; the change identifies missing compiler work without implementing either operation. Encoded instruction, truncated-byte and unknown-entry controls pass as host diagnostics. No KVM or admission result follows. A diagnostic should preserve the actual failing decoder attempt when emitted bytes, rather than source mnemonics, supply the instruction stream. The separate [template-entry lesson](mc-refusal-versus-template-entry-opcode.md) covers a supported first instruction masking a later refusal; the [local function-ID lesson](function-unit-ids-follow-the-input-module.md) covers this run's initial wrong-body selection.

## Root cause

The recording parser sees source instruction syntax, while the object decoder
sees emitted instruction bytes. These are different observation surfaces.
The actual failed lift had metadata that the later residual query discarded
when its source parser returned no instructions. The cited C++ patch preserves
the decoder's opcode, reason and locked flag without inventing an opcode when
decoding or entry-state proof itself failed.

## Options and trade-offs

Keeping a generic parse error is cheap but obscures the real failure cluster.
Recognizing exact byte strings duplicates the decoder and risks wrong semantics
for prefixes or truncated streams. Reusing the actual failed MC attempt costs
metadata plumbing and preserves source behavior with no execution change.
Implementing the missing operations is separate work requiring exact effects,
stock-checkable lowering or per-instruction KOperation proof. P1–P4/P9 in
[design](../../docs/design.md) requires generic compilation and honest failure clusters;
this diagnostic change measures no runtime speed or verifier gain.

## Decision and rule location

`decodedInlineRefusal` in
[the C++ requirement analysis](../../tools/componentizer/plan/asm_inline_requirements.h)
retains the failed lift's diagnosis. Its
[host controls](../../tools/componentizer/plan/test_asm_mc_refusal.py) keep encoded,
truncated and unknown-entry cases separate. Missing instruction semantics remain
open; [CONTRIBUTING.md](../../CONTRIBUTING.md) owns honest failures and unchanged limits.

## Notice it early

Compare recording-parser output with emitted bytes and the failed decoder
attempt. Include byte directives, locked prefixes, truncated input and missing
entry facts before treating a generic parse error as an unsupported mnemonic.

## Related lessons

[Later failed instruction](mc-refusal-versus-template-entry-opcode.md),
[input-local IDs](function-unit-ids-follow-the-input-module.md),
[exact-text assembly rules](exact-text-assembly.md).
