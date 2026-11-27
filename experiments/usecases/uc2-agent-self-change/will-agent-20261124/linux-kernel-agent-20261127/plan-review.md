# Plan review (2026-11-27)

Fresh read-only reviewer linux_plan_review inspected the plan and existing
profile/build implementation. Verdict: no scientific or execution blocker.
The build-disk/profile-kernel path stages kallsyms, emits BUILD_START/END and
uses the shared RIP sampler. The workload is the official7.1.8 tinyconfig then
make-j4 vmlinux. Whole-vCPU co-run attribution is correctly limited to screening;
matched scoped paired execution must establish candidate benefit. Five-pair
rules, failure retention and coordinator-cohort non-repetition are explicit.
The example --duration spacing was corrected before commit/preparation.
No extra gate, test or profiling run was requested.

## Follow-up1: retained prefix and two C versions

The same reviewer inspected the proposed definitions and frozen source
contracts. It found no semantic defect blocking production/admission.
For kernel_init_pages, the two actual callers pass a contiguous buddy range;
the frozen direct mapping makes kmap/kunmap an address/no-op pair and the
existing architecture clear_pages accepts the whole range. Positive-count
handling preserves non-positive no-write behaviour and avoids zero-length
entry into an unrolled architecture loop. KASAN disable/enable stays outside.
For __rmqueue_pcplist, rmqueue_bulk returns the number actually appended and
both call paths hold the PCP lock, so added-count0 is equivalent to the second
empty-list test. Accounting, removal and bad-page retry remain.
The conclusion is limited to legal allocator inputs, the original lock
contract and declared configurations, not arbitrary page/list states or a
BPF proof. Real producer, ordinary/site and execution results remain needed.

## Follow-up2: C memset zero-range version

Final static follow-up found no semantic defect for legal contiguous allocator
ranges. The positive count, original configuration fallback and KASAN interval
remain; unsigned-long length arithmetic does not overflow in the frozen
x86_64 valid-order range, and memset zeros the same bytes. This is limited to
the stated direct mapping/configurations and valid allocator inputs. LLVM may
emit an intrinsic, expansion or a provider call; the presence of a resident
memset symbol does not establish actual binding or ordinary/site admission.
