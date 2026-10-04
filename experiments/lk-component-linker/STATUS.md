# LK component linker status (2026-10-04)

Implemented source-IR component extraction, M3 contract/dependency planning,
and a stock-freplace export loader in
[`tools/componentizer/component_link/`](../../tools/componentizer/component_link/README.md).
No kernel or verifier changes. This is a verified static-link foundation and
one-level export binding, **not the complete requested component runtime**.

## Multi-entry component follow-up

The linker now accepts repeated `--entry`, keeps each generated entry's program
section, and provides `--scalar-entries` for one diagnostic entry per member.
`--layout` records which entries reach each member. `--stub-imports` creates
typed, global placeholders for explicitly selected imports; entries must not
be published until every placeholder is bound. Original export bodies compile
separately, without source rewriting. Host extraction/section/BTF diagnostics
pass (`multi-entry-host-final.log`).

Four-vCPU KVM loads **two programs from one component object** and measures
actual kernel function-info copies. Its shared member is global in both entry
programs: **duplication factor 2**, one copy per reachable entry. The ELF has
one body. The alternative binds one loaded export into two entry programs:
**export-body factor 1 plus two stubs**. Globals are verified once per program,
not once per object.

| Measured fixture choice | Programs | Shared body JIT bytes | Stub JIT bytes | Median ns/call, entries 1 / 2 |
| --- | ---: | ---: | ---: | ---: |
| Per-entry copy | 2 | 112 (2 × 56) | 0 | 3.066 / 2.461 |
| One dynamically bound export | 3 | 56 | 56 (2 × 28) | 3.066 / 3.066 |

`report.py` selects **per-entry copy** for this member using the lower mean of
the per-entry median costs. Body-plus-stub bytes happen to tie; dynamic binding
adds a program and trampolines (not included in those byte counts). This makes
no placement decision for unmeasured kernel members. The fixture run loads
**six programs total**: one scalar diagnostic, two copy entries, two stub entries
and one export. It admits **zero cohort functions** and composes **zero linked
BusyBox functions**. All measured paths return the expected result, and detach
restores the unbound placeholder. This is not live epoch rollback.

Raw: `results/lk-component-linker-20261004/multi-entry-final-timing/`
(`console.log`, `summary.json`, entry layouts, compiler and image identities).
The image is the diagnostic timing image described below, not S's image; these
costs cannot be compared directly with S's **13.4–14.1 ns** linked path or
**141–149 ns** native boundary. Verifier times: scalar diagnostic 2,144 us, copy
entries 7,067 / 2,837 us, stub entries 2,472 / 2,348 us, export 451 us. Export
load wall time is 945,340 ns, separate from pure verification time. Samples use
1,024 calls, 33 samples per entry, first three discarded; outliers reach 31.44
ns/call. The earlier generic-stub run has copy medians 2.480 / 2.764 and dynamic
medians 3.086 / 3.086 (`multi-entry-generic-stubs-timing/`); entry variation and
shared-host scheduling limit the precision of this placement comparison.

The two selected cohort members also compile into one object with **two entries**,
but the pinned verifier still rejects it: **0 programs / 0 of 2 admitted** versus
the paired per-function **2 of 2**. Raw compilation: `multi-entry-cohort/`;
admission: `multi-entry-generic-stubs-pinned/console.log` (390 us for the first
rejection; the fixture's six programs load before the cohort probe). This is an
explicit subset diagnostic, not a complete ownership component or a full
1,031-function linked census. No cohort per-call cost was measured.

The refreshed M3 manifest has 1,235 candidates; the paired 1,031-function join
has **341 unique / 235 ambiguous / 455 unassigned** members and 106 selected
candidates (`current-manifest-plan.json`). R's separate run remains
**25 substituted / 22 exercised**, with no LK composed gain claimed.

L1 also rejects an extended program during admission (`ebpfos_check_program`,
`is_extended`) and requires exclusive map leases. Fresh importer loading alone
cannot implement safe epoch publication of a freplace graph. Sealing before
attaching would bypass that property and is not a solution. The updated design
uses the handle-bound L1 entry for general cross-component calls; package
admission and integration with that path remain unfinished.

## Earlier single-selector diagnostic

The pinned four-vCPU KVM run has three source-derived synthetic fixture members
in one object/program. The shared callee has one body and two member callers.
Its original source-static linkage becomes global BTF linkage. The kernel
accepts the BTF and logs exactly one independent validation for each member,
including the shared callee. Four function-info records include the carrier.
The same run loads two importer carriers and one extension export, and binds
that one admitted extension to both importers. Raw:
`results/lk-component-linker-20261004/pinned-final-census/console.log` (the
fixture succeeds before the separate cohort rejection).

Actual mismatch/graph results:

- Stock freplace accepted an `int` versus `u64` return-width mismatch in the
  initial diagnostic (`pinned-compact/`). The loader now refuses it with
  `-EPROTOTYPE` using the actual object and target BTF. Host contract tests also
  refuse unknown or unequal shared M3 type versions.
- Attaching an extension to another extension fails with
  **`Cannot recursively attach`**, errno 22. This happens before instruction
  verification; load-order changes and initial stubs do not remove the ban.
- `BPF_LINK_UPDATE` on the freplace link fails with errno 22. Detaching both
  links restores both original fixture implementations. This is a detach
  test, **not L1 epoch publication or transactional live rollback**.
- A freplace program has one export entry. Sharing that entry among compatible
  importers does not make every global member in its object an independently
  callable shared export. An export needs its own entry program, with one
  member copy per reachable entry; that duplication is now measured above.

The full 1,031-function static plan against U's paired cut census records
**336 uniquely assigned / 229 ambiguous / 466 unassigned** members and 105
selected M3 candidates. Over all 1,227 candidates, 4,706 imports pass unique
owner/prototype/shared-version matching, 4,963 are refused, and 17,089 have no
component export owner. The dependency-first schedule identifies seven cyclic
SCCs. These are static candidate edges, not loaded programs or measured native
transitions. Raw plan: `results/lk-component-linker-20261004/link-plan.json`.
M3's manifest is ownership evidence, not exclusive ownership proof.

Pinned-cohort admission probe:

| Scope | BPF compiled functions | Admitted functions | Programs loaded | Verification |
| --- | ---: | ---: | ---: | --- |
| U's paired per-function cut census | 855/1,031 | 140/1,031 | Per-function census | Existing U raw batches |
| Two selected `task_struct` members, per-function baseline | 2/2 | 2/2 | 2 | Existing U raw batches |
| Those two members linked as global functions | 2/2 | **0/2** | **0** | Rejected in 140 us |

The linked members are `native_send_call_func_single_ipi` and
`native_smp_send_reschedule`. They form an explicit admission diagnostic
subset, **not the full M3 `task_struct` component**. The latter global receives
an unconstrained scalar CPU argument, and the stock verifier rejects
`invalid access to map value, value_size=8 off=536870904 size=8` /
`R4 max value is outside of the allowed memory range`. Per-function synthetic
entry admission cannot imply independent global-function admission.
No source body was rewritten to avoid this rejection.

LLVM 18's existing U assembler spelling workaround was required once. The
existing BTF line normalizer removed two duplicate source-location records;
executable sections and function BTF remain unchanged. The earlier unnormalized
line-info failure, the system-libbpf unsupported-global-data probe, and the
initial optional-BTF drop are preserved in the raw run. Final census uses U's
syscall global-data libbpf probe and the same L1 component flags as its paired
baseline. Compiler: Clang/LLVM **18.1.3**. P/U/ABI plugins are the paired cut's
`b691a797` snapshots. Pinned image SHA-256:
`7767923836531a11a5d2964facd290364dc481f74cbf6a5a9f821d36208d908f`.
Raw compilation: `task-global/`; final admission: `pinned-final-census/`.

Fixture call timing (four vCPUs, CPU 1, 1,024 dependent xorshift calls per
sample, 33 samples, first three discarded):

| Path | Median ns/call | Evidence/limit |
| --- | ---: | --- |
| Intra-component global call | 2.764 | LK fixture |
| One export bound into first importer | 3.369 | LK stock freplace fixture |
| Same loaded export, second importer | 3.066 | LK stock freplace fixture |
| First importer after both links detached | 2.764 | LK fixture |
| S's current linked call | 13.4–14.1 | Different image and call path |
| S's current native boundary | 141–149 | Different image and call path |

**The LK costs are not a same-image comparison with S.** The pinned minimal
image has `CONFIG_NET=n`; stock syscall `BPF_PROG_TEST_RUN` returns errno 524
there. Timing uses the existing `CONFIG_NET=y` test image, SHA-256
`af0d0727a7a349ad748a572d518170f3f7cd8d576e17fcf53aabe1145a167e39`, guest
`7.1.8-00269-gb809cfaaf37b-dirty`. Outliers reach 35.94 ns/call. Raw:
`results/lk-component-linker-20261004/timing-final/console.log`. The static
fixture verifier reported 347 us; two importer loads reported 3,050 and
2,619 us; export object load wall time was 199,660 ns (not pure verification
time). All paths returned the expected scalar results. This is fixture
execution, not Linux-function substitution.

**Main metric: no linked BusyBox function gain claimed.** R's previously
reported 25 substituted / 22 exercised remains a separate run. No full
1,031-function linked admission census or linked BusyBox composed run completed.
Arbitrary dynamic freplace graphs, cycle patching and epoch-safe importer
relinking remain unimplemented under the demonstrated stock constraints.
Multi-entry static linking is supported. S/R/M3/U integration requirements are in
[`COORDINATION.md`](COORDINATION.md). Arena compat isolation is not verification.
