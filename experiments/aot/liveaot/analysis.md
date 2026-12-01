# Live replacement from the startup AOT image

Question: can the existing component loader replace and restore source bodies
in a booted AOT image and in its native runtime counterpart, using entry links
and per-view mappings without adding entry instructions?

Setup: the starting point is the completed A3d startup-source milestone. A
real attempt in its unchanged supplied AOT guest loaded the bodies, then
returned `EOPNOTSUPP` at link creation. That configuration omitted entry links
and per-view mappings. Its init text is also retired after boot as usual.

The reusable inputs and sole build directory are
`/workspaces/LIVEAOT-inputs` and `/workspaces/LIVEAOT-inputs/build`.
`kernel.config` records the tested extension: entry links, per-view mappings,
automatic binding, reliable ORC unwinding, cgroup selection and the module
observer. Function tracing stays disabled. The entry link no longer requires
dynamic ftrace. No compiler entry reservation or NOP padding is added.

The Linux source base is `10101d3fb`, with this workstream's changes and concurrent
shared-checkout changes. The actual tested overlay is retained at
`results/liveaot/kernel-tested-overlay.patch`; this is not asserted to be a
clean source snapshot. The kernel repair is committed as `ec9e70ba08`.
Actual guest versions, commands, rejected loads and outputs are under
`results/liveaot/`. Clang/LLVM/LLD report version 18.1.3. Startup compilation
uses the frozen tools in `/workspaces/IMAGE-inputs/compiler-matched`.

The shared source-capture and compiler commands rebuild the configured
non-LTO startup class against this workstream's native image. The existing
verifier-first exporter preserves the normal rejection and retries trusted
source in the kernel's existing unbound native context. The same rule applies
to runtime component loading: the load-only caller needs no tracing
attachment; publication independently checks the actual callable ABI and
context. This supplies no additional verifier proof.

For a post-boot execution witness, the input includes unchanged Linux
`hex_to_bin`, extracted from the configured `lib/hexdump.o`, packaged by the
existing census-unit tool and emitted by the production BPF backend. Its
scalar-only IR uses the BPF target/layout. Native and compiled results are
compared over its complete unsigned-byte input domain. Startup and scalar
objects use the real upstream verifier/JIT and ordinary AOT/Kbuild linker.
The final image retains the startup class rather than replacing it with a
different boot route.

The test obtains every resident component entry from the prepared source
records and actual AOT manifest. It excludes retired init/exit text by the
recorded source lifetime. One transaction contains those resident entries.
The scalar observer records outputs and entry bytes before publication,
inside the selected workload and after detach. It adds nothing inside the
source bodies. BusyBox and the existing rung's virtio-console/block workloads
run in every phase. Separate native and AOT guests use matching inputs.

| Case | Result | Raw evidence |
|---|---|---|
| Original supplied startup guest | Bodies load; live link returns `EOPNOTSUPP`; before/after BusyBox matches | `results/liveaot/startup-attempt/run` |
| Entry-site metadata | Original JIT bytes remain byte-for-byte unchanged; zero-offset and ENDBR entries register; a body without a site still links | `results/liveaot/aot-entry-unit-02.log` |
| Trusted source loading | Normal context retained for verification; privileged retry uses unbound source context; publication remains separate | `results/liveaot/unbound-context-unit.log` |
| Matching startup export | Normal rejection retained; trusted export succeeds in the existing unbound context | `results/liveaot/startup-export-unbound` |
| Native context before repair | Resident startup helper loads, but its native-sequence instruction is rejected by the link checker | `results/liveaot/source-live-all-resident` |
| Native context after repair | Trusted native sequences accepted; pure binding, missing trust, external RCU duty and unrelated helper restrictions remain | `results/liveaot/native-context-unit-03.log` |
| Separate native oracle | Scalar, BusyBox and virtio results agree in every phase | `results/liveaot/source-resident-final/native` |
| Runtime path, unpadded native entries | Verifier-first load, per-view publication, native-equal results and original-byte restoration pass | `results/liveaot/source-resident-final/runtime-view` |
| AOT path, entry link | Every resident entry in the focused manifest publishes together; results match native; original AOT entry bytes return | `results/liveaot/source-resident-final/aot-entry` |
| AOT path, per-view mapping | Same source transaction and output comparisons pass; mappings restore | `results/liveaot/source-resident-final/aot-view` |
| Failure controls | Workload failure still restores; incompatible target publishes nothing; normal verifier rejection remains recorded | `results/liveaot/minimal-link-accepted-context` |

The shared AOT merger reads each A1 object's existing instruction-offset
record and original JIT entry instruction. It emits only immutable
`ebpfos_aot_entry_sites` records and Linux kprobe exclusion metadata. L1 uses
these existing sites and restores the canonical JIT NOP. The normal native
entry table remains supported.

For the mapping route, the task-view graph prepares direct jumps through the
existing entry encoder and page mapper. It preserves ENDBR, checks the native
function extent, splits changes across page boundaries and composes function
changes with existing operations-table mappings. The same graph retains
program and module references. Short private members still require their
compiler-discovered holders; the mapper never overwrites a neighbor to make
room. The generic trusted-native-sequence rule removes a post-JIT refusal
without granting source trust to verified programs or accepting pure bindings.

MEASURE handoff: use the existing records, without another counting command.

- AOT `manifest.json` and `functions.csv` identify the exported definition,
  source section, loading program and tier. The source/component records and
  `functions.tsv` identify every required holder/private copy.
- `ebpfos_aot_entry_sites` has the native layout
  `(u64 address, u32 offset, u32 size)` and
  `ebpfos_aot_entry_site_count`. These describe existing entry instructions;
  they alone are not publication or execution evidence.
- The existing `image-link --result` receipt now supplies, for each
  `functions[].copies[].load`, `program_id`, resolved `target_btf_id`, and
  `publication: {mechanism, published, restored}`. The mechanism is
  `entry_link` or `kernel_rule`. The receipt preserves the original verifier
  error/log and actual tier. IDs are local to that boot and BTF scope.
- Join every required copy to the same tested image and native comparison.
  A load alone, an entry-site record alone, a receipt from another image, or
  an unpublished copy does not establish live replacement. A failed workload
  can still have successful publication and restoration. Table-only
  callables have null publication evidence here; use their actual table/owner
  evidence rather than treating a loaded program as a published definition.
- Retired init/exit definitions are boot bodies, not post-boot replacement
  targets. This workstream reports no coverage totals. MEASURE owns number 5 for
  each path and the extended tested configuration; this does not retroactively
  change the original unsupported startup-image result.

Limits: this is the startup-class image plus an ordinary Linux-source
execution control, not the completed all-source rung. The scalar body is
executed during replacement; the resident startup helper is published and
restored but is not invoked after boot to replace the active hardware IDT.
The mapper retains L8's existing four-level, non-PCID, owner-excluded,
single-mm-user and fixed-mapping restrictions. It is not a general lifetime
or concurrency proof. Trusted startup instructions retain their stated
source/compiler trust. Shared private-member updates still depend on the
existing compiler component/holder records. The full `make test` belongs to
the central runner and was not run by this workstream.

Conclusion: focused KVM controls replace and roll back the resident component
entries in both images, with native-equal outputs before, during and after.
Entry sites come from existing JIT instructions, and unpadded native entries
use the existing per-view mapper. Per-definition transaction evidence is
ready for MEASURE; no coverage count is claimed.


## Transaction receipt repair, 2026-11-03

Question: does the existing receipt distinguish a loaded retired-init program
from an entry actually published and restored, including failed workloads?
The previous aggregate used every loaded entry, even when its per-copy
publication was null. The shared receipt now uses the existing text/table
binding predicate for both aggregates and copies. It also retains publication
and detach errno separately from the workload exit code. No kernel mechanism,
verifier rule, call-path instruction or image selection changes.

The existing three KVM cases now load a third, load-only init program in the
same transaction. With the matching retained LIVEAOT native image and module,
normal publication and workload-exit-7 both publish and restore only the two
bound entries; all three programs remain in the loaded tally. Incompatible
publication loads the programs but publishes none and preserves its actual
negative publication errno. Original native outputs return in all cases.
All three cases pass in 17.05 seconds; commands, receipt JSON and compressed
real guest outputs are in `results/live-aot-receipts/kvm-qualified`.

The first diagnostic selected an unrelated module and failed its module ABI.
A module rebuilt against repaired Native2 then loaded, but that image disables
module BTF, so module-target preparation returned ENOENT before loading any
program. Neither diagnostic is a kernel publication refusal or an AOT result.
Their commands and raw outputs remain in the same raw directory. No image was
rebuilt or reconfigured for this receipt fix. The host preparation test retired
by the concurrent approved TESTCUT cleanup was not recreated. The loader build
uses the existing static command with installed UAPI headers and succeeds.

This completes only the receipt defect. AOT51's weak-symbol publication failure,
rung-2 AOT publication, scoped selection and whole-running-image measurement
remain separate unfinished work. The focused module cases do not establish an
AOT live-replaceable count. The completed code review found no blocking issue;
pre-publication errors are intentionally not attributed to individual targets.


2026-11-04 retirement status: this four-site prototype recipe is historical;
current finite real-image work uses [current-rungs](current-rungs/analysis.md).
Its referenced `build/lib/hexdump.o` is a retired rebuildable Kbuild object.
Rebuild through the recorded source/config before any explicit replay; no
replay is queued. Retained historical results are unchanged.
