# LK component linker status (2026-10-04)

Implemented source-IR component extraction, M3 contract/dependency planning,
and a stock-freplace export loader in
[`tools/componentizer/component_link/`](../../tools/componentizer/component_link/README.md).
No kernel or verifier changes. This is a verified static-link foundation and
one-level export binding, **not the complete requested component runtime**.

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
  callable shared export. Loading an extension per export would copy bodies,
  contrary to the requested architecture.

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
Arbitrary dynamic graphs, cycle patching, shared multi-export components, and
epoch-safe importer relinking remain incompatible with the demonstrated stock
freplace mechanism. S/R/M3/U integration requirements are in
[`COORDINATION.md`](COORDINATION.md). Arena compat isolation is not verification.
