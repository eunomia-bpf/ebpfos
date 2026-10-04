# Component linking

Rules: [AGENTS.md](../../../AGENTS.md). Integration and measured limits:
[LK](../../../experiments/lk-component-linker/STATUS.md).

`link.cpp` extracts one member set from source LLVM IR before native-import
lowering. A member's body occurs once in the object, remains a non-inlined BPF
subprogram, and retains its source signature. Members default to global;
`--static-members symbols.txt` selects caller-context verification for members
whose independent global verification fails. ELF visibility is explicitly
default: libbpf otherwise demotes hidden globals to static, including Linux IR
definitions. The linker updates debug linkage to match the selected policy.
Members without source debug
signatures are refused instead of producing apparently global ELF functions
without the BTF needed for independent checking. Referenced data remains IR
for the existing state lowering; outside functions remain imports. This is not
a native-state rebinding mechanism. Run P/U and the ordinary BPF backend on the
result; linked admission still requires the stock verifier.

```sh
sh tools/componentizer/component_link/build.sh .build/lk-component-linker/link
.build/lk-component-linker/link --input source.bc --members members.txt \
  --entry component_entry --out component.bc --graph calls.tsv
```

`members.txt` contains exact LLVM function symbols, one per line. Repeat `--entry`
for every existing component entry; their original program sections are preserved.
`--entry-debug` adds missing BTF/debug metadata for generated `int(void *)`
entries, including call locations, without changing member instructions.
Without entries, output is callable member IR
for S's entry generator, not a loadable program. `--scalar-diagnostic` instead
generates a syscall carrier with selector plus five scalar arguments and a
scalar output. `--scalar-entries` generates a separate diagnostic entry per
selected member. Both refuse pointers, aggregate signatures, varargs, or more
than five arguments; it is not a live Linux-object route. `--inventory` reports
which requested members this diagnostic can call without altering signatures,
and native linkage/address-taking/inside and outside direct callers. These
fields let the real-argument route generator distinguish component entries
from internal members before extraction. Entry selection is independent of
measured global/static member verification policy.
Do not infer ownership from successful linking or synthetic invocation.

One component object holds one program per entry. A global member is verified
once **per loaded program**, against its BTF signature. Libbpf places one copy
of each reachable member in each entry's program, regardless of the number of
call sites. `--layout layout.tsv` reports those entry closures for direct calls;
unresolved indirect calls still need I's dispatch lowering. ELF body counts do
not establish loaded duplication. The KVM probe records actual kernel function
info and JIT sizes. `experiments/lk-component-linker/report.py` compares measured
per-entry copies with a shared extension export and chooses the faster option
for that measured member; other members remain unmeasured.

`--stub-imports symbols.txt` emits a typed global placeholder instead of the
listed import's body. It supports integer or void return types, retains the
source BTF signature, and reports `compiled_import_stub` call edges. A stub is
not a fallback implementation; bind all placeholders before publishing an
entry. Stub generation supports initial target loading, but cannot make stock
freplace accept extension-to-extension calls or implement dynamic cycles.

When `--native-addresses` and `--native-btf-functions` are supplied, exact
outside calls get U/I's one-target native-import metadata. The existing dispatch
pass must lower these to counted native transitions. Missing native BTF remains
an unresolved import; no replacement value or uncounted boundary is generated.

`--component-imports mapping.tsv` maps an outside source symbol to a generated
typed L1 bridge symbol, preserving its BTF signature in `.ksyms`. The member
body is absent from importers. This mapping runs before native lowering and
removes original-body purity assumptions across replaceable dispatch. Members
cannot simultaneously be imports; indirect/address-taken uses are refused.
The approved executable path and actual-image type/version checks are in
`experiments/lk-component-linker/{import-bridges.py,package-plan.py,route.py}`.
The bridge delegates to the native caller's epoch-safe component entry.

`plan.py` consumes M3's manifest and a cohort coverage table. It refuses
ambiguous owners, missing/ambiguous BTF prototypes, and unequal or unknown
shared read/write or callable interface type versions. A matching function
prototype alone cannot bind different object layouts. It reports
dependency-first SCC order for the
full candidate graph. Its historical importer-relink list describes the
freplace experiment; the approved L1 path rebinds the exporter handle instead.
SCCs are a proposed stub-first schedule, **not implemented dynamic cycles**.
The current manifest is a discovery inventory, not an exclusive ownership proof.

The diagnostic `loader.c` loads a selected export as a stock extension and binds it to one or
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
loaded program. Multiple exports mean multiple entry programs, with measured
per-entry duplication. Arbitrary multi-level dynamic graphs and cycles remain
unsupported by stock freplace. L1 admission also rejects an extended program
(`ebpfos_check_program`, `is_extended`); attaching first and then publishing a
fresh importer therefore requires package-wide extension leases. The current
loader does not implement those leases or epoch publication. The design now
specifies the handle-bound L1 entry for general cross-component calls.
The real-argument multi-entry compiler and atomic L1 package runner are now in
`experiments/lk-component-linker/route.py` and `bundle-runner.c`. They reuse R's
typed accessors and BusyBox oracle. A measured two-export package replaces,
refuses stale publication and rolls back without reinstalling its native entry
routes. General BPF import binding, cycles and stateful upgrades remain pending.

Host diagnostics: `sh test-link.sh` and `python3 test_plan.py`. KVM reproduction
and the admission-only cohort driver are in `experiments/lk-component-linker/`.
