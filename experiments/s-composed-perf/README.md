# Lane S: composed execution performance

Repository rules: [AGENTS.md](../../AGENTS.md). Architecture:
[design.md](../../docs/design.md). This experiment measures composed calls,
native/compiled path transitions and BusyBox command time in four-vCPU KVM.

## Linking

[`compose/link.cpp`](../../tools/componentizer/compose/link.cpp) resolves
compiled symbol declarations from supplied LLVM IR providers before native
import binding and BPF lowering. The existing whole-kernel splitter already
keeps same-IR direct-call closures together. The new linker covers separately
supplied source units and emits a call-site graph automatically. Both paths
use normal BPF subprogram calls inside a loaded root; compiled-to-compiled
edges do not pass through the native redirection mechanism. Composition
requires stock-verifier admission of the resulting root and closure, not
just separate admission of the inputs. Independent component state/epochs
are not merged. Arena compat safety is isolation, not verification.

```
sh experiments/s-composed-perf/check-link.sh .build/tools/s-composed-perf
```

Host diagnostic passed with Clang/LLVM 18.1.3: two separately compiled C
units linked; `s_entry -> s_mix` emitted a BPF subprogram relocation and
preserved the noinline callee. A mismatched return/argument ABI was rejected.
The scalar fixture is experimental code, not a hand-written replacement for
a Linux function. Host diagnostics do not establish execution.

## Measurement status

Native-call redirection is being implemented by lane R. The checkout at the
start of this experiment has no generic per-function substitution API, so
redirected-call cost and composed BusyBox time are not yet measured. Loaded
diagnostic probes are not substitutions. Native BusyBox time, direct-call
fixture execution and native call-graph boundary projections can be measured
independently; projected boundaries will be labelled as such.
