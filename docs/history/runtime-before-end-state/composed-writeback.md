# Bounded write-only output in the composed route, 2026-10-03

`output_contract.py` reads matching-image BTF and the unchanged source IR.
It accepts one `nocapture writeonly` struct pointer of 8–32 bytes only when
the final block before the sole return stores every 64-bit word. A 64-bit
scalar pointer also qualifies when every predecessor of the sole return
writes it. Scalar results may accompany either output. The BPF
entry gives the source BPF stack storage; per-function kfuncs stage the words
in the active invocation. L1 commits the complete output to the original
typed argument after successful dispatch, before returning to the native
caller. Missing words or dispatch failure take the native fallback with no
partial commit. The stock verifier sees the original source body.

For `set_normalized_timespec64`, matching BTF says `struct timespec64` is
16 bytes. The unchanged source has two 64-bit stores in its final block and
paired ±1,000,000,000 loop steps. The generated entry admits signed inputs
within ±4,000,000,000 and sends others to native; the bounded source loops
remain visible to the stock verifier. The unbounded trial exhausted verifier
logging, and the first bounded trial reloaded an unchecked frame scalar,
losing the bound. The final entry passes the checked SSA value to the source.
Those diagnostic logs are compressed under `results/r-output-copy-20261003/`.

The final object passed stock admission in a real four-vCPU, 3-GiB KVM guest.
Single-provider run: 6 compiled calls, zero native fallbacks, native and
substituted BusyBox output identical. Combined run: **11/11 admitted**, **10
exercised**, **279 compiled calls**, zero native fallbacks, output identical
(`first_divergence=-1`) and zero trace overruns/drops. Kernel image SHA-256:
`9a827df54813ab3fb85d89f7a1d83eceb0ba534392cb526576b327cb7e97e472`.
Compiler: Ubuntu Clang/LLVM 18.1.3. Raw:
`results/r-output-copy-20261003/{bounded-reuse,eleven}/console.log`.
The current pinned kernel also built and `make kvm-test` passed all 10 tests
in real four-vCPU guests: `results/kvm-test-20261003T205155Z/`.

| Provider | Compiled calls |
| --- | ---: |
| `__accumulate_pelt_segments` | 20 |
| `__x64_sys_rseq` | 4 |
| `arch_cpu_idle_exit` | 56 |
| `d_op_flags` | 4 |
| `inode_just_drop` | 4 |
| `irq_fpu_usable` | 1 |
| `ksoftirqd_should_run` | 0 |
| `rcu_is_cpu_rrupt_from_idle` | 126 |
| `rw_verify_area` | 45 |
| `set_normalized_timespec64` | 6 |
| `sigaction_compat_abi` | 13 |

The matching-image 1,021-function census remains **163 BPF compiled / 52
synthetic-entry stock-verifier admitted**, a **+0 / +0** change from route
work. This step moves live-route participation from 10 to **11 admitted**
and 9 to **10 exercised** in its composed oracle, adding six compiled calls
for the newly routed function. The earlier 10-provider run counted 642 calls
in a different command window; totals across windows are not comparable.
The newer canonical 999-function set is a different image and is not counted
by this route run. Other borrowed-pointer writes and pointer-result
provenance remain stock-verifier blockers. Arena compat isolation is not
verification.

## Scalar output and scalar result

`calc_wheel_index` has BTF signature `(u64, u64, u64 *) -> s32`. Its unchanged
source stores the output word in every predecessor of its return block. The
same generated staging path carries that word and the signed scalar result.
A single-provider four-vCPU KVM run passed stock admission, executed **8
compiled calls / 0 fallbacks**, and matched native BusyBox output. Raw:
`results/r-scalar-output-20261003/one/console.log`.

The combined matching-image guest admitted **12/12** providers, exercised
**11**, and recorded **270 compiled calls**, with zero native fallbacks and
native/substituted BusyBox output identical (`first_divergence=-1`). All four
CPU trace buffers had zero overruns and drops. Image SHA-256:
`91c63a8ebb0f4d5c65c4fac0243f5b9a8358f15cb3d52a3420890b3322ee49c3`.
Raw: `results/r-scalar-output-20261003/twelve/console.log`.

| Provider | Compiled calls |
| --- | ---: |
| `__accumulate_pelt_segments` | 18 |
| `__x64_sys_rseq` | 4 |
| `arch_cpu_idle_exit` | 52 |
| `calc_wheel_index` | 4 |
| `d_op_flags` | 4 |
| `inode_just_drop` | 4 |
| `irq_fpu_usable` | 2 |
| `ksoftirqd_should_run` | 0 |
| `rcu_is_cpu_rrupt_from_idle` | 117 |
| `rw_verify_area` | 46 |
| `set_normalized_timespec64` | 6 |
| `sigaction_compat_abi` | 13 |

This moves live-route participation from 11 to **12 admitted** and 10 to
**11 exercised** in this older matching-image cohort; the new function
contributed four compiled calls in the combined window. The prior 11-provider
window recorded 279 calls, and its total is not directly comparable. The
saved 1,021-function census remains **163 compiled / 52 synthetic-entry
verified**, **+0 / +0** from this route change. The newer canonical
999-function set uses another image and still needs a matching route run.
