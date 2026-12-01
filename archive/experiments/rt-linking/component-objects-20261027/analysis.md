# Component BPF objects and global links

The component library now opens one complete BPF ELF object through a libbpf skeleton and replaces its complete entry set with one multi-target `bpf_link`. The `rt components` command uses the same library for list, load, global link/bind, update, unlink and unload. Version and link lifetimes use ordinary program fds and bpffs pins. There is no second registry, interpreter, verifier or code cache. Closing the last unpinned link restores native entries. The C extension to upstream libbpf only marshals the existing entry-create and update arrays; it adds no kernel call-path code.

## Execution and checks

Raw output is retained in `results/rt-component-objects-20261027-01/`. [Results](results.csv) include every guest attempt. `kvm01/oracle` is a separate native KVM boot with five input pairs and no replacement programs loaded. `kvm03/objects` is the final committed-source-client replay: all 93 checks pass, 60 observation rows match the same native bodies, and stock fentry observers count 70 actual calls into the replacement JIT functions. [Observations](observations.csv), [native oracle](oracle.csv), [checks](checks.csv) and [JIT calls](jit-calls.csv) are extracted without summarizing away failures. The observers record zero calls before link and no further calls into the old generation after update. They are temporary diagnostics; there is no timing claim under tracing.

The fixture's operations table is discovered automatically from native LLVM IR. It has two scalar methods, no outside calls and no inline holders. Every version has two programs, one per member, with `component/<member>` sections. The second object changes root names and reverses ELF program order while preserving the source bodies. Both methods move in one link create/update; source names, not ELF order, determine the arrays. BPF verifier logs are retained under the guest's `run/`; [instruction counts](verifier.csv) are the actual processed counts, not JIT byte estimates. The command reports real tracing program IDs and libbpf v1.8.

The run checks complete-member refusal (ENOENT), BTF ABI refusal (EPROTOTYPE), stale expected-generation refusal (EPERM), exclusive owner refusal (EBUSY), preserved state after refusals, reopening pins, explicit detach, and restoration on final close. Host controls use real ELF parsing and cover missing/extra members, root order, unsupported scopes, rollback of a failed pin and rebuilding a library while an object remains mapped. `host-fixed-tests.log` records 10 passed; `kvm03-pytest.log` records one passed guest test in 26.57 seconds. The earlier host run also passed ten controls.

## Source checks and retained failures

The existing source differential checker approves both source-equivalent native member sets against the original provider, as [source-contracts.csv](source-contracts.csv) records. Directly comparing x86 IR with BPF IR first refused `source_interface_differs`; the appropriate source comparison uses native IR before target lowering. An attempted arithmetic change (+301/+402) then refused `affected_effects_differ`. That object is retained but never linked. The checker was not relaxed. Guest pin and log names containing `changed` mean the second source-equivalent object, not the refused arithmetic version. The deliberately incompatible `int` return object is a negative ABI control and never becomes active.

Both `kvm01/objects` and `kvm02/objects` passed the same 93 checks and observed 70 JIT calls. The first run failed final module removal with EAGAIN. The controller's exit and BPF fd closure do not establish that asynchronous BPF retirement has finished. The runner now retries stock waiting module removal after the creator exits, recording every result: the second run succeeds on attempt 3, and the final run on attempt 2 ([final attempts](rmmod-attempts.csv)). No kernel retirement rule changed. Initial fixture macro expansion and LLVM command-directory/output failures, and the first incomplete frozen SDK (missing generated `bpf_helper_defs.h`), remain raw. The final helper header is generated from committed UAPI with the committed `bpf_doc.py`.

## Identities and whole-image scope

[Configuration](config.json) and [input hashes](inputs.csv) distinguish the Linux 7.1.8+ runtime image built from `7cb2ec7ef4ec1b27262c8c5bcf77ee768fc89e28` from the client SDK at `0c22eaa5c537fcd7f02548e9c27b3c49866fefa6`. The latter includes the newer cgroup UAPI but the final replay uses only the older global interface. No kernel link was started. Clang/LLVM 18.1.3 builds the fixture and BPF objects; Python 3.12 runs the command. Each KVM start records `free -g` with at least six GB available. The final library and diagnostic observer are rebuilt from a committed SDK snapshot, avoiding other workstreams' uncommitted kernel edits. The first guest's exact inputs are archived separately.

Fresh canonical whole-image discovery preserves the component functions and all catalog arrays from the configured Kbuild step. Both frozen lists retain all 3,707 and 1,997 source names, with zero losses ([frozen names](frozen-names.csv)); `frozen.log` and `frozen-catalog/` hold the raw comparison. This is discovery/name preservation, not a complete live replacement or new program admission for either list. No compiler or verifier rule changes in this step.

## Remaining work

This is one exercised scalar fixture component covering two functions. It establishes neither general owned-type compatibility nor complete Linux component replacement. The full Linux catalog still reports zero replaceable components. Integrating source checks, owned layouts, final native inline/entry coverage and operations-table objects remains necessary before publishing a general Linux component version. Native program descriptors in component BPF objects are also pending; this first loader handles verified BPF members and restores the original native version on unlink. Cgroup attachment has since landed in the kernel; the component library must integrate it next, followed by generated per-object tables. Unsupported cgroup/object scopes currently return EOPNOTSUPP. The prior ioctl Session is retained only for replaying frozen earlier images; the new component API uses BPF objects and links.


The 2026-10-28 entry-object milestone fixes the earlier member/program
assumption. `rt components load --ir` now packages one program per entry,
retaining members as global subprograms and preserving argument annotations.
Native source packaging emits entry descriptors only; internal native members
remain counted exceptions. The [RT workstream CSV](../results.csv) records all
results and failures from `results/rt-component-entries-20261028-01/`.
Final KVM on the preceding inode/open image passes 67 checks, 35 observations
and 20 JIT calls: two entry programs, three global members, zero static members
in the packaged version; the explicit existing-object control reports one
static member. Actual module BTF validates the three-member/two-program native
control. Pin/reopen, old pins, wrong-sized metadata refusal, update, detach
and module unload pass. The native-source regression on its unchanged network
image retains 65 checks, 13 observations and two JIT calls, alongside two
original cleanup calls; source-native call counts remain unmeasured.
Frozen descriptor controls retain all 3,707/1,997 names in both all-entry and
one-entry forms, with zero losses and no source-body admission claim. Host
controls cover complete objects, global/static linkage, native internals,
argument annotation preservation and mixed IR. The added annotation fixture's
initial lowercase license collision and two incomplete SDK attempts are
recorded; corrected controls and the final frozen-SDK replay pass. Both tested
BPF objects match the final packager output byte for byte. No kernel link or
Linux-source BPF admission is added, and zero Linux components become newly
replaceable. The prepared SDK and inputs remain under
`/workspaces/rt-inputs/component-entries-20261028/`; raw output retires after
this milestone and its workstream CSV are pushed under the disk instruction.

Global verification is independent within each entry-program load, not cached
across the object: the helper is verified twice across its two entry loads,
as the raw verifier logs show. Cross-program verifier/JIT sharing remains
unfinished and is explicitly reported false. Static members in existing
objects remain visible as caller-context fallback. Separate callback-component
selection in the migration CLI, general source/shared-type and owned-layout
checks, and final inline/entry coverage also remain pending.


The separate-callback component milestone (2026-10-28) adds
`components update --migration-component NAME --migration-version-pin PIN`.
The ordinary code version and callback version now reopen against their own
catalog entries, with one program per entry in each object. Results are
appended to the [RT workstream CSV](../results.csv); raw execution was written to
`results/rt-component-callbacks-20261028-01/`. Five host controls and five KVM
boots pass: a seven-check native oracle, initial API/CLI runs, and final
isolated-source replays with 57 API/76 CLI checks. Each final run checks nine
exact snapshots of 256 scalar objects, eight migration applications and two
cancellation undos, then removes the module. Wrong component selection leaves
the link unchanged; reversal must use the retained callback program objects.
The unrelated controller cleanup edit lands separately in V commit
`378f625933`; RT keeps it outside its own patch and replays the exact isolated
controller snapshot before commit.
Both frozen descriptor lists keep all 3,707/1,997 names with zero losses.
These are native fixture controls with zero static fallback; they add no
verified Linux bodies, source/owned-type authority or newly replaceable Linux
components. No kernel is linked. Inputs remain under
`/workspaces/rt-inputs/component-callbacks-20261028/`; raw output retires after
this milestone and CSV are pushed. Cross-entry verifier/JIT sharing and the
remaining source/layout checks are unchanged.
