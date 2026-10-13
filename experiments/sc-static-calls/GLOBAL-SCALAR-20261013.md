# Checked global scalar maxima

Raw: `results/sc-global-scalar-20261013/` (compressed, retained).
[Key CSV](global-scalar-20261013.csv).

| Rule | Functions newly admitted | Differential test |
|---|---|---|
| Transport actual imported maxima through unchanged global formals; check every ordinary caller | `apic_send_IPI_allbutself`: +1 scoped original body | Same 31-import L1 image: baseline rejects the vector; annotated body loads at 24 processed instructions. Both originals retain identical executable body bytes. |
| Diagnostic entry checks its volatile scalar against the emitted contract | Included above | First entry rejected before the body; guarded entry loads. Final shared scalar matrix: 4 accept / 12 reject. |

The affected APIC bindings each block **12,862 compiled roots** in saved WK
`212637`, reaching **1,584 CORE / 14,967 originals / 843 BusyBox functions**;
these sets overlap. `native_send_call_func_ipi` still rejects its CPU-derived
negative bitmap offset (23 processed instructions). WK alone measures full
admission and closure. Four historical delay losses and APIC's eBPF writer/key
closure remain open.

Kernel `607840eab`, image `11d33b167c3e`, LLVM 18.1.3; four-vCPU/1-GB KVM,
load only, unchanged one-million-instruction limit. This is the approved generic
L1 global-argument-contract extension, not an unchanged-stock-kernel verdict.
The image reuses merged-container build `6cb6b4ac3` in place, replacing only
BTF/verifier objects and rebuilding the same 31 native registrations. No new
native entry, KOperation, source-body instruction or execution claim. The
complete physical scalar is checked; invalid type/bound/upper-bit controls
reject. Ordinary callbacks retain the stock static-function gate; the tagged
exception callback rejects the maximum contract. Freplace is explicitly
excluded in code, but was not exercised here.

Initial failures remain raw: three pure malformed-tag helper calls vanished
under optimization; retaining a volatile observation repairs those controls.
The first exception control stops at the image's unsupported `bpf_throw` JIT
path; its tag-only retry exercises independent callback validation. The sibling
refusal initially used the wrong expected diagnostic; identical object bytes
pass the corrected refusal check. An incorrect pahole path caused one diagnostic
link failure before the final image. Final verdicts combine the fifteen
successful `contracts-final` controls with `exception-final`; source admission
is `originals-final`, and its remaining sibling refusal is `sibling-final`.

WK handoff: `/var/tmp/sc-global-scalar-20261013-final-image`; frozen list
`.build/sc-global-scalar-20261013/native-set.def`; matching libbpf remains
`.build/v-container-kernel-check-20261012/tools/bpf/resolve_btfids/libbpf`.
The compiler needs this generic contract extension in its selected loader.
Canonical IR/BTF/images were not copied.
