# Removing a real registration after callback quiescence

The compiled runtime now has a synchronous inverse for its actual tracing
registration. It first removes the entry, waits for the old callbacks to
return, then closes its owned link descriptor. A diagnostic duplicate
retains the link object throughout: it cannot reactivate the detached entry.
Registration epochs survive removal, so an old inverse cannot match a later
registration of the same program.

Separate native and compiled four-vCPU KVM guests match1,024 explicit syscall
cases and16 BusyBox copy/compare workloads. The compiled run retains eight
previous two-version switches and adds eight held removals, eight rebindings
and a final inverse. All130 checks pass, including the two unchanged source
executable comparisons. Median observed entry removal is1.040 ms; full
synchronous removal returns after249.686 ms. Instrumented ordinary syscall
medians are190 ns in both guests; they do not isolate switching support cost.

[Analysis](remove-analysis.md), [inverse checks](inverse-checks.csv),
[trials](removals.csv), [timings](inverse-timings.csv),
[cases](remove-cases.csv), [verdict](removal-verdict.csv),
[unchanged source executables](inverse-regression.csv),
[preceding switch checks](remove-prior-checks.csv),
[selection](remove-selection.csv), [attempts](remove-attempts.csv).
The remaining preceding-switch CSVs share the `remove-prior-` prefix.

```sh
python3 archive/experiments/rt-component-runtime/rseq-entry/run_remove.py \
  --out results/NEW-RSEQ-REMOVE
python3 archive/experiments/rt-component-runtime/rseq-entry/extract_remove.py \
  --run results/NEW-RSEQ-REMOVE \
  --out archive/experiments/rt-component-runtime/rseq-entry
```

The runner uses `.build/rt-rseq-remove-20261014-02/image` in place; the
[image builder](build_switch_image.py) accepts a new build/raw directory and
an available pahole path. Python orchestrates and reports. Loading, linking,
publication and registration inverses execute as verified compiled C.
No new KOperation, verifier change or whole-image eBPF batch is added.

This is the next registration-lifetime step on the existing stateless rseq
component. Stateful BusyBox groups remain open: the actual stock loader
refuses return modification on the admitted inode callback, and ordinary
zero-returning operations cannot use the current nonzero-result interface.
Those restrictions remain. Source timer/work/callback ledgers and live Linux
layout migration are not established by this runtime entry inverse.
