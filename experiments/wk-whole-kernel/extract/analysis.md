# EXTRACT: complete W2 source extraction

Measurement status: **diagnostic**. The component census and W2 transaction
below do not measure an AOT image executing from boot. See
[the measurement definitions](../../../docs/measurement.md).

**Extraction refusals are zero.** All 8,358 formerly refused components now extract successfully. A fresh full-catalog compilation also records no extraction refusals. The W2 transaction and the requested component census both completed in real KVM.

| Completed measurement | Verified source functions | Trusted source functions | Native source functions |
|---|---:|---:|---:|
| W2 transaction | 105 | 5,845 | 16,728 |
| Fresh component census | 104 | 5,845 | 16,729 |

Both rows cover the same 22,678 distinct source members in the frozen L2 catalog. Each function takes its weakest declared copy: any native copy makes it native; otherwise any trusted copy makes it trusted. Entry programs and private copies are not extra source functions.

The W2 transaction published and restored **7,083 entries**. Its receipt records 112 normally verified entry programs and 6,971 trusted entry programs, each trusted program retaining its failed normal-load attempt. Some normal-load failures concern the entry contract rather than a body proof. Separate native and linked BusyBox boots returned zero, with empty workload stderr and identical stdout `EBPFOS\n1\n2\n3\n`. Owner and launch return codes were also zero. The paired run took 201.367 seconds. This establishes the prepared transaction and recorded workload; it does not establish execution of every replaced function.

The recorded W2 extraction logs gave this order before repair:

| Refusal reason | Components | Distinct source functions |
|---|---:|---:|
| Native import needs its original C register ABI | 6,892 | 9,011 |
| Native entry needs physical ABI lowering | 844 | 1,490 |
| Recursive local calls require a native component | 596 | 1,497 |
| Private source parameters do not describe the compiled ABI | 26 | 74 |

The component counts partition the 8,358 refusals. Function columns overlap; their union is 10,844 functions. [Class order](class-order.csv) records the original logs.

The shared C++ extractor uses the census's source and physical ABI descriptions for imports, entries and optimized private parameters, preserving actual LLVM types and instructions. It remaps symbol references in cloned function metadata, including newly discovered globals and functions, and builds imported debug declarations with LLVM's uniqued metadata rules. This repairs the metadata crash exposed when the largest refusal class was removed. WK's existing recursive-call extraction support removes the obsolete recursion refusal; it is not a new EXTRACT rule. There are no Linux-function lists.

All 8,358 affected components were rebuilt in bounded compilation windows and merged into the regenerated catalog. Of these, 3,022 emit component entry objects. The other 5,336 fail later compilation: 4,104 lack real Linux storage bindings and 1,232 fail the retained BPF backend, including named registers, inline assembly and unsupported operations. They remain whole native components with raw errors. Zero extraction refusals meets this item's completion condition; these later errors are not claimed to match the separate in-place census.

The original merged transaction had 8,069 emitted candidates. Entry and import preparation retained 380 natively, leaving 7,689 load candidates. Actual loading retained another 606: 549 unsupported native variadic calls, 54 entry ABI contract mismatches and three other failures. I added an import precheck that duplicated libbpf's decision. NOREFUSE removed that duplication in `c441955f2f` under the October 29 design constraint. Its [actual guest-decision replay](../../refusals/analysis.md), using these same EXTRACT bodies and catalog, retains 918 whole objects after real open/load failures and confirms the same source tiers and 7,083 published/restored entries. No tier gain is attributed to the duplicated prediction.

The kernel reuses its existing entry-publication contract after JIT preparation, allowing an incompatible whole object to remain native before assembling the initial transaction. Publication still checks its selected target. The explicit initial-image `--keep-native` mode retains complete failed objects; update transactions stay strict. These changes add no check to an ordinary kernel call path.

The fresh census ran through the single evaluation command recorded in [config](config.json): `python -m tools.eval run --component-config /workspaces/extract-inputs/component-census-recipe.json --component-output results/extract/component-census --jobs 4 --batch-size 64`. It freshly compiled the complete 21,389-component catalog and attempted all 8,069 emitted component objects in KVM, trying trusted loading after a failed normal attempt. It records 111 verified, 6,971 trusted and 14,307 native components. No host import predictor decides these loads. The run took 14,641.726 seconds including compilation, KVM and memory waits; this is not a performance comparison.

The largest recorded census classes are below. The [complete ranking](component-failure-classes.csv) supplies P and U's next classes. Verified-attempt failures remain visible when trusted loading succeeds, so rows overlap and cannot be summed into native-function totals.

| Stage | Failure class | Components | Affected source functions |
|---|---|---:|---:|
| Storage compiler | Real Linux allocation binding unavailable | 6,412 | 8,747 |
| Normal load | Program context | 5,521 | 5,757 |
| Discovery | Unbound entry | 2,737 | 3,734 |
| BPF backend | x86 inline assembly | 2,004 | 2,724 |
| Discovery | Boot only | 1,764 | 1,764 |
| Normal load | Other recorded errors | 1,255 | 1,444 |
| Normal load | Return ABI | 698 | 792 |
| Trusted load | Other recorded errors | 606 | 770 |

The one-function tier difference is a census binding choice: for `sys_ni_syscall`, its plan selects the first catalog alias, `compat_sys_epoll_pwait`, and both load attempts return `-ESRCH` without a verifier log. The transaction resolves and loads the canonical `sys_ni_syscall` target. Source emission succeeds in both preparations. The census records that unresolved binding as native; it is not an extraction refusal.

These measurements use W2's retained source and compiler recipe. WK's independent 18,604/21,139 in-place census and TIER v3 use different preparation and counting units; their objects and totals were not mixed in. The frozen recipe often fails normal verification on byte-sized tracing-context loads. Scope options A–F are unrecorded by this recipe; these tier counts do not establish the original fully proven headline. Trusted and native functions have no static-verification claim. L2 previously published 5,032 entries with 0 verified, 4,200 trusted and 18,478 native source functions. This result includes extraction and existing execution prerequisites, rather than isolating one compiler delta.

Execution used Linux 7.1.8 from the retained TIER source snapshot based on `d1cb4b20aec446408b4648090350a32e4fc9080d`, its published ABI/context/liveness patches, WK's published trusted-recursion patch and EXTRACT's entry-load contract reuse. It is not a build of the current shared kernel checkout. Compilation used Ubuntu Clang/LLD 18.1.3 and W2's modified upstream LLVM 18 BPF backend, ELF build ID `9922f082aeebd8f1d61e11919e2c7e12d0bf616c`, not stock `llc`. Config records exact commands and retained inputs.

`make test` passes: EXTRACT's full run passed 1,709 host tests and 357 compiler tests. NOREFUSE's follow-up passed 1,740 host tests and 359 compiler tests after removing the duplicate checks. Focused controls cover metadata references and context refresh, actual import/load failures, whole-object retention and complete writer spans after reader inference. The full logs and statuses are recorded in config.

[Runs CSV](runs.csv) retains failed attempts and completed results. Raw transaction evidence is under `results/extract/w2-kvm-entry/`, including both boots, comparison and `linked/tiers.json.gz`. Fresh census compiler errors, all KVM batches, per-function/component records and summary are under `results/extract/component-census/` (node storage `/var/tmp/extract-component-census`). Targeted rebuild errors remain under `/workspaces/extract-inputs/refused-windowed/`. No failed attempt is presented as successful publication.
