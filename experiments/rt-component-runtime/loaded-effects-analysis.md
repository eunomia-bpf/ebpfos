# Loaded allocator versions with registration journals

Product C now couples each actually loaded component reference to its effect
journal. Separate native/eBPF KVM matches publication rollback, removal of
superseded exports, duplicate-removal refusal and a damaged-current inverse
refusal followed by repair and removal. The selected component remains original
Linux `pcpu_block_update`, chosen in the [allocator analysis](pcpu-analysis.md)
because it owns live allocator hints and has measured BusyBox callers. Its
private source state remains one shared 32-byte record. Live BusyBox-path
replacement remains zero.

## Runtime behavior

[`program_effects.c`](../../runtime/link/compiled/program_effects.c) groups the
execution inventory and entry binding into a publication domain, and retains
the loaded reference alongside its registration journal. Publication requires
the typed selection and journal to name that loaded handle. Under the existing
inventory writer it checks closed admission and a complete fresh zero drain,
applies registrations, commits the journal and publishes the entry. Partial
failure uses the existing inverse from the post-drain state. The candidate
descriptor remains prepared; completed source work stays intact.

Detached retirement checks its saved load handle and fresh target drain while
holding the writer. It removes that publication's registrations before closing
the descriptor. Owner and incarnation prevent an old journal from clearing
successor exports. Current removal requires closed admission and fresh complete
drain, validates the matching publication, checks/removes registrations and
closes its descriptor before clearing the binding. An inverse failure preserves
the reference and closed binding. A close failure retains the actual removed
journal for retry without applying an inverse twice; no close failure was
injected in this test. The serialized cold owner supplies exclusive descriptors,
complete typed registry membership and all executable/producer holders.

The two records are runtime exports describing the two directly bound source
call sites. The Linux helper itself registers no callbacks, timers or work.
This test does not establish automatic discovery of register/unregister idioms
or closure of queued callbacks and rearm producers. It introduces no registry
lookup or effect counter into ordinary source calls. The existing eight-record
journal allocation is reserved storage, with overflow refusal; no new product
size limit is added. The fixture uses two references, two execution slots and
two export cells as its complete private inventory.

All new policy is C compiled through the project pipeline into admitted eBPF.
Instruction and function-description inputs now use the concrete Linux UAPI
types `bpf_insn` and `bpf_func_info`. C++ uses the libbpf C API for bootstrap
ELF/BTF preparation, map sharing and observations; Python orchestrates and
reports. Compiled C loads and closes the component programs, and applies and
reverses their registration journals. The source entries are independent
programs with internal direct subprogram calls, linked by the existing typed
ELF linker. Independent cross-program direct-call patching remains open.

## Differential execution

[Run 04](../../results/rt-loaded-effects-20261012-04/) first completes the new
policy in both guests. [Final run 05](../../results/rt-loaded-effects-20261012-05/)
adds damaged-current inverse refusal and retry. In each of eight trials the old
source syscall stays active while compiled C loads the new image. Live drain
and publication refuse. The old entry calls the original helper before and
after the diagnostic wait and returns entirely in its original variant. After
join and complete drain, a candidate-selection mismatch refuses.

Next the fixture damages the second registration's predecessor. The first
registration applies, the second fails, and the inverse restores the complete
registry. The prepared candidate descriptor and completed allocator record
remain intact. Repreparation and fresh drain publish the new version. Retirement
removes the old journal and descriptor while a new pending entry remains valid.
A repeated old removal refuses without touching successor exports. Sixteen
acknowledged BusyBox requests then execute the new private component.

After all trials, admission closes and the final version drains. The fixture
damages one currently owned export target while retaining its owner/incarnation.
Removal refuses before changing any cell, journal, loaded reference or closed
binding, and the descriptor remains valid. Repair and a fresh scan permit final
removal, clearing all export cells and closing the descriptor.

| Final run 05, each guest | Result |
|---|---:|
| Loads / publications | 9 / 8 |
| Linux source calls / completed entry observations | 272 / 136 |
| Complete policy / effect-storage / in-flight observations | 57 / 42 / 24 |
| Partial-publication rollbacks / inverse refusals | 8 / 1 |
| Removed journals / closed descriptors | 9 / 9 |
| Stale release refusals / actual numeric descriptor reuses | 7 / 7 |
| Current-release and live-publication refusals | 16 |
| Bad BTF loads preserving ownership / failures | 9 / 0 |

[Results](loaded-effects-results.csv), [source state](loaded-effects-cases.csv),
[publication/reference/drain state](loaded-effects-policy.csv),
[complete registration storage](loaded-effects-state.csv),
[actual in-flight calls](loaded-effects-inflight.csv) and
[program metadata](loaded-effects-programs.csv) retain the key tables.
Source, complete policy, complete effect storage and in-flight tables match
byte for byte between separate guests. Each effect observation includes all
registry and both journal bytes, with padding initialized to zero; descriptors
and kernel program IDs remain separately observed because their numeric values
are guest-specific. At all 24 in-flight observations the old syscall has not
returned, entered is set, stop is clear and timeout is zero. All nine successfully
closed descriptors report EBADF through `fcntl(F_GETFD)`.

The same fixture-free L1 image is read in place: Linux 7.1.8 / LLVM 18.1.3,
four CPUs / 1 GB, SHA256
`1d1d9af62b9402bd05f1d4c7090e6010f212f22cb5dc6531be3bd82da1efae08`.
The complete frozen compiler is restored from the preceding runtime record.
This allocator-test image predates the latest declared-native registration
image. No native-set entry or KOperation is added. Native Linux runs separately
with the same C runtime policies using native syscall adapters; its source
entries execute the original x86 Linux body. It loads the same component images
for the descriptor baseline but does not execute their BPF source entries.

[Actual verifier data](loaded-effects-verifier.csv): final manager 5,675
processed instructions, components 645 each, under the unchanged 1,000,000
limit. Run 04 manager processes 5,669. Manager level-two logging supplies the
complete independent-function trace but no stack-depth summary; no depth is
inferred. Components have stack depths 24+0+0+0, four functions and 260/262
translated slots with 1,110/1,119 JIT bytes. Both component objects are
byte-identical to the preceding reference test and across all five effect runs.

[Timings](loaded-effects-timings.csv), final native/compiled medians:
load 8.300/2.045 ms; publication 0.240/1.480 µs; retirement 67.787/72.371 µs.
The full closed-entry window is 144.454/203.240 µs, with ranges
136.764–419.030/72.092–295.477 µs. It includes deliberate refusals, old-call
release/join, partial effect rollback and fresh scans. Loading precedes closing
entry. This is a controlled switch-window measurement, not isolated patch cost.
Release-to-join medians are 109.867/143.484 µs.

[Ordinary entries](loaded-effects-ordinary.csv) have medians 3.825/13.331 µs,
including three manager invocations, two source calls and observation transport.
The ledger adds no lookup to the source call path; these results establish no
zero-total-overhead or causal speedup claim. Shared-host scheduling and eight
switch samples per guest limit timing conclusions. [Live Linux traces](loaded-effects-trace.csv)
retain 7,097/8,035 allocator calls, including 4,612/5,470 BusyBox calls, with
no recorded trace loss. Those real native kernel calls establish path relevance
and remain distinct from the 272 private compiled source calls.

## Retained failures and regressions

[Run 01](../../results/rt-loaded-effects-20261012-01/) completes the native test
but rejects the compiled manager with EINVAL at 180 processed instructions:
`arg#3 reference type('UNKNOWN ') size cannot be determined: -22` in
`ebpfos_program_reference_load`. The larger caller exposed its independently
callable `void *` instruction argument. Concrete UAPI pointer types in the
runtime source API preserve the actual arrays' BTF pointees and sizes.

[Run 02](../../results/rt-loaded-effects-20261012-02/) passes that boundary but
rejects the manager with EACCES at 2,551 instructions, `R3 invalid mem access
'mem_or_null'`. [Verbose run 03](../../results/rt-loaded-effects-20261012-03/)
uses the byte-identical BPF object and identifies the first handle read in
independent `ebpfos_program_remove_effects`, with a nullable 496-byte registration
formal. The authored runtime APIs now explicitly refuse NULL inputs with EINVAL;
no compiler-inserted Linux check, forced inlining, stronger trust promise or
verifier change is used. All three native guests complete with eight rollbacks,
nine removals and zero failures. Their compiled guests execute no source entries.

[Reference-only regression 07](../../results/rt-program-references-20261012-07/)
and [bare-loader regression 10](../../results/rt-compiled-load-20261012-10/)
exercise the concrete load API and common fixture changes in separate KVM
pairs. [Regression CSV](loaded-effects-regression.csv) retains nine loads,
eight publications and 272 source calls in reference mode, and eight loads,
128 calls and eight closes in bare mode, with zero failures in both guests.

This step couples actual loaded references to the existing effect ledger.
Complete source registration/holder discovery, ELF/BTF preparation after
handoff, independent direct calls, physical code/storage reclamation and
integration of independently loaded references with the prior generated
32-to-40-byte migration remain open. The next allocator step is that integration,
then live BusyBox-path routing. The private test contributes no replaceable-path
percentage. It provides bounded execution evidence, not a whole-kernel switching
or all-interleavings proof. No kernel change or whole-image batch was made.
Raw output and build work remain compressed under every cited results directory;
canonical IR, BTF and images are never copied.
