# Global first missing-BTF symbols (2026-10-02)

The corrected Clang 18.1.3 LTO census has 50,585 defined functions. Of its
2,372 `unresolved_external_btf` first failures, the streaming audit recovered
the named symbol from the matching four-vCPU KVM guest log for **all 2,372**.
There are 1,487 distinct first symbols. This reclassifies retained failures;
it does not change BPF compilation or stock-verifier admissions.

| First-symbol relation to its link-unit IR | Functions |
| --- | ---: |
| `llvm-nm` text/weak symbol, no defined IR function | 1,167 |
| Defined function in the same linked IR | 441 |
| No IR definition or generated-effect prefix | 410 |
| Generated `bpf_ebpfos_effect_*` absent from linked IR | 354 |
| **Total** | **2,372** |

The 354 generated-effect failures comprise 313
`bpf_ebpfos_effect_static_key_enabled` and 41
`bpf_ebpfos_effect_memory_barrier`. The x86 lowering pass emits these names,
but neither is present in the exact guest `vmlinux` symbol table or its L1
service source. They are missing service implementations, rather than native
ops-table identity failures. Other frequent first symbols are `init_stack`
(141), `snprintf` (34), `jiffies` (32), `acpi_fwnode_device_is_available`
(22), and `scsi_host_dev_release` (16). The 34 `snprintf` failures are in
module link units. The four native ops-table address uses remain a separate
typed-reference problem described in `native-global-btf.md`.

The counts include 2,180 vmlinux rows and 192 rows from the seven configured
modules. The one corrected empty-inline-asm row (`int3_exception_notify`)
comes from the 49-row correction run, so the total agrees with the published
global baseline. Each row names only the **first** missing BTF symbol; this
is not a complete unresolved-import inventory. `llvm-nm`'s text/weak class
is a link-symbol classification, not proof that an assembly body is callable.

`audit_externs.py` now streams case logs and accepts `--guest-dir`, allowing
the global audit without retaining guest logs in memory. It reproduced the
earlier 14-row BusyBox audit byte for byte. Raw per-function tables are in
`results/m2-global-externs-20261002/`; original compiler, KVM loader and
verifier logs are in `results/m2-whole-kernel-20261001/` and
`results/m2-global-empty-asm-20261002/`. The next compilation step is to
give the two emitted effects real typed L1 semantics or leave their callers
classified as unavailable; native table references separately need a
route-supplied reference that preserves pointer identity. Arena compat
provides isolation, not verification. Synthetic-entry verifier admission
does not show live component execution.
