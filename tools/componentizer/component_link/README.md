# Component linking

Rules: [AGENTS.md](../../../AGENTS.md). Integration and measured limits:
[LK](../../../experiments/lk-component-linker/STATUS.md).

`link.cpp` extracts one member set from source LLVM IR before native-import
lowering. A member's body occurs once, remains a global non-inlined BPF
subprogram, and retains its source signature. It also updates the debug linkage
of source-static members, so BTF marks them global. Referenced data remains IR
for the existing state lowering; outside functions remain imports. This is not
a native-state rebinding mechanism. Run P/U and the ordinary BPF backend on the
result; linked admission still requires the stock verifier.

```sh
sh tools/componentizer/component_link/build.sh .build/lk-component-linker/link
.build/lk-component-linker/link --input source.bc --members members.txt \
  --entry component_entry --out component.bc --graph calls.tsv
```

`members.txt` contains exact LLVM function symbols, one per line. `--entry`
selects an existing generated carrier. Without it, output is callable member IR
for S's entry generator, not a loadable program. `--scalar-diagnostic` instead
generates a syscall carrier with selector plus five scalar arguments and a
scalar output. It refuses pointers, aggregate signatures, varargs, or more
than five arguments; it is not a live Linux-object route. `--inventory` reports
which requested members this diagnostic can call without altering signatures.
Do not infer ownership from successful linking or synthetic invocation.

When `--native-addresses` and `--native-btf-functions` are supplied, exact
outside calls get U/I's one-target native-import metadata. The existing dispatch
pass must lower these to counted native transitions. Missing native BTF remains
an unresolved import; no replacement value or uncounted boundary is generated.

`plan.py` consumes M3's manifest and a cohort coverage table. It refuses
ambiguous owners, missing/ambiguous BTF prototypes, and unequal or unknown
shared read/write type versions. It reports dependency-first SCC order for the
full candidate graph and the importers requiring relinking after replacement.
SCCs are a proposed stub-first schedule, **not implemented dynamic cycles**.
The current manifest is a discovery inventory, not an exclusive ownership proof.

`loader.c` loads a selected export as a stock extension and binds it to one or
more compatible import stubs. Callers must first validate the manifest binding
with `plan.binding`; the C API compares the actual source and target BTF
function types and the kernel verifies the extension. This matters because
stock freplace accepts some scalar-width conversions that this component
contract refuses. Structural pointer contracts require manifest layout-version
checking; the loader accepts nominal struct pointers and rejects unsupported
signature kinds. The API deliberately makes no graph/epoch-publication claim.

Stock freplace cannot extend another extension and does not provide link-update
for this link type. An export's extension entry can be shared by multiple
importers; a whole multi-export component is not thereby callable as one shared
loaded program. Arbitrary multi-level graphs, cycles, independently replaceable
multi-export components, and epoch-safe importer relinking need an architecture
that the allowed stock mechanism can express. Do not silently duplicate member
bodies into an extension per export or collapse ownership components to conceal
these limits.

Host diagnostics: `sh test-link.sh` and `python3 test_plan.py`. KVM reproduction
and the admission-only cohort driver are in `experiments/lk-component-linker/`.
