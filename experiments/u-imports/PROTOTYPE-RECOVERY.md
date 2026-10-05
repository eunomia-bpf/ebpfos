# Native import prototype recovery, 2026-10-05

The C++ BTF pass first imports a complete matching-image prototype. When an
unrelated pointer graph prevents that import, a declaration-only fallback
retains the outer record's image field layout and uses named forward types
behind its member pointers. Anonymous records stay complete because kernel
BTF does not accept an unnamed forward type. Separate caches prevent a
nested pointer from replacing the full type of a later function argument.
Definitions and source field access metadata still use the complete graph.

Paired `__split_vma` cut on the de109b8a1 matching image, LLVM 18.1.3,
four-vCPU KVM, same image SHA-256
`d9246653cfbc2282df8826d84ecb3c3facae8653b8f8c1be0a2b9fe020d33739`:

| C++ BTF pass | Compiled | Stock admitted | Composed | First failure |
| --- | ---: | ---: | ---: | --- |
| Previous | 1 | 0 | 0 | libbpf: `acpi_thermal_zone_device_critical` prototype incompatible |
| Updated | 1 | 0 | 0 | verifier: too many different kernel function calls |

Both builds used the existing ABI debug pass to name generated return storage
arguments. The updated guest accepted object BTF and reached the stock
verifier; no verifier limit changed. Raw guest logs, objects' build traces and
load tables: `results/u-proto-compat-paired-before-20261005/` and
`results/u-proto-compat-abi-debug-20261005/`. The import and source-record
tests passed, including repeat-pass idempotence and unchanged executable
sections. This one-root result is not a full canonical cohort rerun.

Latest published canonical set: 993 executed functions on 5ed9fab6c;
`experiments/m2-busybox-set/STATUS.md` has a projection of 142 emitted and
12 admitted from prior objects, with composed running unmeasured. This step
does not establish a change to those full-set counts. The next admission
barrier for this selected root is the stock verifier's distinct-kfunc limit;
the large indirect candidate set needs a narrower semantic dispatch plan.
