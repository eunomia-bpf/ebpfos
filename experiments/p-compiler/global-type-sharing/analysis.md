# Share immutable type graphs for every mapped source object

## Question

Can the existing UNITS reader avoid accumulating cloned global debug types while
retaining exact extracted inputs, source contracts and warm compilation reuse?

## Setup

The matching rung-2 Source command ends with its `units` child killed by SIGKILL9.
A exits 1; no preparation/export/B runs. The source parent drains its independent
work and retains partial results. IMAGE records the reader near 19 GiB RSS and
a cgroup `oom_kill` change from zero to one. A concurrent catalog is also observed;
there is no demonstrated introducing compiler regression or exclusive causal
attribution. The original input, successful units, logs and shared cache remain.
The failure is a resource interruption, not an emission or native-tier decision.

Inspection finds a generic growth path in the existing `SharedTypeMetadata`:
function/closure types are seeded as shared immutable nodes, but metadata later
mapped from referenced globals and native declarations is not seeded. Recreating
distinct debug types in the source LLVMContext retains those nodes beyond the
extracted module's lifetime. Fresh-context serialization stabilizes output bytes
but does not free these earlier source-context clones.

The same helper now accepts every `GlobalObject` and seeds the existing global
and native-declaration mapping paths. Its immutability test is unchanged: local
scopes and metadata containing actual IR values still use ordinary value mapping.
No type fact, pointer permission or source metadata is discarded. There is no new
extractor, process pool, queue, memory cap, wrapper or runtime instruction.

The controlled input contains a shared structured volatile global and repeated
readers whose signatures do not name that record. Old/new manifests and unit
bytes compare exactly, and the existing peak-RSS diagnostic records memory use.
The existing lazy/eager/alias/closure/contract unit is extended with this case;
it compares both a freshly built baseline and the exact frozen reader from the
interrupted Source. The existing context test retains changed source metadata,
value references and emitted BPF bytes. No unit item is added.

The existing split-product KVM test uses a typed volatile global in the bit-count
fixture and structured static state in its instruction comparison. It checks
whole/split and independently lowered instructions, then compares native C and
ordinary verified BPF in the unchanged Native49 KVM guest. The bit-count global
bias starts at zero and is not modified. Source, native oracle and BPF use the
same fixture. The synthetic per-CPU address remains unexecuted. Guest memory is
1024 MiB, host CPU; available memory met the repository start requirement.

A new regular-file compiler profile contains the repaired reader and unchanged
v6 backend, lowering tools and packager. Completed lowering cache keys depend on
actual unit bytes and the same pipeline, rather than the extractor's binary
identity. The split cache does distinguish the new reader. Controlled byte
identity therefore preserves the relevant terminal-cache inputs; actual corpus
reuse and full memory/completion remain for IMAGE's existing recovery. No whole
Source retry or duplicate A/B job is launched by COMPILER.

## Results

| Check | Result | Raw evidence |
|---|---|---|
| Actual matching network Source | Reader SIGKILL9; A1, B absent; OOM event observed | `results/rung2-network/current-v6/function-check/compile-02-network/` |
| Controlled shared-global extraction | Exact unit/manifests; peak RSS 122964 → 58896 KiB | `results/asm/extractor-global-types/global-memory.json` |
| Extended existing extraction controls, current baseline | Pass; same inputs and contracts, reduced controlled peak | `results/asm/extractor-global-types/unit-status.json` |
| Same controls, interrupted frozen producer | Pass; byte identity retained | `results/asm/extractor-global-types/frozen-profile-status.json` |
| Context metadata and source-value controls | Pass; actual changed metadata remains distinct | `results/asm/extractor-global-types/context-status.json` |
| Typed-global split product and native comparison in real KVM | Pass through ordinary verifier | `results/asm/extractor-global-types-kvm/` |

[results.csv](results.csv) retains focused timings and resource observations.
These are memory diagnostics for an observed resource failure, not coverage or
whole-rung speed results. A direct invocation of the standalone unit file only
loaded its definitions; the actual controls above use the existing `run_case`
entry and have completed status receipts.

## Limits

The controlled memory decrease does not establish the matching network reader's
full peak or prove that this mechanism alone caused the OOM. Source bodies still
materialize as required by existing contract analysis. Concurrent resource use
remains a separate observation. No arbitrary input-size bound or absence of OOM
is claimed. The original matching Source has no identified completed baseline.

The KVM fixture proves its stated extraction and execution behavior, not the
network image. IMAGE owns the existing retained-work recovery and complete A/B
continuation. Original partial manifests, inputs and raw failures must remain
available to that recovery; completed Source is not replaced by a native exception.

## Conclusion

The shared reader now covers immutable types from referenced globals and native
declarations as well as function bodies. Focused memory, exact-output, source
contract and real KVM controls pass. The qualified versioned producer is handed
to IMAGE for warm-cache recovery; complete matching network A/B remains pending.
