# Unused pointer arguments in the composed route, 2026-10-03

The real-argument entry generator now checks the lowered source body for uses of each pointer parameter outside LLVM debug intrinsics. It passes null for an unused parameter and omits its typed accessor and null fallback; used pointers still use the BTF-typed kfunc and the existing native fallback. This is dead-input elimination in the generated wrapper. The selected source body and stock verifier are unchanged. The generator adds a GPL ELF license when an extracted source unit has none.

The matching-image `sigaction_compat_abi` LTO definition uses neither pointer argument; the native image's symbol is also the weak implementation. Its earlier 11-provider KVM run admitted the BPF object but fell back to native on all 13 calls because the wrapper required nonnull pointers. A source-extracted replacement was rebuilt with the generic rule, then loaded alongside the four saved scalar providers in a real four-vCPU, 3-GiB KVM guest. All five providers passed the stock verifier and were enabled. Native and substituted BusyBox output was identical (`EBPFOS`, `hello from the initramfs`); `first_divergence=-1`, with zero trace overruns or dropped events. Image SHA-256: `8026b097d8db17160d6febc119b04ed152310f6ea3f71283601cd33ce65f1179`; rebuilt object SHA-256: `7fd691992fd98f38d06bfa5b5ca3ed3d30ce680eb04a69dbf9efa1d6ec355bab`. Raw: `results/r-composed-unused-pointer-20261003/five-gpl/console.log`.

| Provider | Compiled calls | Native fallbacks |
| --- | ---: | ---: |
| `__accumulate_pelt_segments` | 22 | 0 |
| `irq_fpu_usable` | 1 | 0 |
| `ksoftirqd_should_run` | 0 | 0 |
| `rcu_is_cpu_rrupt_from_idle` | 168 | 0 |
| `sigaction_compat_abi` | 13 | 0 |

The five-provider oracle had **5/5 admissions, 4 exercised providers and 204 compiled calls**. The targeted function moved from **0 compiled / 13 fallback** in the prior wide run to **13 compiled / 0 fallback** here. The full 11-provider set was not rerun together; its earlier result remains 11 admitted, 10 exercised and 699 compiled calls. The corresponding saved 1,021-function compiler census remains **163 compiled / 52 stock-verifier admitted**, a **+0 / +0** change from this routing rule. The latest committed 999-function census remains **258 compiled / 100 admitted**; it uses a different image and cannot be added to this route count. Borrowed native-pointer writes and pointer-result provenance still block most real-argument admissions. Arena compat isolation is not verification.
