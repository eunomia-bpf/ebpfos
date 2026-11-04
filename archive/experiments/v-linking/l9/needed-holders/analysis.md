# Keep the needed Native holders in a per-view change

Question: does a per-view change retain every needed missing inline holder
without adding unrelated Native-only holders, and does the corrected catalog
still publish original Linux work callbacks with Native peers and rollback?

Setup: Linux 7.1.8, the retained LINK kernel and configuration, Clang/LLVM
18.1.3, and the existing modified upstream BPF backend. The shared component
reader uses the actual Native kernel ELF and supplied Source IR. The existing
extractor, lowering, storage binder, driver, packager and image loader prepare
and publish the component. The reader build excludes the inherited uncommitted
entry-reservation edits; it uses the retained committed entry-reader header.

Configured caller intake for `work_for_cpu_fn` reaches original workqueue and
ACPI processor units. While inspecting another changed member in that input,
per-view discovery also returned unrelated Native-only inline holders. The
reader already computes the needed caller set, but its missing-holder seed
branch did not apply that set. It now does. Global discovery stays unchanged.
This is component partitioning, not a compiler, verifier or Native-retention
decision; function records and real missing-source obligations remain present.

The focused unit uses ordinary Clang code without entry padding. An unchanged
inline helper occurs in a selected method and a Native-only function absent
from the supplied IR. Changing the selected method must not require that other
function. Changing the inline helper itself must retain the missing holder.
The old reader fails the first condition. The corrected reader passes both,
including the global-discovery control.

For execution, the existing work-constructor Source scope contains original
`work_on_cpu_key` and its private `work_for_cpu_fn` callback. Discovery now uses
the real complete Native kernel ELF rather than the earlier artificial linked
executable. The original constructor stores the private callback address in
its work object. Linux's ordinary queueing, worker and completion path executes
it. The existing fixture factory remains this experiment's outer binding point.
No additional factory, owner interface or execution pipeline is added.

The work controller now creates separate mount, UTS and network namespaces for
Native, selected, peer and restored execution. Selection still uses the existing
cgroup rule and readonly data mapping. The guest launcher enables the global
JIT-symbol setting before namespace creation. The first namespace guest could
not find that setting after entering a network namespace; that failed setup is
retained separately. Linux's existing workqueue trace event identifies the
actual callback in every phase; tracing is enabled equally for Native and
Source execution.

| Focused control | Result | Raw evidence |
|---|---|---|
| Previous reader, selected-method change | Fails: unrelated Native-only holder included | `results/autobind-l9/work-callers-intake/before-unit.log` |
| Corrected selected-method and inline-member changes | Pass; the needed missing holder is retained | `results/autobind-l9/work-callers-intake/final-unit.log` |
| Global partitioning, configured Source callers and image packaging | Pass | Same unit log |
| Work-constructor discovery against the real Native kernel ELF | Existing factory holder and private callback graph derived | `results/autobind-l9/work-callers-intake/work-scope.log` |
| Original Linux constructor and real worker under a per-view rule | Trusted Source callback executes; ordinary result matches Native | `results/autobind-l9/needed-work-holders-namespaces-kvm/linux_work_view` |
| Native namespace/cgroup peer and rollback | Original Native callback executes | Same guest |
| Existing global work entry with the namespace controller | Pass | `results/autobind-l9/needed-work-holders-global-kvm/linux_work` |
| Freshly derived and compiled ext4, socket and scheduler Source image | Pass with Native peer, shared Native text and rollback | `results/autobind-l9/needed-holders-dispatch-kvm/source_dispatch` |

The ordinary verifier's memory and function-pointer contract failures remain
in the work image receipt. The loader uses the trusted tier for that emitted
Source, rather than leaving the function Native or claiming static admission.
The component load-context probe also retains its expected ordinary contract
failure separately from image execution.

A Native setup guest found no ACPI cooling devices in this QEMU configuration.
The complete configured work-caller intake is therefore discovery evidence,
not execution of those ACPI interfaces. Raw input and setup output remain under
`results/autobind-l9/work-callers-intake` and `work-callers-setup-kvm`. An initial
host controller link also omitted the existing entry API object; its linker
failure and the attempted staging without a controller are retained. The
corrected command links the existing module, with no new loader implementation.

Limits: the work execution uses the earlier fixture factory and supplied Source
scope, not every original Linux outer caller. The constructor completes its
work before returning; reused or preinitialized work, callbacks outliving this
constructor, complete origin inheritance and graph reclamation remain open.
There is no new coverage, census, instruction-parity, performance or full-suite
measurement. Mutable holders and complete whole-image late binding remain
unfinished before L5.

Conclusion: per-view discovery now includes only needed missing Native holders
while preserving genuine missing-source obligations. Real Linux work callbacks
continue through the existing Source pipeline in separate namespaces, with a
Native peer and rollback. The change adds no padding, Native text copy, wrapper,
capture protocol or ordinary call-path instruction.
