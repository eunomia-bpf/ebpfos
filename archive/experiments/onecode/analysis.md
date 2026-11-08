# One shared implementation

## Question

Can the approved duplicate implementations use their existing shared modules
while preserving their callers' behavior?

## Setup

Work used the shared `main` checkout. [modules.csv](modules.csv) records path,
job, interface, static callers and remaining duplicate candidates for files in
`tools/`, `runtime/`, `kernel/kernel/ebpfos/` and `tests/`, plus the root build
and test entry points. Headers, registries, fixtures and adjacent documentation
are included. [docs/code-map.md](../../../docs/code-map.md) explains how the modules
in each area fit together. Neither file assigns code to lanes.

Host checks used Python pytest and clang/LLVM 18. The single build directory was
`/workspaces/onecode-inputs/build`. Real x86-64 KVM runs used the shared guest
package and static BusyBox. Guest helpers and the workload runner used the
existing `/workspaces/VERIFIER-inputs/build/bzImage`: Linux 7.1.8, built October
30 at 01:49 UTC with clang/LLD 18.1.3. The workload control used that same native
kernel in both the native and AOT roles, with a static workload printing a
stable result and its own elapsed time. This checks orchestration, rotation,
timing extraction and output comparison; it does not establish AOT execution.

Entry, owned-epoch and mixed-entry checks reused the matching source-built
fixtures under `/workspaces/v-inputs/`. Their controllers were rebuilt against
the changed `runtime/link/entry_bpf.c` before the guest runs. Their kernels were
Linux 7.1.8/7.1.8+, built October 27–28 with clang/LLD 18.1.3. Exact paths and
versions are in [config.json](config.json) and the raw guest `version.gz` files.
No kernel changes were made for this task. Memory availability was checked
before guest launches. Raw output remains under `results/onecode-20261030/`.

## Changes

| Review id | Shared implementation and preserved behavior |
|---|---|
| ONECODE-001 | `tools.kvm_guest.run_test` adapts pytest to the existing guest launcher. Test callers moved and `runtime/tests/guest.py` was deleted. Command-output assertions remain. |
| ONECODE-002 | `tools.eval.whole_image.image_workloads` runs native, AOT and entry-linked workloads. `tools/aot/boot.py` was deleted. Existing arm setup, CSV fields, timing policy and return values remain. Measurement uses the evaluation command. |
| ONECODE-003 | Scope readers import the existing JSON/JSONL readers in `scope_interval`; this also includes the overlapping body-record reader. |
| ONECODE-004 | Refusal and PCID readers import the existing text readers in `running_coverage` and `ptview`. |
| ONECODE-005 | Regression snapshots import `rebuild_snapshot.packed`. |
| ONECODE-006 | The sched-ext baseline imports `baselines.tty.packed`. |
| CONFORM-014 | The pre-existing boot diagnosis module imports `tools.kvm_guest.wait_for_guest_memory` under its existing name. Its source and focused controls are now tracked. No bisection experiment is claimed here. |
| CONFORM-015 | Byte hashes use `publication.digest`, with the old names exported as import aliases. Keeping this owner preserves publication's isolated imports. The image-preparation file hash remains with CLEANUP. |
| CONFORM-017 | Checkpoint reports import `call_free_closure.complete_loaded`. |
| CONFORM-019 | The evaluation argument report imports the existing evaluation CSV writer. Componentizer does not import evaluation. |
| CONFORM-020 | Retained-run reports use `hub_checks.read`. |
| CONFORM-022 | Scope reports use the existing CSV table and JSON save functions. Field order and newline behavior remain. |
| CONFORM-023 | Entry and epoch APIs describe their objects and call the existing complete-object transaction functions. Those functions alone build the BPF transaction attributes; flags, migration and expected-object arrays remain available. |
| CONFORM-024 | Saved command decoding and source relocation live in `compile_original_unit`. Native building re-exports the decoder; configured compilation and layout rebuilding call the same helpers. Compiler-side ownership preserves the standalone compiler command. |
| CONFORM-026 | Scope diagnostics read section data from the existing `tools.aot.elf.ELF` reader. Generic diagnostics may omit the machine check; normal ELF callers retain it. NOBITS filtering remains. |

The CONFORM-016, CONFORM-018 and CONFORM-021 findings overlap the ONECODE helper
merges and were not submitted twice. Candidate records retain the kept module,
removed implementation and callers. Decisions and corrected ownership details
are under `/workspaces/.agent-state/ebpfos-lanes/ONECODE/review/`.

Compile, package, verification, JIT and image-link consolidation remains with
CLEANUP. The inventory marks its streaming file-hash duplicate accordingly. The short
compiler refusal CSV writer also remains inventoried as a duplicate: the
operator explicitly limited CONFORM-019 to evaluation writers and forbade
componentizer importing evaluation.
Earlier speculative pipeline and image candidates were corrected: related
stages are not established whole-module copies, and `image_export.c` already
includes the shared loader. Those paths were not changed by ONECODE. The
specifically approved entry-transaction and source-command helper merges above
preserve their existing interfaces.

## Results

[results.csv](results.csv) records the checks and raw evidence paths.

| Check | Result | Raw evidence under `results/onecode-20261030/` |
|---|---|---|
| Inventory schema, existing paths and corresponding map rows | Pass | `inventory-final-check.log` |
| Workload runner host behavior | Pass | `workload-unit.log` |
| Workload runner real KVM control | Pass; stable outputs match | `workload-kvm/comparison.csv`, compressed serial and exports |
| Shared guest host behavior | Pass | `guest-unit.log` |
| BusyBox, kernel BPF execution/rejection and bounded-loop guest controls | Pass before and after restart | `guest-kvm.log`, `restart-guest-kvm.log`, guest raw directories |
| Shared reader, writer and report helpers | Pass before and after restart | `helper-unit.log`, `restart-helper-unit.log` |
| Boot diagnosis helper use | Pass | `restart-bisect-unit.log` |
| Saved compiler command decoding and relocation | Pass after import repair | `recipe-focused-fixed.log`, `source-command-fixed.log` |
| Publication and restoration imports | Pass after import repair | `artifact-import-unit.log` |
| ELF section decoding on real native and BPF objects | Pass; section bytes match the previous reader; sections without stored bytes are omitted | `section-reader.log` |
| Real entry-link transaction controls | Pass | `entry-kvm.log`, `entry-kvm/` |
| Real owned-layout migration and native oracle | Pass | `epoch-kvm.log`, `epoch-kvm/` |
| Real mixed-entry transaction controls | Pass | `mixed-kvm.log`, `mixed-kvm/` |
| Shared full `make test` after restart | Failed outside the consolidation changes; see details below | `make-test-shared-restart.log`, `.rc` |
| Additional compiler checks | Interrupted; no completion or passing result claimed | `compiler-test-restart.log`; no exit receipt |

The initial source-command import direction failed when the compiler ran as a
standalone script. Moving the shared decoder into the compiler module repaired
it. The initial byte-hash import direction broke publication under Python's
safe-path mode; keeping `publication.digest` as the owner repaired that case.
Both failed logs and passing checks remain. A separate initial host bootstrap
failed during another task's native-entry header move; its diagnostic is kept
in `recipe-unit.log`.

The 07:38 UTC storage fault killed the full test run recorded in `make-test.log`.
That partial run is not a pass. Completed guest exports and focused logs
survived. The shared guest KVM checks and helper controls were rerun after the
restart, and a fresh serialized full test was requested.

The completed shared full run failed in the named constant-pool control,
source-key watcher input fixture, image-resume recipe controls, and AOT export
controls missing their load-results fixtures. Those failures are outside the
consolidation changes. In particular, image preparation and export stay with
CLEANUP. The complete output and exit status are retained here from
`results/storage-symbols/make-test-post-crash-venv.log`. ONECODE cancelled only
its own still-queued duplicate request after retaining that completed shared
result. The host failure prevented the compiler target from running, so the
compiler target was launched separately. That additional run has no completion
receipt and its process and temporary environment are absent after the later
environment recreation; the partial output is retained as interrupted. A
passing full suite or completed compiler target is not claimed.

## Limits

Static caller discovery cannot resolve every dynamic import, generated path or
external user. The inventory describes the inspected shared working tree,
including files being changed by other tasks. Later additions and removals need
matching inventory and map changes. Similar test fixtures or generated headers
do not by themselves establish duplicate product implementations.

Host comparisons and mocked guest controls are diagnostics. Runtime claims
above are limited to the recorded real KVM controls and their prepared fixture
kernels. They do not establish whole-image execution, performance or coverage.
The workload control uses a native kernel in both roles. No coverage census or
measurement command was run by ONECODE.

## Conclusion

The approved copies now use the shared implementations, and callers retain
their existing interfaces and focused behavior. The module inventory and code
map describe the inspected source structure without code ownership by lane.
The focused host and KVM controls pass. The completed shared full run failed
outside these merges; its raw result is retained rather than reported as a
pass. The additional compiler run was interrupted. These limits do not change
the completed focused and KVM results; global test failures remain for the
compiler and image-preparation work that is outside this task.
