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
`/workspaces/.agent-state/full-test/`. The earlier priority table recorded
this packaging failure instead of the post-load export error.

**Repair validation.** COMPILER [1f475108cf](../../p-compiler/constant-address-users/analysis.md)
repairs the shared-constant address-import class through LLVM's existing
constant rebuilding API. IMAGE pinned its tested producer as
`census-unit-constant-users`; its generic all-root `--reuse-prepared`
continuation passes preparation in 48.82s, retaining successful products and
retrying incomplete entries without repeating source compilation.

TEST independently repeats the original retained source inputs with that
producer at tested head `bf1a761120`, uses the same IMAGE LLVM BPF backend,
and verifies emitted IR with `opt-18`. The existing production exporter
then loads and exports these fresh products in a real Linux 7.1.8 #32 KVM
guest. An isolated experimental verdict-cache directory ensures this run
starts a fresh guest; the shared source cache is untouched. Exact commands
and tool paths are in the updated configuration. Raw output is
`results/test-20261101T004859Z/`; its central log and exit record are
`/workspaces/.agent-state/full-test/20261101T004859Z.{log,rc}`.

| Repair check | Result | Time |
|---|---|---:|
| Actual `acpi_mp_setup_reset` package, IR verification and emission | Pass | 0.1943 s |
| Actual `common_cpu_up` package, IR verification and emission | Pass | 0.2239 s |
| Fresh native32 KVM load/export command | Pass; trusted tier, load and JIT/export errors zero | 13.61 s |
| Complete diagnostic including preparation | Pass, exit 0 | 14.05 s |
| Complete rung 1 KVM export and AOT boot | Pending IMAGE's continuation | — |

The ordinary verifier returns -13 for these bodies; they then load as trusted
eBPF, as required by the staged design. They are loaded/exported, not invoked.
This result must not be described as verified acceptance or a native-workload
differential.

**Limits.** The initial binary comparison did not itself bisect the
source-level cause; COMPILER's reduced fixture and repair establish the shared
constant-use error. The pinned producer/backend include the shared working
dependencies documented in COMPILER's report, not an asserted clean build of
HEAD. The previous profile's self-address export failure remains known.
Neither this focused class nor the completed all-root host preparation proves
a complete rung load or AOT boot. No coverage measurement or source replay ran.

**Conclusion.** The actual packaging regression is repaired and independently
passes fresh native32 KVM load/export. The earlier failure and source evidence
remain retained. IMAGE continues complete binding/export/link/boot through the
existing generic reuse path; rung 1 A/B remain incomplete until those steps
finish.
