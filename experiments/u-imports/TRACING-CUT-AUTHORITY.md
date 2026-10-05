# Tracing cut authority reaches the native image

The latest completed 5ed unified round has 216 first load failures in
`native_kfunc_permission`. I matched each diagnostic to a C++ authority report
generated from that round's 4,863 native candidates and exact image BTF:

| First denied callee classification | Roots |
| --- | ---: |
| Mutable pointer needs an effect contract | 143 |
| Pointer result needs a lifetime contract | 40 |
| Existing L1 effect, absent from the tracing set | 9 |
| Void result needs an effect contract | 7 |
| Foreign pointer | 6 |
| Not proved non-sleeping for tracing | 5 |
| Pointer needs size or type | 4 |
| Unsupported argument | 1 |
| Eligible typed import | 1 |

`bpf_ebpfos_effect_mb` now belongs to the existing non-sleeping L1 effect
set. That set is registered through the standard kfunc API for component
TRACING programs as well as syscall programs. Its existing flags remain in
force, including `KF_NORETURN` for the fatal BUG effect. A four-vCPU KVM
load of the `mb` probe denied the ordinary FENTRY program (`-EACCES`) and
admitted the same component program. No probe was attached or executed.

The native-round orchestrator now asks the C++ splitter and BTF authority
tool for the cut table before building the native image, passes the generated
include to Kbuild, and repeats authority resolution against the built image.
If the image changes the generated entries, it rebuilds with that table and
checks again. Bootstrap units are deleted after retaining the table and raw
logs. Python only orchestrates the C++ code generation.

For the archived 997-function 4bce source cohort, the C++ cut produced 4,861
candidate names. Its canonical Clang image selected 27 non-sleeping typed
tracing imports. A separate GCC kernel build based on the subsequent
`12cafedb2` kernel revision exposed only six of those from its own BTF;
the C++ tool emitted a six-entry include from that image and its Kbuild
completed without unresolved BTF IDs. In a four-vCPU KVM load, an ordinary
FENTRY call to generated scalar import `__accumulate_pelt_segments` was
denied (`-EACCES`), and the component call was admitted. The different
image BTF inventories are recorded separately; the GCC image is not the
canonical matching image.

Raw diagnostic TSVs and kernel build: `results/u-permission-5ed-20261005/`
and `results/u-permission-4bce-20261005/`. Raw guest logs and image hashes:
`results/u-tracing-nonsleep-20261005/` and
`results/u-tracing-generated-20261005/`.

**Matching-source unified result:** on the frozen 12cafe 1,004-root cohort,
the generated table matched the built image's BTF on the first comparison
(27 entries). The four-vCPU KVM round built **145**, admitted and substituted
**22**, and ran **18** clean functions: 6,177 compiled calls, 17 fallbacks,
identical workload output and no divergence. Native permission is the first
barrier for **3**, and typed container offset for **21**. The dominant first
barrier is now **824 unavailable native imports at extraction**; those roots
never reach a verifier load. The three remaining permission names are
`bpf_ebpfos_effect_tsc` (two roots) and `vdso_fault` (one). Raw full round:
`results/u-12cafe-native-20261005/`.

The preceding 5ed matching-source round was 730 compiled / 12 admitted /
11 running with 216 native permission first failures. Its source cohort and
runtime differ from 12cafe, so **216→3 is a first-class comparison across
rounds, not a paired gain**. A separate unchanged-object 12cafe control
retained 730 compiled objects and admitted 14, up from 12 on the earlier
image; `io_serial_in` and `io_serial_out` passed the new L1 I/O permission.
That control has no composed count and cannot measure a matching-source
compiler gain. The repository's newer 26081 pin is also unmeasured here.

The 143 mutable-pointer and 40 pointer-result cases in the 5ed audit cannot
be registered from BTF alone without losing verifier-visible effect or
lifetime rules. Their source-backed callees stay in the cut's compiled
fallback; otherwise the import remains unavailable. The remaining 824
extraction failures need a separately measured generic binding or operation,
and the 21 typed container offsets need pointer provenance/field access work.

On the `983303c45` pin, the non-sleeping TSC effect was still registered in
the sleepable syscall set. Kernel `c775e673d` moves that existing scalar
effect to the non-sleeping set, which is also registered for component tracing
programs. A paired four-vCPU KVM load of the identical TSC probe and libbpf
loader denied ordinary tracing on both images. Component tracing was denied
on `983303c45` and admitted on `c775e673d` (`-13` to `0`). The probe was
loaded only, not attached or executed. Raw build and guest logs, object hash,
and image hashes: `results/u-tsc-20261005.tar.gz`. This directly resolves the
TSC permission for the two roots observed in the 12cafe unified round; their
end-to-end outcomes still require a matching-source unified rerun.
