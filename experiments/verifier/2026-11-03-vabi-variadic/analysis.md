# Retained variadic source bodies

## Question and repair

Can an available variadic C implementation pass through the ordinary compiler
and verifier instead of losing its body at extraction and immediately needing
an unavailable Native tail/effect contract?

The shared extractor retains exact direct variadic definitions as
`available_externally` bodies. The existing SysV integer/pointer specializer
now runs before x86-to-BPF retargeting. It replaces a direct call with the same
body and actual fixed operands, materializing the source register/overflow
areas. Unknown, interposable and unsupported calls retain their original
symbol boundary. This adds no wrapper, runtime check or function-specific
annotation, changes no verifier permission, and grants no memory/effect
contract to an external callee.

The previously disconnected specializer needed two emission repairs: internal
function symbols must remain present for stack-size records, and specialized
BTF must retain the actual linkage name and named fixed parameters. Only actual
operand bytes initialize the argument areas; missing operands and promoted-int
padding receive no fabricated initialized-byte facts.

## Setup and focused result

Both guests use the same retained minimal validator image with kernel fix
59b5faca14a6b39f40b6755859fdf054d98d8d44. The unchanged Native C oracle and
existing `native_varargs_fixture.c` exercise GP and stack arguments, six/eight
named formals, copied lists, promoted signed/unsigned integers and pointers.
The baseline uses the ordinary original source body and earlier lowering;
the candidate also goes through per-root extraction and specialization.
This is a focused mechanism control, not a canonical-cohort admission count.

| Population | Before verified / trusted | After verified / trusted | Execution result |
| --- | --- | --- | --- |
| Existing variadic fixture, one root | 0 / 1 | 1 / 0 | Both arms: 4096 inputs, five fields, zero mismatches |

The host extraction regression passes, including lazy/eager parity and the
interposable-provider boundary. The final existing KVM test passes and now
requires normal verification and successful BTF loading. Early attempts found
missing function symbols and invalid unnamed BTF parameters; their failure
logs remain in raw history. Separate final output directories prevent old
trusted-retry files from being mistaken for the final normal load. A transient
pytest argument/config setup failure receives no validation credit.

## Whole-class replay and limits

All 2638 distinct canonical `native_variadic_abi` roots are selected, including
`bpf_fmt_stack_mask`. The matched baseline and candidate compiler inputs differ
by the generic repair. Both arms use the same frozen source, Native49 type
image, source/config layout, constants-only providers and validator. Current
foreign declaration-debug drafts are excluded from both extractor snapshots.
The preparation and original-verdict class replay are still running; no
whole-class verified gain is claimed yet. The focused fixture adds no canonical
root and does not change the recorded 2042/21236 whole-image measurement.

Clearing the variadic boundary need not verify a caller: fixed downstream
Native calls such as `vsnprintf` still need their actual contracts. The deciding
load owns the tier; diagnostic retries only explain rejected loads. Pipeline
failures and actual compiler failures will remain explicit in the class join.

VERIFY currently owns read-only Native body import/effect work; VPOINTER owns
scalar storage/provenance recovery. Those mechanisms are not duplicated here.
The remaining call-side dynptr refusals cannot be bypassed by treating opaque
carrier words as pointer or resource capabilities.

Superseded frozen-compiler preparation was stopped after its inputs were
replaced by the matched arms. Removing 7885 regenerable files reclaimed
1219608576 allocated file bytes; its command/partial receipts remain compressed
under the raw result directory. Current named replay inputs were preserved.
