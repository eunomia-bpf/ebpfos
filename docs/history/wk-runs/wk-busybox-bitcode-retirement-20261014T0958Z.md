# Completed BusyBox preparation retirement

Retired eight inactive, generated bitcode files and 3,538 per-unit native declaration subsets from the two completed scoped
builds after verifying their analysis and extracts had been pushed. Reclaimed
1,604,771,840 allocated bytes; workspace use
85.60% → 84.49% at readback. The active scope, whole-image checkpoint,
queued compiler, inventory reader, compiler tools and native image stay intact.
Canonical IR, BTF and images were reused in place; no compilation or KVM ran.
Compressed verdicts and P9 inputs remain available.

The initial deletion check stopped because the first scoped report's current
bytes differ from its old retirement receipt. All original analysis/extract
hashes match pushed commit `b5feae9ce`; the preceding report was subsequently
re-normalized. Historical publication is established from that pushed commit,
not an assertion that the current report has the old bytes. No files were
removed on the failed check. The second completed scope's receipt matches
`origin/main` directly. Exact candidate paths were absent from live process
arguments and open descriptors before deletion.

Raw: `results/wk-busybox-open-scope-20261014T093522Z/disk-retirement/`.
[Paths/byte counts](wk-busybox-bitcode-retirement-20261014T0958Z.csv).
Earlier pushed scoped analyses:
[first scope](wk-busybox-open-scoped-20261014-result/analysis.md) and
[second scope](wk-busybox-open-scope-20261014T065004Z-result/analysis.md).

The scoped publisher now retires these same generated declarations and prepared
image bitcode after a joined audit and exact pushed analysis/CSV, alongside its
existing object/unit cleanup. Eight host controls pass, including deferred
publication, missing audit, retained compressed evidence/compiler tools and
shared-cache symlinks. This is a retention change, not a compiler or verifier
rule. The reporting watcher was restarted before the result existed; the
compiler remains PID1612753 with its frozen inputs. Compressed updated sources
and the reporting-process receipt are beside the retirement receipt.

[Retention controls and process readback](wk-busybox-bitcode-retirement-20261014T0958Z-controls.csv).
