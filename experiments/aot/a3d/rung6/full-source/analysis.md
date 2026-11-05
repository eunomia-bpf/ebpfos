# Full configured Source-to-KVM attempt

## Question

Does the saved full project configuration complete Source compilation, load and
export its compiled corpus in KVM (A), then boot the resulting AOT image with
matching native workload output (B)?

## Setup

The coherent Native48 oracle, optimized LTO and non-LTO startup inputs are in
`/workspaces/IMAGE-inputs/06-full/current`. They use the qualified native-entry
overlay and global-VAR metadata. The native-callee descriptor has the corrected
flexible layout. The older retained native capture was replaced before Source
started because its descriptor layout did not match. A real KVM source-pool
control and matching native feature capture passed before the full invocation.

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
| Complete function A | Failed after 36485.430 s | `A-junit.xml` |
| Full export stage | Failed after 8498.816521 s | `native48-first-attempt/4-status.json` |
| Strong native data imports | Device-table aliases unresolved before verification | `verification-kvm-matched-jit/batch-000/run/export.stderr.gz`, `batch-012/run/export.stderr.gz` |
| Guest completion | Separate guests lacked completion receipts under the existing 1200 s deadline | `batch-005.log`, `batch-007.log`, `batch-009.log` |
| Existing symbol-retention repair | Actual native object passes the committed system-map transformation | `device-symbols-retained.map`, `device-symbols-filtered.map` |
| Native49 host relink | Build returned 0; image unqualified because BTF was disabled | `native-symbol-relink.log`, `native49-without-encoder.config` |
| Function B | Not run; full export manifest absent | No B acceptance receipt |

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
The saved full configuration and a durable canonical global-VAR encoder must
be restored before another matched-engine qualification.

## Limits

Successful preparation and individual export guests do not establish A. The
incomplete guest receipts do not identify a compiler or verifier refusal, an
OOM, or a particular body responsible for the deadline. No coordinator pause
was recorded for those guests. There is no complete export manifest and no
AOT boot result for this attempt. Verification measurements remain with MEASURE.

Source originals are archived; consumed derived copies are retired, and
prepared load IR is compressed in place. The exact recovery instructions are
in the configuration's raw retention receipts. Restore the necessary IR before
replaying compilation, census or binding; completed preparation receipts alone
do not recreate retired files. Emitted objects, sidecars, native inputs and raw
guest failures remain available.

## Conclusion

The first full Source-to-load invocation failed A, and B remains open. The next
run reuses the emitted corpus with a qualified symbol-retaining native engine
and a uniformly enlarged existing guest deadline. It must produce a complete
fresh export before the AOT image is linked and compared with native.
