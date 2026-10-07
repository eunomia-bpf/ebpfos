# Wide native-call ABI retry (2026-10-04)

The cut normally imports a native-addressed, BTF-visible direct callee. A
callee with more than five arguments is subsequently packed by the BPF ABI
pass; if only its declaration is in the unit, the generated
`__ebpfos_packed_*` name has no kernel BTF and libbpf cannot open the object.
`split.cpp --wide-abi-fallback` keeps an available wide callee body in the
unit and records `compiled_abi_fallback`. The existing ABI pass then packs the
caller and callee together. The ordinary cut remains the default.

The pinned 1,031-function cut had 11 compiled roots with a synthetic packed
extern BTF failure. Retrying all 11 with the generic rule compiled 6 and
admitted 2 in the original four-vCPU image. Five previously compiled roots
lost compilation because their wider closures exposed unsupported code.
`select_wide_retry.py` therefore retains the original cut object unless the
retry both compiles and passes a matching-image guest load. Its selection is
by observed compile and stock-verifier outcomes, without function-name
exceptions. The two admitted retries are `filename_create` and
`simple_offset_add`. Running the final opt-in CLI reproduced their earlier
BPF objects byte for byte.

| Matching-source generated-registration image, four-vCPU KVM | Compiled / 1,031 | Stock-verifier admitted / 1,031 | Composed |
| --- | ---: | ---: | --- |
| Original cut objects | 855 | 142 | Not rerun |
| Cut objects with two admitted wide retries | 855 | 144 | Not rerun |
| Provider-selected objects, corrected baseline | 867 | 171 | Not rerun |
| Provider-selected objects with wide retries | 867 | 173 | Not rerun |

The first full selected load used all 855 original cut objects except those
two retries. All nine KVM batches completed, gaining the two named functions
with no lost admissions. The provider retry also compiles both roots and
re-verifies them with one already admitted compiled provider body in each
unit. Those two provider retry objects individually passed on the same
image. All nine full provider-selected KVM batches then admitted **173 of
867**, two more than the corrected 171 baseline, with no lost admissions.
Static provider binding copies and reverifies the body in the unit; it is
not a call between independently loaded BPF programs.

The original cut has 7 and 1 static native dispatch sites in the two roots;
the wide retries have 10 and 8. Binding one compiled provider in each wide
unit yields 11 and 7 sites. These are static sites, not workload `D_L`.
No composed BusyBox execution or runtime counter read was performed on this
image. The latest separate route run exercised 20 of 23 substitutions on
its own image, and this step has no measured composed change. Arena
compatibility isolates components; it does not verify them.

Raw evidence: `results/u-abi-fallback-20261004/` (`target11`, `optin2`,
`target11-f696-image`, `selected-f696-load`, `provider-optin2`,
`provider-optin2-f696-image`, `provider-selected-f696-load`). The guest image
is the `f696333e3` matching source/config variant with the generated 18-entry
kfunc set, SHA-256
`290bfa776d8feb92106ecd7426152d8d6f0d9b8bd373e8afb63cc213b984bab6`.
The small retained image is `.build/u-cut-kfunc-f696-image.bzImage`; its
source and intermediate build directories were removed after the guest runs.
Remaining missing-BTF classes include static-call symbols and globals absent
from vmlinux BTF. Native pointer imports still need lifetime and effect
contracts for stock-verifier admission.
