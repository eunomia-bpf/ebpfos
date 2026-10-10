# BusyBox kernel: whole-image measurement

**Canonical WK `132432`: own-body admitted 2,904/20,965 (13.85%); closure-complete 2,696/20,965 (12.86%).** All-eBPF boot/BusyBox untested.

| Metric | Canonical `132432` | Prior-plugin replay `155611` |
| --- | ---: | ---: |
| Original IR measured / compiled | 20,965 / 13,932 | 20,965 / 13,932 |
| Own-body admitted / closure-complete | 2904 / 2696 | 2909 / 2695 |
| Common-core measured / compiled / admitted / closed (of 1928) | 1926 / 779 / 73 / 59 | 1926 / 779 / 73 / 59 |

The replay changes only `loop-counts.so`, which contains two passes; no isolated heuristic attribution. Six bodies gain admission: `early_memblock`, `err_pos`, `filter_assign_type`, `init_rootfs`, `regex_match_middle`, `strict_iomem`. `tk_xtime_add` loses admission and closure. None belongs to the common core. The recorded dependency graphs match exactly. WK retains `132432` as canonical and returns to current sources; these are separate cohorts. [WK comparison/CSV](../../docs/history/wk-runs/wk-20261010T155611Z-delta.md) retains named verdicts, causes, timing and input context.

Canonical LLVM 18.1.3 IR/BTF; stock guest image `b068d04e3e74`, BTF `2148e80a7b61`, unchanged limits. Inputs: `/workspaces/canonical/20261006-2d3e88d9f/`; no canonical copies. Canonical auxiliary measured/compiled/admitted: 344/217/10. Frozen image: 21,462 ELF names, including 497 absent from original IR; 20,984 image names measured, 2,704 closed including auxiliaries. Persistent ELF changes are not recounted.

## Main canonical failure stages

| Stage | Functions | Leading class |
| --- | ---: | --- |
| libbpf_failure | 9507 | unresolved_symbol: 9489; elf_section: 18 |
| assembly-requirements | 4623 | typed CPU/context storage binding: 3711 |
| types | 2168 | unresolved indirect target set: 2168 |
| verifier_failure | 1077 | pointer_provenance: 374 |
| not_checked | 379 | load_entry: 379 |
| codegen | 242 | unimplemented opcode: 109 |
| link_failure | 64 | linked_types: 64 |
| not_global | 1 | global_linkage: 1 |

[CORE](CORE.md) and [counts CSV](STATUS-132432-counts.csv) join original/auxiliary named stock verdicts through every reachable body and cycle; missing bodies/open targets block callers. Both closure counts agree independently with WK. Named-body admission can precede later callee rejection; unchecked bodies add no admission. Entries are never executed; source equivalence remains untested.

| Rule / comparison | Functions newly admitted | Differential test |
| --- | --- | --- |
| Canonical full-batch change from `110731` | 38 gained, 0 lost; no per-rule attribution | Owner representative native/eBPF KVM test required |
| Prior-plugin replay versus canonical | 6 gained, 1 lost; net +5; closures −1 | Saved stock KVM verdict comparison; no entry execution or new M2 run |
| Current-source `162136` selected results | `build_open_how`; separate repaired RTC pair admitted/closed | [WK fourth selection/CSV](../../docs/history/wk-runs/wk-20261010T162136Z-early-gains-4.md), [RTC repair/CSV](../../docs/history/wk-runs/wk-20261010T162136Z-driver-sret-storage.md); [V separate KVM oracle/CSV](../v-verifier/INTEGER-SRET-ABI-20261010.md) preserves returned bytes |

The [current-source compiler checkpoint/CSV](../../docs/history/wk-runs/wk-20261010T162136Z-compiler-checkpoint.md) emits 32 additional originals without losses. All three bodies are outside CORE. RTC repair preserves Linux instructions; parent rows stay unchanged. Partial loads do not replace the completed canonical/replay join above or isolate a rule.

Raw: `results/wk-20261010T132432Z/`, `results/wk-20261010T155611Z/`. [Canonical WK analysis/CSV](../../docs/history/wk-runs/wk-20261010T132432Z.md); [changed names CSV](STATUS-132432-changes.csv); [history](../../docs/history/2026-10-10-m2-busybox-set-rounds.md). Historical fixtures add no coverage. [IDIOMS](IDIOMS.md) and [switching obligations](../../docs/idioms/component-switching.md) remain frozen; P10/VIEWS/model extensions deferred.
