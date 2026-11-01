# Rung 1 packaging regression

**Question.** Does the final native-address packager retain the ability to
package the actual rung 1 source bodies before KVM loading?

**Setup.** IMAGE's existing all-root continuation reused the completed lowered
source without repeating compilation. The production recipe selects the final
`census-unit-ready` in IMAGE `1495fb11bc`, declared as COMPILER `43df0040b1`.
The intended verifier/export guest remains the unchanged matching native32
image; this attempt failed before starting that guest. The earlier partial
export is not used as a completed image input.

TEST retained the actual failing source bitcode and failure receipts under
`/workspaces/TEST-inputs/rung1-packaging-failure/`. It ran each identical input
through the previous pinned and final packager under the shared test lock.
The exact commands are in [config.json](config.json); per-command output and
return codes are in `results/test-20261101T003413Z/`.

| Check | Result | Time |
|---|---|---:|
| Production all-root packaging with final packager | Fail, stage 1 exit 1 | 1221.95 s |
| `acpi_mp_setup_reset`, previous pinned packager | Pass, exit 0 | 0.0407 s |
| `acpi_mp_setup_reset`, final packager | Fail, SIGABRT (-6) | 0.1864 s |
| `common_cpu_up`, previous pinned packager | Pass, exit 0 | 0.1578 s |
| `common_cpu_up`, final packager | Fail, SIGSEGV (-11) | 0.3748 s |
| Rung 1 compiled-body KVM load and AOT boot | Not reached | — |

The abort prints `corrupted size vs. prev_size in fastbins`; the segmentation
fault has no diagnostic text. The production command and failure receipts
remain in `results/rung1-minimal/self-address-repair/`. Central runs
`20261101T001220Z` and `20261101T003413Z` both have actual exit 1 records under
`/workspaces/.agent-state/full-test/`. The priority function table now records
this packaging failure instead of the earlier post-load export error.

**Limits.** The comparison isolates a regression between the pinned packager
profiles on these actual inputs. It does not bisect the source-level cause or
prove that the previous profile is suitable for the complete image: its
self-address export failure remains known. No new verifier result, complete
rung load or AOT boot is claimed. No coverage measurement or source replay ran.

**Conclusion.** The final packager fixes the earlier address-export example
but crashes before the full rung can reach KVM. COMPILER/ASM received the actual
inputs, errors and rerun commands, and its resume script queued the repair.
IMAGE received the same handoff. The generic repair must retain the address
fix; successful preparation should be reused through the existing path.
