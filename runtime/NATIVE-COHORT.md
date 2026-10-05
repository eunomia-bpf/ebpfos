# Generic native cohort owner

`route_registry.cpp` emits one 48-byte binding record from each native bridge's
compiler metadata: source name, slot storage, compiled/fallback counters,
resolved native BTF ID and source role. Weak/strong records share a COMDAT;
their relocations select the winning native storage. Entry/binding passes
preserve weak linkage and source native target constraints. Semantic source
attributes are not copied to the effectful bridge.

`cohort_bindings.c` is a built-in KVM test owner. Its ioctl interface accepts
a function name and published object handle, never a code address or manual
prototype. `build_native_cohort.py` archives the frozen kernel revision and
runs normal Clang/Kbuild with entry, binding and registry passes in one reused
output directory, without modifying the kernel submodule.

`prepare_native_runtime.py` invokes C++/libbpf tools to obtain runtime BTF,
native symbols and KOperation IDs from the instrumented image. Source ABI
and source roles stay frozen at the canonical pin. Numeric runtime IDs and
addresses must come from the image that actually executes; instrumentation
changes them. Python performs no signature analysis or code generation.

`compose_admitted.c` reloads exact accepted ELFs, leases precisely their used
maps, publishes all accepted providers, and binds compiler-generated storage.
Its second program-info query clears output lengths before requesting map
IDs. It records actual loaded programs. After the counter window it clears
each binding, quiesces its root, and resumes the control session before
quiescing the next root. Roots stay alive until the guest ends. Output is
compared after drain.

## Completed round: c58c6a6dc, 2026-10-05

Frozen canonical inputs: `/workspaces/canonical/20261005-c58c6a6dc/`,
**1,016 functions / 113,133 trace events**, kernel
`c58c6a6dce8649c64c758ad2382f8936bef84475`, LLVM 18.1.3 and C++ snapshot
`6928c24a`. The frozen TSV matches the published cohort byte for byte.
Native bindings and the generic owner are compiled into that same kernel
revision. The actual executed image is
`.build/r-c58-route/native/kernel-build/arch/x86/boot/bzImage`, SHA-256
`005b5129022c0ed77bda9a19c7fa55b38cf2251826bafa27d3a12579d43f8af0`.
It differs from the source pin's uninstrumented image; raw commands and image
hashes identify the real guest, not just its source inputs.

| Measurement | Functions / calls |
|---|---:|
| Cohort | 1,016 |
| Built once in executable form | 743 |
| Stock load attempts | 743 |
| Stock admitted | 10 |
| Reloaded / bound / running / exercised | 10 / 10 / 10 / 10 |
| Compiled calls | 977 |
| Native fallbacks | 0 |
| BusyBox output identical to native | yes |

Both completed guests used real KVM, **four vCPUs and 3 GiB**. The second
guest reloads exactly the ten admitted objects on the same image, with no
post-codegen transformation. Native and composed workload:

```sh
/bin/busybox sh -c 'echo EBPFOS | /bin/busybox cat; /bin/busybox cat /hello'
```

The guest compares captured stdout with BusyBox `cmp`; `first_divergence=-1`,
`COMPOSED_GUEST_EXIT 0` and `F_GUEST_END` are present. Every admitted provider
received compiled calls and zero fallbacks:

| Function | Compiled calls |
|---|---:|
| __accumulate_pelt_segments | 10 |
| arch_cpu_idle_exit | 52 |
| arch_scale_freq_tick | 100 |
| fault_in_kernel_space | 229 |
| irq_fpu_usable | 2 |
| is_mergeable_anon_vma | 5 |
| mm_free_global_asid | 6 |
| rcu_is_cpu_rrupt_from_idle | 478 |
| special_mapping_close | 18 |
| vruntime_eligible | 77 |

Counters include control boundaries and background activity during the
window; 977 is not an exclusively BusyBox-origin call count. No composed
trace denominator was collected (`trace_calls=0`). This workload equality
check is not a general correctness or fault-injection proof. The full cohort
run does not inject rollback faults; focused S/I tests cover those separately.

### First end-to-end failures

| First stage | Functions |
|---|---:|
| Running | 10 |
| Load / verifier | 371 |
| BTF resolution | 276 |
| ELF open | 85 |
| Codegen | 151 |
| Entry | 65 |
| Link | 45 |
| Extract | 11 |
| Lower | 2 |

Leading classes: missing extern variable BTF 268, denied native kfunc 181,
missing object BTF 79, other/interleaved verifier 72, typed container offsets
57. All original diagnostics remain available; the 72 group is not treated
as a precise semantic classification. Forty-four compiler link failures
include native LTO suffixes changed by instrumentation; no guessed symbol
matching or old-image address substitution was added.

Raw `results/r-unified-c58-20261005/` contains the complete build/outcome table,
stock guest and 743 verdicts, `composed/guest.log` and counters, actual guest
commands/image hashes, `first-stage-counts.json` and `report/summary.json`.
Finished large compiler logs are compressed; images and IR stay under `.build`.
The executed image, BTF, exact objects and shared cut inputs are retained.

**Movement: unified composed 0 -> 10 (+10).** Prior completed unified round
was 779 built / seven admitted on the 1,015-function de109 cohort; current
supporting counts are 743 / ten. Cohort, image, compiler and runtime bindings
changed, so this is not an isolated optimizer or verifier gain. Historic
redirection count 31 is a different route. Newer M2 pins published during
this round require their own frozen matching run.

## Earlier blockers and fixes

The de109 native attempt stopped after missing owner headers, duplicate weak
bindings and a pre-init boot fault. On explicit resume, early serial output
identified SIMD in generated pointer checks before kernel FPU setup. The C++
binding pass now preserves native CPU/features/tuning, no-implicit-float and
no-red-zone (`6928c24a`); six host tests include optimized checks without SIMD.
The fixed c58 image boots and completes the measured KVM round above.
Raw boot diagnosis: `results/r-native-boot-20261005/`.

This resumed composition encountered map-info `EFAULT`, then a held quiesce
session (`EBUSY` on the next root), before the third attempt completed.
The retained driver fixes both generic control operations; preceding failed
logs remain in `composed-before-info-reset/` and `composed-before-resume/`.
