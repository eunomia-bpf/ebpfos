# Static publication of separate min/max caller and provider objects

The selected Linux min/max component and a caller are now separate compiler
outputs. `provider.o` contains the unchanged Linux exports, their private
helper and the prior test entries. `caller.o` contains two new entries and
actual external declarations of those exports. The final compiler metadata
pass pairs BTF function names with ELF symbols and omits native unwind-table
attributes on BPF targets. It preserves callable types, annotations, debug
scopes and executable instructions. A C++ publication tool checks every
external function against one compiled global definition by symbol,
canonical BTF prototype and the interface type-version dictionary, then
uses libbpf's standard BPF static ELF linker.

This produces `linked.o`, a bootstrap publication image containing both
components' code and data. The ordinary verifier sees every actual callee
body; the JIT gives each entry its own closure. Calls are direct BPF
subprogram calls. There is no min/max runtime lookup or switching counter
on the call path. This is static composition, not returning calls to
independently allocated resident programs. Replacement must include affected
callers and their JIT copies. The C++ linker and observer are compiler and
bootstrap/test tools, not the compiled OS loader after handoff.

Raw outputs are untracked `results/rt-direct-link-20261012-01/` through
`-07/`: compressed build commands, source snapshots, small selected LLVM
inputs, emitted objects/disassembly, BTF contracts, KVM commands/serial,
admission logs, resident export records and complete per-call observations.
[The CSV](direct.csv) retains all attempt outcomes and the final key records,
below 1 MB. Canonical IR, BTF and the L1 image are read in place. There is no
whole-image batch or canonical input copy.

The first attempt fails during static linking: `.rel.eh_frame` has a
non-executable `STT_SECTION` relocation unsupported by libbpf. Individual
loads had silently skipped those x86 unwind records. The BPF-only removal of
`uwtable` before ELF emission fixes the actual cause; executable code is not
patched. Attempt `-02` fails to compile the first repair because C++17 lacks
`std::string::starts_with`; `rfind` repairs that spelling. Neither attempt
runs KVM. Attempt `-03` completes standard linking and 16,384 matching calls.
Attempt `-04` additionally regenerates candidate contracts from the final
linked object and refuses the unresolved caller before load. These two
attempts precede the publication tool's explicit actual-import policy.
Attempt `-05` fails to compile that policy because LLVM's flags disable C++
exceptions; returning the diagnostic string fixes it without enabling an
exception dependency. Attempt `-06` passes publication layout/duplicate
refusals and the separate-guest differential. Attempt `-07` adds the stale
second-import counterexample and repeats the complete final measurement.

The final run uses archived WK `20261011T235356Z` lowering passes, LLVM
18.1.3, and the same four-vCPU KVM L1 image as the preceding loading test:
`1d1d9af62b9402bd05f1d4c7090e6010f212f22cb5dc6531be3bd82da1efae08`.
The provider input is the small final LLVM module from
`rt-loaded-exports-20261012-04`, not another extraction of the canonical
image. The caller is independently lowered through the frozen project
pipeline. Native Linux calls the original selected source exports directly,
independently of the BPF entry wrappers. Native and compiled guests run
separately. Stock budgets remain 1,000,000, with the approved generic verifier
checks in the retained image; no verifier or kernel change occurs here.

The publication tool refuses a provider with reordered `minmax_sample`
members and two definitions of the same imported export. It also refuses
a caller whose first import and both public entries are unchanged but whose
second import returns eight bytes instead of four. These are host compiler
diagnostics before relocation, not KVM execution claims. In the compiled
guest, opening the unlinked caller fails with `-ENOENT`: the Linux symbol
does not become a native fallback. Loading the accepted image admits all
four entries; the separately compiled C resolver admits its one entry.
The resolver executes once per import before the stream, matching original
source-BTF requirements against the final object's actual exported types.

Both caller entries have 183 translated instructions, 842 JIT bytes and
five JIT functions. All four component closures each process 213 verifier
instructions; the resolver processes 288. The source exports are actual
global subprogram index 2 at instruction offset 58. The observer refuses
four root/private-helper requests with `-EINVAL` and two other-entry export
requests with `-ENOENT`. The merged `.bss` map is 64 bytes, with the caller's
32-byte observation at BTF offset 32; the observer uses this actual variable
layout rather than overlaying the provider's state.

Zero failures or differences in 512 histories of 32 calls: all 16,384 source
results, call counts and six sample fields match original native Linux.
Entries alternate in eight-call blocks against one live caller state.
Windows include zero, one and unsigned extremes, and times/measurements
cross wraparound. The preceding direct-entry test and the linked callers
have the same instruction and JIT-byte counts. These counts establish code
size, not latency or zero ordinary-call overhead.

This advances step 2 to typed static publication of separate component
objects. The compiled runtime policy remains the admitted C resolver.
After-handoff loading/linking, publication of independently allocated code,
all-context quiescence and suspended-frame handling remain open. The native
executor/RCU gate in the historical substrate is not used to satisfy those
obligations: it would put OS runtime policy in native code. No switch latency,
effect rebinding, live layout migration or rollback result is claimed. The
selected min/max exports have no registrations, waits or allocation; these
tests cannot establish a general effect ledger or reference enumeration.

Publication `fa12ef3c5` also captured PX2's concurrent byte-width paragraph
in the shared implementation plan, after an earlier diff showed only the RT
row. That text remains preserved and is not validated by these RT results.
The final raw directory retains `publication-commit.diff.gz`; the
[existing shared-checkout lesson](../../../docs/dev/lessons/shared-checkout-commits.md)
records this recurrence. This is a documentation publication scope error,
not another runtime test or a change to the KVM verdicts.
