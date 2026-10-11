# A replacement helper inherited an enclosing entry's return restriction

## What happened

The [active helper prototype](../../experiments/proto/active-helper-rebind/README.md)
on Linux 7.1.8 #63 admitted a global BPF helper returning a nonzero 64-bit
scalar but refused its `freplace` extension with `-22`. The extension processed
six instructions; at EXIT its R0 range was 8589934592–12884901887, while the
verifier required `[0, 0]`. Raw:
`results/proto-active-helper-rebind-20261011-01/compiled/extension-verifier.log.gz`;
[admission extract](../../experiments/proto/active-helper-rebind/admission.csv).
The extension never executed in that attempt.

## Root cause

The fixture assumed the replaceable helper's scalar prototype alone determined
the extension's return permission. The observed image also imposed the target
program's raw-tracepoint return rule. This is a defined nonzero scalar rejected
by context, distinct from an unreadable return register or a returned stack
pointer. It does not establish that every program type or Linux version has
this restriction.

## Options and trade-offs

For this diagnostic, both helpers return zero and write the full result to a
shared field. The unchanged verifier then admits the extension after eight
processed instructions, and the final separate native/compiled KVM matrices
match. That changes the fixture's result channel and introduces shared storage;
it measures neither an overhead advantage nor a generic Linux function lowering.
Arbitrary source return values still need a compatible entry/call ABI and
semantic preservation. Weakening the verifier's return check would conceal
the real contract and is prohibited.

## Decision and rule location

[Design P3/P4/P5](../design.md#required-properties) and
[AGENTS.md](../../AGENTS.md#safety-invariant) own admission, source equality and
replacement. Only the prototype changes; no product rule or kernel patch follows.

## Notice it early

Admit the extension separately before claiming the original helper's admission
covers it. Record the enclosing program type and exact R0 refusal.

## Related lessons

[Defined return register](probe-defined-return-register.md),
[Void subprogram return](void-subprogram-return-register.md).
