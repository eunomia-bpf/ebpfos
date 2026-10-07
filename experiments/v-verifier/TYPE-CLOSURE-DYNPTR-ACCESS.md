# Full-window adjusted pointer access, 2026-10-07

The compiler now retains the scalar offset bound across private descriptor
reloads. The complete original `bpf_dynptr_init`, `bpf_dynptr_set_rdonly`,
`bpf_dynptr_adjust` and `bpf_dynptr_data` closure admits with unchanged stock
verifier rules and limits. **2,048 paired KVM cases, forty-word states and
448 adjusted-view byte reads match separate native source execution, with
zero differences.** The original 64-byte backing and `64 - base` logical
window remain. No kernel or verifier change is involved.

## Compiler change

[`private_scalar_ranges.cpp`](../../tools/componentizer/idioms/private_scalar_ranges.cpp)
analyzes a disposable copy of a private, acyclic direct-call closure. LLVM
inlining and SROA recover stored scalar values in that copy; analysis markers
observe each original simple integer load in every copied caller context.
KnownBits, LazyValueInfo and actual dominating source comparisons supply
common facts. The emitted source bodies and ordinary calls remain separate.

For the adjusted offset, independent bounds only establish `base <= 15`
and `start <= 64`, allowing the sum up to 79. The generic affine rule instead
uses `start <= end <= size` and `size = 64 - base` to recover a maximum of
64. It expands arithmetic only where unsigned LLVM ranges prove no wrapping,
retains source-refined select/PHI relations and redundant flag masks, and
leaves unsupported expressions independent. Checked analysis arithmetic
rejects overflow. Every copied load context contributes to the bound.

Known zero bits become identity masks after the original loads. Where an
exact common maximum is tighter, an identity remainder `value % (maximum+1)`
exposes that scalar range. The offset load uses `% 65`. All defined source
values already lie between zero and 64, so this preserves the exact value.
There is no new source guard, runtime admission test, pointer-producing
cast, native import, bytecode rewrite or increased allocation. Original
field storage widths, neighboring bytes, volatile observations, null checks,
error paths, layout and named bodies remain intact. This is a private
caller-context rule, not a new public export contract.

The same source test with coarse zero-bit recovery is retained as a control:
stock rejects the returned byte load with `invalid access to map value,
value_size=80 off=135 size=1` after 2,940 instructions. The exact range repair
admits the whole six-body program. Its source size checks ensure the final
one-byte view is within the 64-byte backing; empty one-past views are observed
by identity only. Stock admission checks the actual complete map allocation.

## Execution and validation

Inputs are the same sixteen initial offsets, sixteen operation profiles,
live/NULL backing, two byte patterns and writable/read-only groups as the
[descriptor transition pilot](TYPE-CLOSURE-DYNPTR.md). The closure's own
constructor creates every descriptor and its own read-only setter marks the
second group. No Linux body is rewritten. The adjuster returns 704 successes,
1,152 `-EINVAL` and 192 `-ERANGE`. All 448 non-NULL final one-byte views are
actually dereferenced. Their byte values also match the independent source
backing-byte formula. All 64 backing bytes and both descriptor/payload guards
remain observed on every input.

Both native original x86 IR and compiled BPF execute in separate four-vCPU
KVM guests. The identical object also admits in the canonical source image.
The unchanged M2 closure/source-body/execution join passes, recording all
four source functions and no external source dependency.

Host regression checks 8,192 original/lowered inputs and zero differences,
with coupled maximum 64 versus independent maximum 79, wrapping arithmetic,
opaque writers, address publication, public entries, volatile/atomic loads,
uninitialized evidence and repeat-pass behavior. Host checks are compiler
diagnostics; the execution claim comes from KVM.

## Identities and retained evidence

Source Linux: `2d3e88d9fb7725029ffa85e56a6374b204d77a57`; LLVM 18.1.3;
source IR SHA `d391012a6ba403eb27fae7e187634b678f07a3567e3f0176e1e3df291d356fea`;
frozen source BTF SHA
`2148e80a7b616c354403f1642b1d9ed0cb7375e8c6755ccb689601545fdd0798`.
Execution image SHA
`7ed994436eaea0a6cc4859b5eb10d71cccf3710da2972cf20d7b70f3b094821b`;
release identifies `48cdc97851709d4851015923566107d7a905c752`, stock verifier
source SHA `54413fe458bf1b579af78b76415fb27935aab82f41e4c794847dce63da1bb8b1`.
Canonical admission image SHA
`b068d04e3e74e261e0965cd01ffe4f54b0ce3c3b590388b64130ab5476a0cba3`.
Object SHA: `728d9438d2a5d7fff5577064df86fbd926dd475bad42abdf64c4ae23cfef398a`.
Both admissions process 5,542 instructions, limit 1,000,000, maximum ten
states per instruction, 408 total and 214 peak states.

| Raw archive | SHA-256 | Checked payloads |
| --- | --- | ---: |
| `results/v-dynptr-full-access-20261007.tar.gz` | `5d23b0b06fb3f723a4755743be2cd4e404d75c2195846a8bbeebf591f8ba4b6f` | 57 |
| `results/v-dynptr-full-access-canonical-20261007.tar.gz` | `e575be590956e26367e528f3b0f121202b721f8d367c0bbcc158de0ec0f0ba66` | 9 |
| `results/v-dynptr-full-access-20261007-control.tar.gz` | `312f0b1fb3b6be2871e1aeea579502fafdd31edc6f0276acb9fa04dd26ded722` | 53 |
| `results/v-private-scalar-coupled-tests-20261007-final.tar.gz` | `aa2d9643137a47e37839163c8875e413a120b41d211d484891fdec8dcfa936c7` | 13 |

All compressed payloads were read back and compared with their originals.
Raw commands, source/closure IR, final compiler source, object, native/BPF
logs, verifier output and states remain in these untracked archives.
`results/v-dynptr-full-access-join-20261007.json` records the unchanged join;
`results/v-dynptr-full-archives-20261007.json` records compression.
The final source recheck reproduces exactly the admitted/executed object.

This adds no new source functions: **V remains 23 admitted/running source
functions, eight traced; paired cases increase from 40,000 to 42,048.**
Successful class (a)/(b)/(c) counts remain 0/0/0; the composed coarse-range
control is 0/1/0. General public exports, non-LOCAL alternatives, lifetime,
concurrency and broad rollout remain unproved. RCU and user-memory closure
pilots remain outstanding. No all-eBPF boot is claimed.
