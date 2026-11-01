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
| Complete Native32 KVM export | Pass, diagnostic cohort | 2198.45 s |
| Native32 production AOT link | Pass | 145.94 s |
| Native32 AOT/native boot comparison | Fail before AOT guest completion | 4.71 s |

The ordinary verifier returns -13 for these bodies; they then load as trusted
eBPF, as required by the staged design. They are loaded/exported, not invoked.
This result must not be described as verified acceptance or a native-workload
differential.

**Completed Native32 diagnostic.** The same all-root production continuation
now finishes packaging, binding and full KVM export successfully; the normal
AOT link also succeeds. Its native workload control exits 0. The linked
Linux 7.1.8 AOT #41 image fails during early boot, before the guest workload
can run: a NULL write at 0x63, RIP `bpf_jit_alloc_exec_limit+2`, with caller
`do_clear_cpu_cap+0x76`. The kernel reports a panic while killing the idle task.
Serial output is in `results/rung1-minimal/constant-use-repair/boot/`; the
combined central run `20261101T004500Z` has actual exit 1.

The exported `do_clear_cpu_cap` has a PLT32 relocation at offset 0x72 to
`bpf_jit_alloc_exec_limit` with addend -2. That gives a call target of helper+2
and return offset 0x76, matching the panic. Its other call also points into an
unrelated BPF helper. The original Native Linux disassembly instead makes two
direct self-calls. Raw `boot-call-relocations.json` and
`native-do-clear.disasm` preserve the comparison; the actual source/load/BPF
and exported object are pinned at
`/workspaces/TEST-inputs/rung1-boot-failure/`.

This is the known pre-repair singleton-call JIT class, not a new packaging
failure. The existing generic kernel fix is covered by the
[call-boundary PoC](../../aot/a3d/rung1/self-reference/analysis.md). Matching
Native49 full source compilation exits 0 and its existing full preparation is
active. That continuation already schedules the existing B function after
binding/export; the planned second pytest launch is not run. IMAGE and PCTX
received the actual boot failure and rerun command and were resumed to follow
this class and the matching build window.

**Limits.** The initial binary comparison did not itself bisect the
source-level cause; COMPILER's reduced fixture and repair establish the shared
constant-use error. The pinned producer/backend include shared working
dependencies, not an asserted clean build of HEAD. Full Native32 load/export
success does not establish correct calls or a bootable repaired image. The
introducing commit for the older kernel's singleton-call assumption is not
isolated here. Neither the focused Native49 source check nor completion of
its full source compiler establishes complete current-rung A/B. No coverage
measurement or source replay ran.

**Conclusion.** The actual packaging regression is repaired, including the
complete retained Native32 KVM export. Its AOT boot now exposes the known wrong
self-call target during CPU initialization. Native32 remains diagnostic;
matching Native49 complete load/export and AOT boot remain unfinished. No
second source, full preparation or B launch is started.
