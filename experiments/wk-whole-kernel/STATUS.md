# Whole-image compiler batch

**Canonical compiled-callee restart in progress. New full census pending.**

The last historical canonical census recorded **13,964 compiled / 2,910 own-body admitted / 2,699 closure-complete out of 20,965**. These are the October 10 compiler's counts, not current compiler results. [Historical analysis/CSV](../../docs/history/wk-runs/wk-20261010T162136Z.md).

Canonical image `b068d04e3e74`, custom Linux `2d3e88d9f`: pinned source subprogram cap **2,048 versus upstream v7.1.8's 256**. The batch changes no limit. Canonical-image verdicts do not establish upstream-stock admission; that arm remains unmeasured.

[Restart analysis/CSV](../../docs/history/wk-runs/wk-closed-restart-20261020.md): 137 host checks and nine corrected KVM controls pass. Five objects load, three reject forbidden writes, one stops at an unresolved external; no entry executes. The driver repair removes unsupported L1 load options from canonical preparation. No idiom fixes or admission gains are claimed.

**Active full census:** `results/wk-20261020T070321Z/`, running under a detached compiler-change watcher. The [eight-original diagnostic](../../docs/history/wk-runs/wk-20261020T064313Z.md) completed (three compiled, zero admitted); its global preparation is reused. Every original will retain instruction count, first compiler/verifier stop, M2 idiom crossings and closure conjunction. The audited report supplies the top 20 causes, owners and three examples. New full counts/delta pending. Twelve further real-ELF dependency controls pass (149 host checks total); .ksyms spelling cannot exempt an eBPF callee.

[Superseded native-boundary status](../../docs/history/wk-runs/wk-before-closed-restart-20261020.md) preserves the preceding results; its controller and STATUS observers are stopped. Raw remains compressed under `results/`. All-eBPF boot/BusyBox untested.

One command follows compiler changes, with 16 compiler workers, eight linkers and four four-vCPU/4-GiB KVM guests:

```sh
python3 experiments/wk-whole-kernel/run.py --jobs 16 --load-jobs 8 --guest-jobs 4 --batch-size 32 --watch
```
