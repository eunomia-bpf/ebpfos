# Keep external declarations in component imports

Component discovery omitted a direct dependency whenever the called LLVM
function had no body in the image. It also omitted declared methods from the
imports of their operations-table component, although their table bindings
correctly recorded `defined: false`. The resulting list could describe a
component as having fewer imports than its actual source calls. This step
repairs dependency reporting in the LLVM analysis used by `Components.discover`
and `rt components discover/list`; it adds no new command, verifier, loader
check or call-path work.

The generic rule retains every ordinary external callee of each member and
every declared method in its component's `imports`. `declaration_imports`
identifies this subset. LLVM intrinsics remain compiler operations rather than
symbol imports. Defined callees, membership, dominance, inline holders and
entry points retain their existing behavior. A declared import is an
unresolved dependency, not a verified provider, a closed target set, write
authority or a staged native version built from source.

The complete frozen image contains 650 direct call sites to external
declarations. The ranked `call-classes.csv` also records 32,837 assembly sites,
3,468 indirect sites, 60,344 defined direct sites and 726,929 intrinsic sites
(including debug intrinsics); no alias call sites occur. Assembly and indirect
calls were already reported as open, while the external direct class was
missing from imports. This is a static count of IR sites, not observed calls
or verifier failures. Assembly, mutable static-call bindings and open indirect
targets remain separate obligations; recording their trampoline symbols does
not close them.

The paired whole-image result adds 840 import entries across 162 of 1,484
components, with 360 distinct declaration names. The component granularities
overlap: these totals are not 840 distinct calls or newly admitted functions.
`results.csv` separates eight operations components/23 import entries, two
syscall groups/two entries, 115 source objects/428 entries and 37 subsystem
groups/387 entries. `affected-components.csv` records each affected group and
its actual symbols. For example, `fair_sched_class` now records its four
static-call trampoline dependencies; declared `ftrace_stub` methods also remain
visible instead of disappearing from imports.

Every component field except the import list and its new subset is unchanged.
All 34,170 function records, bindings, members, entry points, indirect counts
and assembly counts compare exactly between the fresh baseline and candidate.
Both frozen cohorts retain every name: 3,707/3,707 and 1,997/1,997, with zero
losses or gains in `frozen-names.csv`. These are discovery/binding-name results,
not source-body compilation or BPF admission. Kconfig image discovery is not
repeated in this pair; its configured-host control exercises the same import
rule alongside make expansion, included files, generated objects and failed
directory isolation. No Kconfig feature-count change is claimed.

The host controls compile real Clang IR and cover a private helper's external
call, a declared table method, a syscall's external call, exclusion of an
unused declaration and an intrinsic, and command/library listing of the same
imports. The full component discovery suite retains its sharing, inline-copy,
2,000 graph-oracle trials, Kbuild and type-user controls. Its final count and
verdict are extracted into `validation.csv`. The host test startup also builds
the shared compiler prerequisites; that setup time is not a discovery or
runtime measurement. No KVM run, kernel link or execution claim is made.

Diagnostics were written under `results/rt-component-imports-20261028-01/`:
paired catalogs, compiler logs, source snapshots, counters and extraction
records. The first comparison to the oldest published catalog fails because
that catalog predates current discovery changes: it has 1,512 components
rather than the current 1,484, although both have 34,170 function records.
Its differing unit/build fields are not attributed to this patch. The fresh
baseline is compiled from the current source with call-site counters only,
and its catalog supplies the causal comparison; the candidate is run through
the actual command. No image analysis is repeated to repair that report.
An initial dependency snapshot includes a relative `..` spelling; the corrected
snapshot normalizes and deduplicates all 15 repository paths before archiving.
`source.csv` and `config.json` retain source and compiler identities. The
prepared candidate catalog is kept under
`/workspaces/rt-inputs/component-imports-20261028/` for subsequent RT work.
Raw diagnostics are eligible for immediate retirement after this analysis and
its CSVs are pushed, as required during disk pressure. No output above 1 GB is
created and every committed CSV is below 1 MB.

The component library and BPF-object interface are unchanged. General source
and shared-type checks, owned layouts, complete final inline/entry integration,
nested tables, direct table assignments outside the supported creation hooks,
protocol accept/socketpair and scheduler-class binding remain unfinished.
Zero Linux components become newly replaceable and no Linux-source BPF
admission is added.

The implementation is published as `f5cff2a56b`; the concurrent operator
clarification `d911a9d93c` is merged in `7dadd97854` with the shared checkout's
foreign edits preserved. `publication.csv` records both published RT commits.
The clarified packaging rule is one program per entry point, with internal
members as global subprograms and static fallback counted separately. Aligning
the existing component-object loader and packager with that rule is the next
RT task; this metadata repair does not claim to implement it.
