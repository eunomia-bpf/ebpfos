# Generated layout migration and synchronous binding removal

Step 5 passes for the supplied private SHA component: separate native and
compiled four-vCPU KVM runs match all 164 requests, 328 original Linux
initializer calls and complete object histories. Four held old calls block
migration until actual return. Eight committed layout epochs, four cancelled
copies, eight partial-publication aborts, four actual kernel publication
failures and four information-loss refusals preserve current state.
[Counts](layout-results.csv), [object histories](layout-states.csv),
[all attempts](layout-attempts.csv). These are finite tests of the supplied
object and user set, not a proof of OS-wide switching closure.

The selected group remains the two closed Linux exports from step 1. Its
SHA-224 context grows from 104 to 112 bytes with an added `u64 reserved` at
offset 104. SHA-256 and the call counters retain their allocations. The
first attempt to change SHA-256 correctly refused its source global
`initial_sha256_ctx`: a changed global also needs allocation relayout. SHA-224
in this same group has no such source global. Its single changed source
formal and the wrapper that owns its object are rebuilt together; the
independently compiled scalar caller has no context-layout dependency.

The C++ `append_layout` compiler evolves the original SHA-224 source type.
This tail addition changes zero source memory instructions: all original
member offsets, access widths and operations remain valid. The old/new BTF
layout hashes are `83a556962c27c552df214f3898170a61fd4db73c8e8741af566d5e0902050d2c`
and `f81cf2a45c87fa53e623c358fad5e122a9a7564de049c1ba27720bacea11e745`.
`typed_migration` reads both BTF layouts, copies the retained typed context,
sets the explicitly chosen new-field default to zero, and generates the
reverse. That reverse checks `reserved == 0` before any destination write.
BTF supplies structure and offsets; the owner supplies the added field's
meaning/default and the complete object/user set. Native Linux runs its
unchanged original typed function, with a test adapter projecting retained
fields; it does not run the relaid source as its own oracle.

Relayout initially left a distinct retained `ebpfos.source.value-abi` type at
the old layout while changing the function's debug type. The import checker
correctly refused the new caller. Both tail and general value relayout now
remap all function metadata and reconcile only complete structurally identical
copies of the original source type, preserving qualifiers and annotations.
The actual changed SHA caller accepts and an old-layout caller refuses. Six
additional host diagnostics cover valid/invalid callers and native-host
values for tail addition and reordered fields; they supply no KVM execution
credit. Raw: `results/rt-sha-layout-host-20261020/`.

Product C `runtime/link/compiled/extension_layout.c` combines the existing
migration cursor with real BPF link publication. Begin reserves the closed,
completely drained inventory writer and marks the candidate unavailable for
release. Generated copies run under token-bound copy ownership into disjoint
inactive storage. Publication owns the command before modifying executable
bindings, applies the export journal, publishes the selected code/type graph,
and only then opens admission. An error reverses the actual link and any
applied export prefix before releasing the old graph. Incomplete recovery
retains closed admission, the writer, code reference and command token.
Abort never restores a pre-switch source snapshot. Switching back copies
current new state after another drain.

In the test, the entire affected allocation is one owned SHA-224 object and
its two supplied entry slots. SHA-256/counters stay shared unchanged; every
layout-sensitive body/wrapper belongs to the replaced graph. Nonzero unused
buffer bytes make preservation observable. Four calls are held between two
source calls while publication refuses; arrivals park. Each trial cancels a
completed inactive copy, refuses a second export after the actual code patch,
forces EBADF at kernel attachment, commits forward, refuses a nondefault
inverse, forces a reverse-publication failure, and migrates current state
back. Both complete old/new storage images, exported abstract state, return
values and source operation counts match native. Zero inverse retries are
needed on the final image.

Layout rollback exposed an earlier link-lifetime bug. Closing a descriptor
from compiled `sys_bpf` execution can defer its final release until invocation
return. Attempt 04 kept admission closed on the resulting EBUSY when it could
not immediately reattach during rollback; the test then incorrectly tried
to reopen. Attempt 05 retained the writer and resumed the inverse on four
cold reentries, passing its finite histories. This did not repair code-only
inverse publication: earlier steps had tested only calls after return.

A focused counterexample pauses the compiled publisher after inverse
publication/reopening but before its return, then admits source calls on
another CPU. The previous `extension.c`, rebuilt from its retained exact
source, runs the replacement for all 32 calls that selected the base. Native
has zero wrong versions. The compiled guest exits 27 as expected for this
counterexample; it is not labelled a passing source differential.
[Counterexample and repair counts](detach-results.csv). Raw:
`results/rt-sha-detach-counterexample-20261020-01/`.

The fix uses the existing BPF_LINK_DETACH operation synchronously before
close and entry release. Generic L1 support extends its BPF-to-BPF extension
case: publish removal under the trampoline mutex, leave descriptors/program
lifetimes intact, and remember the exact attached link. Later release of an
already detached descriptor cannot unpatch a new link, including another
registration of the same resident program. Failed instruction patching does
not clear the live registration. No verifier rule, budget, native Linux
entry replacement, interpreter or code cache is added. Whole-call drain
remains compiled runtime policy, not kernel policy.

Kernel commit `860570bd71357535d86b3bd0e942d964f898baca` was frozen and built
before moving/pushing the pinned kernel branch. The L1 image SHA-256 is
`956c09855aa2a93444b70278c8527cfe4a73acc4cf59a5ddc767851da3f64cc8`.
Raw build/source context and patch: `results/rt-sha-detach-image-20261020/`.
The first link attempt used a compiler-format native catalog as a C header
and refused quoted integer arguments. The corrected build uses the baseline
C-format catalog from `/var/tmp/sc-native-inline-cr4-20261012/image/source/include/linux/ebpfos_native_set.def`
and its existing thin archive, rebuilding dependencies of the changed header;
no canonical IR/BTF/image is copied and no whole-image eBPF batch runs.
This is a new image cohort, not an isolated comparison of catalog effects.
The SHA bodies and runtime call no native Linux service. C++ bootstrap tools
use the explicitly recorded pre-existing libbpf archive; the runtime policy
and actual link operation execute in verified eBPF.

On this image, `results/rt-sha-detach-fixed-20261020-01/` matches all 48
requests/96 source initializations, including 32 calls before inverse return
with zero wrong versions. The final layout run
`results/rt-sha-layout-20261020-06/` reattaches the same resident program during
reverse-publication rollback, before the old link's final release; subsequent
calls remain correctly bound. Runtime/base/provider verifier processing is
12,805/107/43 instructions at the unchanged 1,000,000 limit. The original
bounded runtime loops remain visible to the verifier, using step 4's retained
recipe; the component recipe stays unchanged. LLVM is Ubuntu 18.1.3.
[Actual tool/image/library identities](layout-identities.csv) override the
source extraction run's older image identity.

Fresh code-only and effect-ledger API pairs also pass on the new image:
`results/rt-sha-switch-detach-regression-20261020-01/` and
`results/rt-sha-effects-detach-regression-20261020-01/`. Each matches 528
requests, 1,056 source initializations, 1,048,576 batched initializations and
16 held whole calls. The effect run also retains eight partial and eight
kernel-refusal rollbacks, eight inverse-refusal recoveries and seven stale
epoch refusals. [Regression counts](layout-regressions.csv),
[effect transitions](layout-regression-effects.csv). The original switch
measurements remain historical; synchronous detachment changes their inverse.

[Layout timings](layout-timings.csv) include runtime invocation/transport.
Compiled median forward/reverse copies take 5.403/5.414 us and publications
903.915/415.939 us. Native medians are 1.485/1.496 us and 472.991/462.849 us.
Four samples per direction on the shared host are observations, not bounds.
Ordinary source calls still read no ledger/inventory or switching condition;
the earlier measured direct-jump residual cost remains an open optimization.

Raw failed/partial layout builds and boots are retained under
`results/rt-sha-layout-20261020-01/` through `-05/`; their host driver logs,
source snapshots and actual refusal/recovery outputs are not discarded.
`report_layout.py` regenerates the committed CSV extracts (each below 1 MB).
The runner defaults to the corrected image and recorded bootstrap library;
the final four KVM pairs passed these same paths explicitly.

This target has no source callback/timer/work registrations or pointer
aliases. Their automatic discovery, producer closure, general layout-user
closure, reference rebasing, independent whole-runtime handover, after-handoff
ELF loading and physical old-code reclamation remain obligations in the
[frozen list](../../../docs/idioms/component-switching.md). Private compiled
component execution does not replace live native Linux entries or boot an
eBPF OS. Per-process kernel views remain deferred.
