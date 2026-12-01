# Keep copied binding pages current during Native text updates

Question: can the existing x86 text patcher update neighboring instructions in
prepared and composed per-view pages while selected complete entries retain
their bindings, without adding work to ordinary Linux calls?

Setup: extend the existing page-table view implementation and the common x86
text-patching primitive. The patcher already writes the Native physical backing
through a temporary mapping. It now mirrors that backing into every registered
view, skipping selected regions. Each existing INT3 phase keeps its existing CPU
synchronization. Copy and memset patching use the same mirror loop. Verification
reads the Native physical backing rather than the caller's selected mapping,
including when a write crosses physical pages.

Preparation and composition hold the existing text mutex while taking their
snapshots. Publication and final removal use a short spin lock; final removal
can run during page-table teardown and must not sleep. KGDB's full stop can
interrupt that lock's owner, so its path walks release-published nodes without
taking the lock. A full-stop update changes a sequence: an interrupted mirror
retries from Native backing, and an interrupted preparation refreshes its
unselected regions after publication. No delayed-free queue is added.

The focused host control compiles the actual copy, mirror and refresh functions
with test list, page-table and locking plumbing. It exercises independent masks,
page edges, removal, an interrupted mirror which otherwise stores stale bytes,
and snapshot refresh. The existing shared/exclusive text ownership control also
passes. These controls model locking and interruption; they do not prove real
SMP or debugger interleavings.

The real KVM guest runs retained LINK Linux 7.1.8 #57, built with Ubuntu
Clang/LLD 18.1.3. Its module initialization uses ordinary stock ftrace entries
of diagnostic Native functions. It adds no padding, reserved entries or entry
instrumentation. The test privately selects an existing entry and composes it
with a read-only data change. It changes a neighboring entry through the stock
INT3 transaction, checks selected bytes and behavior, unbinds to observe Native
behavior, and binds the separately prepared input to check it received the same
update. A reverse transaction restores the neighbor. The stock copy/set controls
run only while the diagnostic functions have no concurrent callers, as those
primitives require. They restore executable text before calling the neighbor.

The guest then loads the existing automatically discovered scalar callback image
as verified eBPF, publishes it, and rolls it back. Invalid and conflicting table
controls preserve Native behavior without starting their workload. A separate
real KVM regression exercises the existing exclusive entry journal and retained
constructor graph; that constructor remains trusted after its normal verifier
rejection. Native diagnostic functions are not claimed as eBPF admissions.

The image uses the retained prepared source and the workstream's single build directory.
Changed shared headers contain declarations only; the changed implementations
and their callers were rebuilt while unrelated prepared objects were retained.
This is not a clean-current-HEAD kernel build. The retained compatible
loader/compiler-entry protocol remains in use. Exact paths and commands are in
`config.json` and the raw source-command file.

| Focused control | Result | Raw evidence |
|---|---|---|
| Masked copy, page edges, removal and interrupted-copy recovery | Pass | `results/autobind-l9/text-updates/unit-complete.log` |
| Existing shared readers and exclusive writers | Pass | Same host log |
| Existing INT3 phases reach prepared and composed views | Pass | `results/autobind-l9/text-updates/image-kvm-set-lock/image/run/kernel.log.gz` |
| Stock copy/set and selected-entry preservation | Pass | Same guest initialization; `view text updates passed` |
| Selected data and Native restoration | Pass | Same guest initialization |
| Scalar callback publication and rollback | Verified eBPF; pass | `results/autobind-l9/text-updates/image-kvm-set-lock/image/run/controller.stdout.gz` |
| Invalid/conflicting publication | No workload; Native retained | Same guest's negative-control outputs |
| Legacy exclusive entry journal | Trusted constructor; publish/restore pass | `results/autobind-l9/text-updates/legacy-entry-kvm-complete/dynamic/run/controller.stdout.gz` |

Earlier diagnostic setup failures are retained. The module first used the C
`noinline` macro inside an attribute and referenced an unexported text mutex;
both were corrected. Its linked diagnostic ELF needed the kernel's high address
model for signed relocations. An initial negative-control recipe changed the
wrong manifest; the corrected recipe changes `operations.tsv`. Finally, the
memset fixture took the text mutex around a primitive which already takes it;
the stalled guest was terminated, its raw serial log retained, and the corrected
fixture passes. These failed attempts are not execution successes.

Limits: this supplies copied-text consistency through the existing x86 patcher,
not general function-entry publication. Selected text changes must cover complete
instruction regions, and the existing paging, ownership and mapping-lifetime
requirements remain. Real debugger interruption and arbitrary overlapping
Native/debugger patch transactions were not exercised; host interruption models
are not a proof of them. No whole-kernel instruction-parity or performance claim
is made. The change runs during patching and cold view management, with no new
invocation handler or ordinary-call check. Queue-origin inheritance, arbitrary
mutable holders, full graph retirement and complete L9 remain open. L5 follows
L9. No full suite or coverage measurement is run.

Conclusion: the existing patcher now keeps unselected instructions current in
prepared and composed views while private complete-entry bindings survive
updates and rollback in the focused KVM controls.
