# A BPF section name can collide with a global symbol

The recorded failure or scope limit shows why a BPF section name can collide with a global symbol.

## What happened

On 2026-10-10 the prototype/archive lane recorded the following evidence. These are its reported observations; this lessons lane did not rerun the experiment.

LLVM 18 rejected a variable named `license` placed in section `license` as an
already-defined symbol. Renaming the variable `_license` left the GPL section
unchanged and compiled. Raw: `results/proto-code-quality-20261010/failed-license-codegen.gz`.
The prototype fixture uses separate names; this is an assembler namespace fact,
not a verifier rejection or a change to the source function.

## Root cause

The assembler saw the section and global variable under the same symbol name.

## Options and trade-offs

Renaming the fixture symbol preserves the license section and semantics with negligible effort. Renaming or removing the section could change loader policy. No source-function, verifier rule or performance change is needed; this is a prototype namespace defect.

## Decision and rule location

The existing rule remains in [AGENTS.md](../../AGENTS.md) (honest evidence and prototype scope) and [design.md](../design.md) (the relevant compilation, context, switching or performance property). The implementation detail above fixes or limits this diagnostic; it adds no admission policy.

Prototype work is listed in [implementation.md](../implementation.md); native/host controls do not establish compiled component execution.

## Notice it early

Compile a minimal fixture and inspect the first assembler error before blaming the verifier.

## Related lessons

[prototype module toolchain](prototype-module-toolchain.md), [assembly backend residue](assembly-backend-residue.md).


The earlier [October 5 preemption-binding setup](../history/data/lk-preempt-binding-20261005.tar.gz.md) retained the same section/global-name collision: host assembly reports `license changed binding to STB_GLOBAL` and `symbol 'license' is already defined`. The saved corrected fixture names its variable `lk_license` while retaining the `license` section and GPL contents. Its failed-attempt extract keeps this initial preparation failure separate from expected assembly-refusal controls and later stock fixture execution. This is the same assembler namespace problem, not a verifier rejection or a new product transformation.
