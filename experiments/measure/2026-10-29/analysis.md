# AOT measurement

Question: how many C definitions in the configured ELF image compile, run from boot, verify, and can be replaced live?

Setup: the compiler census, original definition inventory, native kernel, exporter, linker and workloads are named in [config.json](config.json). Raw commands, failures and KVM output: `/workspaces/repository/results/measure-2026-10-29`.

Definition image: `/workspaces/measure-inputs/native.vmlinux`. If linking fails, this is the native baseline; no completed AOT denominator is claimed.

| Measure | Definitions |
|---|---:|
| definitions | 22696 |
| compiled | unknown |
| running_ebpf_from_boot | unknown |
| verified | unknown |
| live_replaceable | unknown |
| native | unknown |

Result: failed. link exited 1; see /workspaces/repository/results/measure-2026-10-29/link.log

Limits: installed eBPF from boot is image placement, not a call witness for every body. Missing compile or same-image live-publication evidence is unknown. Trusted code has no verifier safety claim. Other coverage reports are diagnostics with different inputs and counting units.

The saved diagnostic join is in [diagnostics.json](diagnostics.json) and the bounded diagnostic CSV parts. It reruns no compiler or guest and establishes no causal delta.

Conclusion: This attempt does not establish running-image coverage; the failed stage remains with its owning workstream.

The normal Kbuild link failed with `ERROR: modpost: Section mismatches detected.` The [reference extract](section-mismatches.csv) records 103 warnings, all with a new or changed caller/reference compared with the retained native object; it does not establish a per-function compiler failure. Examples are generated initcall stubs in permanent `.text` calling `.init.text`, plus compiler-generated argument-specialized helpers. No KVM boot or workload comparison was started. AOTALL and WK have the complete failure class; no linker check was disabled.

The definition count is a native-baseline diagnostic because the AOT link did not finish. Compiler receipts also have unmatched native symbols and source-origin disagreements, so the compiled total is unknown. Source paths are normalized before comparison. A same-name header stub is not promoted to the winning C definition. The retained source snapshot has no clean kernel-commit identity; its banner is Linux 7.1.8, Clang/LLD 18.1.3. The input recipe records the retained compiler and verifier sources. This is not an isolated compiler gain or a performance comparison.

Host validation: the 17 focused measurement/CLI controls pass. The final full
`make test` has 1,902 host passes, 47 skips and two failures; the compiler
suite passes 364 with 198 unsupported. Fresh replay passes the current
native-memory-contract control and reproduces the private-holder publication
failure at runtime/tests/test_private_layout_users.py:49. V has the current
failure in its handoff note. [Validation details](validation.json) name the
raw logs and exact tools. The required full check is not passing, so M1
remains in progress. This host failure is separate from the AOT modpost
failure above. No production mechanism or foreign test was changed.

A separate [focused KVM control](../command-kvm/analysis.md) passes with the
retained A2 native/AOT images, and the 17 current command controls pass.
The command is landed as a verified partial step; the current-image AOT link
and M1 completion remain open. The one MEASURE build now lives under
`/workspaces/measure-inputs/build`; the previous path is a compatibility symlink
for saved commands. Future runs use the updated top-level recipe.
