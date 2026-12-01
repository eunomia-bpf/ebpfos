# Native boot-capture producer alignment

Question: why did the completed common source/BPF cohort fail to bind Linux init globals during AOT export?

The source path already used runtime_capture::lowerInitializers. The retained normal native producer did not, so source-derived functions imported captured runtime globals that its native object did not define. The observed failures were dcache_init importing __ebpfos_captured_runtime_ptr___dentry_cache and arch_cpu_finalize_init importing __ebpfos_captured_runtime_ptr_USER_PTR_MAX. These were setup failures, not native fallback, verifier rejection or performance observations.

Commit fc29e21bde adopts the existing shared NativeCaptures draft in tools/aot/function_sections.cpp: invoke the existing generic transform at final LTO before InitSections. It adds no function-name case or admission rule. The newly linked native object supplies the captured pointer/shift definitions, including the two observed failures. The existing koperation-ids tool produced the same empty old/new mapping table for both native arms, so this repair needed no common BPF re-emission. The historical preparation configuration remains in ../prepare-config.json. On 2026-11-15 the obsolete prepare.py driver was removed: it built and retained before/after Native images, conflicting with the maintainer's one-image/one-base rule. Its source remains in git history; all recorded raw data and results remain. Current work uses the shared persistent tree pipeline.

| Focused KVM observation | Before floor16 | After floor8 |
|---|---|---|
| dcache_init export | Pass, trusted | Pass, trusted |
| arch_cpu_finalize_init export | Pass, trusted | Pass, trusted |
| Native process/read/write/stat application outputs and console bytes | Matched against the other native arm | Matched against the other native arm |

Raw normal/trusted load records are under results/uc1-specialized/codegen/native-captures/{before,after}; the native comparison CSV is under native-workloads. These roots remain trusted. Their imports resolving does not prove static admission. The native controls exercise seven process/file workloads plus the existing console-byte oracle; they do not run a whole AOT image or establish a frame speedup.

The first captures attempt lacked its selected entries.json and stopped before KVM. The driver now retains that existing preparation input. A prior launch deviation is retained: the first cached native-build driver started while its commit attempt had lost a shared-HEAD race; its controller was paused, the unchanged driver committed as f99b2cfd36, then resumed. The C++ producer was already committed before this build. Positive focused captures ran after their driver commits.

The common before export subsequently completed its first three batches with these new native inputs. The next guest ended incomplete at the existing export timeout and supplied no function-level attribution in its serial tail. The common cohort and five paired AOT performance boots remain incomplete. No timing benefit, whole-image coverage number or new verified function is claimed here.

Conclusion: align the existing source and native boot-data producers generically. The two concrete unresolved-global failures were cleared in real KVM, and native workload outputs matched. Whole-cohort export and the causal before/after AOT measurement were incomplete when this historical cohort ended.
