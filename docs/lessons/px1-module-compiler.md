# Native probe modules must use the test kernel compiler

The first PX1 module build forced LLVM against a GCC-built kernel. Kbuild
passed GCC-only flags (`-mpreferred-stack-boundary=3`,
`-mindirect-branch=thunk-extern`, `-fconserve-stack`) and Clang 18 rejected
them. Removing `LLVM=1` built the same source using GCC 13.3.0.

Evidence: `results/px1-rcu-20261010a/build.log.gz` (failure),
`results/px1-rcu-20261010c/build.log.gz` and `commands.json` (corrected run).
This is a native prototype build fact, not a BPF compiler limitation.
Rules remain in `AGENTS.md` (honest toolchain identities) and
`docs/implementation.md` (prototypes outside the product path).
