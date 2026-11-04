# Runtime and kernel test consolidation, 2026-10-27

ORGT moves Python discovery to `pytest.ini` and adds `make test` for host
and LLVM lit tests, plus `make kvm-test` for real guest tests. Install
`requirements-test.txt` into the Python environment used by Make; override
`PYTHON` when using a virtual environment. `KERNEL_IMAGE` selects an existing
bzImage. Guest tests do not build or replace the kernel.

Python tests no longer run themselves through per-file `__main__` blocks.
Shared pytest setup builds the source-unit reader, entry reservation tool,
native version extractor and source-effects reader on the node disk, with
compiler dependency files. These tests previously required callers to set
environment variables manually. Real tools and IR are used; mocks remain host
diagnostics. CLI-only memory-open, source-retirement and batch compatibility
controls are collected by pytest. ELF host checks now use pytest directly.

The adjacent [deletion table](2026-10-27-orgt-runtime-tests.csv) records each
removed path and its reason. Checked-mode tests concern the run-time-check
route retired on October 25. Root-publish guest tests refer to an ioctl absent
from the current UAPI. Handle-runtime controls are superseded by journals.
The shared guest debug-exit helper stays because current tests use it. ELF
closure coverage stays, with a generic unresolved-import fixture instead of
the retired executor-root caller.

The declared-environment test now checks source-control before native import,
which is its safety requirement, rather than requiring it to precede the
check-scope metadata pass as well.

## Real guest evidence

Command: `make kvm-test PYTHON=/var/tmp/orgt-venv/bin/python
KERNEL_IMAGE=/workspaces/canonical/rt-source-refresh-20261018-01/bzImage
RUN_ID=orgt-guest-20261027`. Raw serial and observation JSON remain under
`results/orgt-guest-20261027/{poweroff,timeout,controller-death}/`.
The existing frozen kernel was read in place, with 512 MiB and one CPU per
guest. Host available memory was 25 GiB before launch. All three cases passed:
poweroff returns 0, the watchdog returns 124, and controller death returns -9
with no surviving guest or watchdog. The [result CSV](2026-10-27-orgt-guest-results.csv)
retains timing and cleanup observations. These are guest lifecycle tests;
they establish no new BPF admission, Linux body equivalence or kernel switch.

The final `make test` passes 862 host tests with one retained-manager input skip,
and the lit suite passes. `make kvm-test` passes six real guest cases with
nine prepared-input skips; the migrated BusyBox case separately passes in
real KVM. The [validation extract](2026-10-27-orgt-runtime-validation.csv)
records these scopes. Frozen-list readback is recorded below. The
compiler, verifier and production runtime are not changed by this step.

The shared kernel runner is also exercised by the real BPF load/run/reject
probe and both upstream may_goto probes. `results/orgt-kernel-tests-20261027/`
contains their serial receipts and JSON outcomes: three passes. The BPF
fixture returns 42, while its invalid-register variant is rejected; the
arena walk accepts the guarded form and rejects the ordinary backedge.
These are small kernel regression controls, not Linux whole-image results.

The [complete KVM attempt extract](2026-10-27-orgt-kvm-results.csv) also cites
`results/orgt-guest-framework-20261027/` (the three lifecycle passes; an
initial host compilation of the new kernel probe failed before launch),
`results/orgt-kernel-bpf-20261027/` and
`results/orgt-kernel-bpf-fixed-20261027/` (two failed fixture attempts).
The first fixture assumed a network-enabled kernel, and the second supplied
an unsupported repeat count to syscall-program test-run. Both waited for
poweroff in a minimal kernel that instead halts. Their real failures remain
visible; the final fixture uses syscall programs, no repeat, and completion
receipts before host shutdown. No compiler or kernel behavior was changed
to make these tests pass.

The lit suite runs FileCheck over the actual subtraction pass diagnostics
and output, then compares three excluded loops with llvm-diff and 4,096
arithmetic outputs in native host libraries. An initial plugin build exposed
the known missing-header/non-PIC libbpf recipe problems. Shared test support
now builds its own PIC libbpf from the kernel sources under /var/tmp.

Seven former Python guest runners are pytest cases. Their prepared inputs
are supplied through one GUEST_CONFIG JSON. The arena-storage and may_goto
shell runners are replaced by pytest cases using the shared guest launcher.
Prepared cases without their required input configuration remain explicit
skips. See [test usage](../../docs/testing.md).

The three native source-type failures were test setup: system pahole 1.25
cannot accept the requested BTF features. Setup now uses the retained pahole
1.31 when available, or the caller-selected RT_NATIVE_PAHOLE. It also supplies
the entry-body tool and the whole-image batch extractor to tests previously
skipped for missing environment variables. All seven focused repair cases
and eight source-IR cases pass after setup is corrected.

Final command output remains under `/var/tmp/orgt/` as host diagnostics.
`results/orgt-final-guest-20261027/` retains six passing KVM cases; that command
also initially found a new entry-link test with no supplied module inputs.
The new test now reports the missing external input as a skip. The repeat
under `results/orgt-final-kvm-20261027/` passes all six available cases.
`results/orgt-busybox-20261027/` retains a semantic fixture failure caused by
firmware terminal escapes sharing its first output line; a preceding newline
repairs framing, and `results/orgt-busybox-fixed-20261027/` passes both output
assertions. All attempts are retained in the KVM CSV. No failed fixture
attempt is counted as a passing kernel test.

## Frozen names

Before publication the existing final-stage replay ran on all frozen name
lists using `results/wk-20261027T160117Z` and
`/workspaces/ebpfos-orgc-inputs/frozen-names.json`, with two host workers,
work under `/var/tmp/orgt-frozen` and output under `/var/tmp/orgt/frozen`.
The saved LLVM compiler and saved lowered IR were used directly and through
the compiler driver. The [frozen extract](2026-10-27-orgt-frozen.csv) records
byte-identical objects and matching recorded objects for all 3,388 compiled
members of the 3,707 old names, all 1,997 current names and all 1,465 historical
names. There are zero changed outputs. The 319 saved earlier-stage failures
remain failures and are not recompiled or promoted. This is final-stage
routing equality, not a fresh whole-image compilation, admission or binding
result. The test framework changes no production compiler source.


The later unified host run found one more retired runtime control:
`test_memory_owner_open.py` extracts `memory_open` but supplies an
`ebpfos_file_view_open` stub and requires its binding-failure unwind. The
current kernel edit removes that hook and its include from `drivers/char/mem.c`,
leaving the original Linux dispatcher. The test is deleted and its reason is
added to the deletion CSV. This is a host-fixture retirement, with no new KVM
claim; the earlier execution counts above describe the earlier runtime step.
