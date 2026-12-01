# Full configured Source-to-KVM A and AOT boot B

## Question

Does the saved full project configuration complete Source compilation, load and
export its compiled corpus in KVM (A), then boot the resulting AOT image with
matching native workload output (B)?

## Setup

The coherent Native48 Source capture, optimized LTO and non-LTO startup inputs
are in `/workspaces/IMAGE-inputs/06-full/current`. They use the qualified
native-entry overlay and global-VAR metadata, including the corrected flexible
native-callee descriptor. The older incompatible retained capture was replaced
before Source started. The final export engine and differential oracle are the
qualified, symbol-preserving Native50 in `06-full/native-symbols`; the complete
manifest produces AOT51. Native50 retains the same native object and saved
feature configuration, with all compiled units rebound to its actual BTF IDs.

The compiler is the modified LLVM 18.1.3 global-type profile used by the corrected
preceding rungs. Source uses the shared unit compiler/cache, with read-only cache
policy. The frozen modified Linux 7.1.8 directory has no Git metadata; this record
does not invent a complete kernel revision. The actual image identity and QEMU
arguments remain in the raw guest command receipts.

The saved full project configuration is preserved. Its common boot workload is
BusyBox, virtio console/block and the shared BPF functional control; networking,
ext4/overlay and namespaces are not requested by this configuration. The full A
invocation uses the documented rung function check, the existing exporter, and
KVM guests with host CPU and 8192 MiB memory. The sole Kbuild directory is
`/workspaces/IMAGE-inputs/build`.

## Results

| Check | Result | Evidence |
| --- | --- | --- |
| Coherent native capture and focused engine control | Pass | `coherent-native-capture-status.json`, `engine-kvm-status.json` |
| Source compilation, census composition and final emission | Pass | `compile-06-full/0-status.json` through `3-status.json` |
| First complete function A, Native48 | Failed after 36485.430 s | `A-junit.xml` |
| Full export stage | Failed after 8498.816521 s | `native48-first-attempt/4-status.json` |
| Strong native data imports | Device-table aliases unresolved before verification | `verification-kvm-matched-jit/batch-000/run/export.stderr.gz`, `batch-012/run/export.stderr.gz` |
| Guest completion | Separate guests lacked completion receipts under the existing 1200 s deadline | `batch-005.log`, `batch-007.log`, `batch-009.log` |
| Existing symbol-retention repair | Actual native object passes the committed system-map transformation | `device-symbols-retained.map`, `device-symbols-filtered.map` |
| Native49 host relink | Build returned 0; image unqualified because BTF was disabled | `native-symbol-relink.log`, `native49-without-encoder.config` |
| Native50 device-table and source-pool KVM controls | Pass | `engine-symbols-junit.xml`, `engine-symbols-pools-junit.xml` |
| Complete corrected Native50 export and function A | Pass; JUnit suite 6454.156 s | `compile-06-full/4-status.json`, `A-native50-resumed-junit.xml` |
| First function B host snapshot | Failed before image link; required CMake assets absent | `B-native50-junit.xml`, `link-06-full/0-previous-000/0.log` |
| Complete-manifest AOT51 production link | Pass; 669.918484 s | `link-06-full/0-status.json` |
| Function B, paired Native50/AOT51 KVM boots | Pass; JUnit suite 688.696 s | `B-native50-complete-junit.xml` |
| BusyBox, virtio console/block and BPF output | Stdout/stderr match; captured console is `EBPFOS-VIRTIO-CONSOLE` in both arms | `boot-06-full/comparison.csv`, `00-*-chardev-rungconsole.bytes` |

Paths in the table are relative to `results/rung6-full/full-source`; batch paths
are under `compile-06-full/verification-kvm-matched-jit`.

The fatal aliases are the Intel cstate and uncore `MODULE_DEVICE_TABLE` objects.
Their names exist in the relocatable native object. The frozen build scripts
remove those names from the final ELF and kallsyms. Existing kernel commit
`d8428df7919fce39dae5f30692fe12826a23a4d4` already preserves this entire symbol
class; SECTION's original focused host/KVM controls are recorded in
[its results](../../../section/results.csv). IMAGE reused that committed fix in
the captured build scripts. No initializer copy, per-function exclusion, native
fallback or verifier rule was introduced.

Ordinary verifier rejections followed by successful trusted loads remain
separate from the fatal libbpf import failures. The host's generic
“transport failed” label also covers an actual guest exporter exit 1; the raw
guest output supplies the specific cause.

The first relink then exposed an unavailable borrowed pahole path. Kbuild's
configuration sync set `PAHOLE_VERSION=0` and disabled BTF while still producing
build 49. Its BTF binding command returned 2. That image was never used in KVM.
The saved full configuration and a durable canonical global-VAR encoder were
restored for Native50. The canonical modified pahole v1.31 executable is retained
under `native-symbols/pahole-global-vars`, with no dependency on the disappeared
borrowed build. The complete saved configuration matches again, including BTF.
The existing device-table relocation and Source-pool KVM controls both pass.

Native50 has different BTF IDs, so the existing binding and final-emission stage
ran again for the entire retained corpus. Source and census were reused. Fresh
matched-engine guests then completed the full export, including both previously
unresolved device-table aliases and the earlier long-running guest cases, using
the uniformly enlarged existing 3600 s guest deadline. The final manifest is
`native-symbols/image/full-export-matched-jit/manifest.json`. No per-function
filter, initializer copy, fallback or new check was added.

The earlier Native50 owner disappeared without a terminal receipt. Its cause is
unestablished; the resumed check recollected its completed guests and finished
the remaining work. Maintainer pauses at 12:41:31–12:47:01 and
13:22:01–13:29:31 are disk throttling, not compiler/verifier failures. Their raw
journals remain separate. The operator-confirmed 07:13 container OOM killed a
queued encoder-installation attempt; it happened after the original Native48 A
had already failed. Those failures are not reattributed to OOM.

The resumed A uses committed host sources `c0109d0675` and its actual KVM receipts.
Its snapshot-relative pytest node ID is mapped by the existing receipt-selection
configuration to the documented A row; the verdict comes from JUnit. The
existing focused receipt-selection unit passes. No handwritten verdict or new
report generator is introduced.

The first B invocation uses the complete manifest but stops while configuring
the decoder toolchain: the host-code snapshot omitted test and experiment assets
referenced by CMake. This is an IMAGE input-capture failure before linking or
booting. The replacement capture includes the committed supporting source trees
as a class. Its host tools are committed `29818ac126`, excluding other workstreams'
working edits. It passes the normal Kbuild, objtool, BTF and boot-compression
path, producing AOT51. The actual paired KVM boots pass every supplied workload:
BusyBox pipeline/sort, captured virtio console, read-only block checksum/size,
and the shared BPF semantic control. Workload stdout and stderr agree, and both
console captures contain the expected literal. The earlier host capture failure
remains in its own JUnit and archived stage log.

The code-only snapshot lacks the documentation catalog used for its local table
refresh; that reporter emits a diagnostic after preserving the passing receipt.
The authoritative main-checkout renderer uses the actual canonical B node ID
and complete catalog. It derives A and B verdicts from execution receipts.

## Limits

Successful preparation and individual export guests did not establish the first A. The
incomplete guest receipts do not identify a compiler or verifier refusal, an
OOM, or a particular body responsible for the deadline. No maintainer pause
was recorded for those original guests. The corrected Native50 invocation now
establishes complete load/JIT export A. The complete-manifest AOT51 link and
paired boots establish B for the saved workload configuration. They do not
establish execution of every compiled body, universal semantic equivalence, a
fresh current-main Source rebuild or the feature union of intermediate rungs.
Verification measurements remain with MEASURE.

Source originals are archived; consumed derived copies are retired, and
consumed prepared load IR and original prepared BPF input copies are retired.
During export, every remaining-plan path was excluded from the completed-prefix
selection; remaining copies were retired only after A/B passed. The exact
recovery instructions are
in the configuration's raw retention receipts. Restore the necessary IR before
replaying compilation, census, binding or recollecting retired BPF inputs;
completed preparation receipts alone do not recreate retired files. Final JIT
exports, constant pools, sidecars, native inputs and raw guest evidence remain.

## Conclusion

The first Native48 invocation failed. Reusing the existing generic symbol
retention fix, restoring the qualified global-VAR encoder and rebinding all
units to matched Native50 completes A. Including the complete committed host
supporting assets fixes B's snapshot setup failure; full-manifest AOT51 then
boots in KVM and matches Native50. Rung6 A and B pass on this retained Source
cohort, without a new compiler/verifier/runtime check or native exclusion.
