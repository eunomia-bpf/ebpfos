# Native probe modules must use the test kernel compiler

The recorded failure or scope limit shows why native probe modules must use the test kernel compiler.

## What happened

On 2026-10-10 the prototype/archive lane recorded the following evidence. These are its reported observations; this lessons lane did not rerun the experiment.

The first PX1 module build forced LLVM against a GCC-built kernel. Kbuild
passed GCC-only flags (`-mpreferred-stack-boundary=3`,
`-mindirect-branch=thunk-extern`, `-fconserve-stack`) and Clang 18 rejected
them. Removing `LLVM=1` built the same source using GCC 13.3.0.

Evidence: `results/px1-rcu-20261010a/build.log.gz` (failure),
`results/px1-rcu-20261010c/build.log.gz` and `commands.json` (corrected run).
This is a native prototype build fact, not a BPF compiler limitation.
Rules remain in `AGENTS.md` (honest toolchain identities) and
`docs/implementation.md` (prototypes outside the product path).

## Root cause

Kbuild supplied flags from the GCC-built test kernel that Clang did not accept.

## Options and trade-offs

Forcing LLVM is convenient for compiler consistency but fails the native module build contract. Using the image toolchain is low effort and preserves its ABI; rebuilding the image with LLVM is a separate higher-cost baseline. This native setup does not fix BPF codegen or establish stock admission and changes no product performance claim.

## Decision and rule location

The existing rule remains in [AGENTS.md](../../AGENTS.md) (honest evidence and prototype scope) and [design.md](../design.md) (the relevant compilation, context, switching or performance property). The implementation detail above fixes or limits this diagnostic; it adds no admission policy.

Prototype work is listed in [implementation.md](../implementation.md); native/host controls do not establish compiled component execution.

## Notice it early

Record the actual image/module compilers and inspect rejected flags before changing source.

## Related lessons

[px2 wrapper module flags](px2-wrapper-module-flags.md), [prototype module toolchain](prototype-module-toolchain.md).
