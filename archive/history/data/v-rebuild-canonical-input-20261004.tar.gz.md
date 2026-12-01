# v-rebuild-canonical-input-20261004.tar.gz

Recorded 2026-10-10 from `results/v-rebuild-canonical-input-20261004.tar.gz`. Run date 2026-10-04 (name); workstream V; stored allocation 20,480 bytes.

The existing committed analysis describes the experiment and its inputs:

From [docs/history/2026-10-10-v-verifier-rounds.md](../../../docs/history/2026-10-10-v-verifier-rounds.md):

> I started a corrected full run with the committed machine pass, then the
> shared `/tmp/p-atomicxor8-20261003/` IR and image disappeared before the
> splitter could read the IR. The failed setup log is
> `results/v-native-initializer-999-20261003/inventory.log`; it has no guest
> result. An exact copy of the image survives at
> `.build/m3-slice-runtime/original-bzImage` (SHA-256 `65dcb7cd92d23fc92fd259ba1cb888f390c5dded187fde2adc1e973afc388d80`),
> but no copy of the original linked IR was found. Two rebuilds from the pinned
> kernel commit and Clang 18.1.3 produced image SHA-256 values
> `d0f1e4bbee438b026e176471c7b44bd44be0082b0640dfa39377b472cc5382f2`
> and `f2c049c3e761fd7d16534a3f8927998ed0191b8a34704fb0a147a8f0794246e1`,
> with sizes 6,444,032 and 1,950,720 bytes versus the frozen 2,851,840 bytes.
> The first used the config fragment; the second used the saved resolved
> BusyBox-minimal config. Neither is the canonical matching build, so neither
> was used for a census. Build and config logs are in
> `results/v-rebuild-canonical-input-20261004/`; the mismatched temporary
> outputs were deleted. The six standard dead-entry retry admissions were not
> rerun for this rule. The last **completed combined** frozen-set metric remains **260 BPF /
> 101 stock-verifier admissions**, with four previously measured composed
> BusyBox functions. Neither these trials nor their arena compat maps establish
> type verification of arena contents; arena compat provides isolation.

No explicit invocation was recovered from the selected text; the existing analysis and member names identify inputs where available. Tool/image identity is unknown unless present in the CSV.

Observed results (source statements, including failed attempts):

- `v-rebuild-canonical-input-20261004/build-driver.log`: subprocess.CalledProcessError: Command '['nice', '-n', '10', 'make', '-C', '/tmp/p-atomicxor8-20261003/kernel-src', 'O=/tmp/p-atomicxor8-20261003/build', 'LLVM=1', '-j8', 'bzImage']' returned non-zero exit status 2.
- `v-rebuild-canonical-input-20261004/rebuild-minimal.log`: CC      kernel/panic.o
- `v-rebuild-canonical-input-20261004/rebuild-minimal.log`: CC      arch/x86/boot/compressed/error.o
- `v-rebuild-canonical-input-20261004/rebuild-minimal.log`: Kernel: arch/x86/boot/bzImage is ready  (#1)
- `v-rebuild-canonical-input-20261004/rebuild-expert.log`: CC      arch/x86/boot/compressed/error.o
- `v-rebuild-canonical-input-20261004/rebuild-expert.log`: Kernel: arch/x86/boot/bzImage is ready  (#1)

The extract contains 11 observation/field/table rows from 0 parsed structured files. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: the observed outputs remain historical facts for this source/tool/image combination. Native/eBPF coexistence, native imports, bytecode rewriting and changed verifier semantics from this era are retired by [the current design](../../design.md). A result using those mechanisms is not current compiler admission or an eBPF kernel boot. No fresh execution or current-version equivalence is inferred here.

Inspection listed 6 regular files and read 6 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Reader inspection version: 7.

CSV extracts: [v-rebuild-canonical-input-20261004.tar.gz.001.csv](v-rebuild-canonical-input-20261004.tar.gz.001.csv).
