# Next BusyBox closure layer: compiler handoff

All six loop-bound or verifier-limit entries in WK's [next-layer table](../../../../../archive/history/wk-runs/wk-busybox-next-layer-20261013.csv)
now have measured returning forms. The five existing questions are reused;
the new standalone `_find_last_bit` experiment preserves its own 64-bit
interface. No carried-state representation is refined. Each linked README
now describes the exact source edge, saved values, source effects before the
cut and resumption destination in compiler terms.

| Rank / function | Overlapping BusyBox paths | Comparisons | Processed instructions, one / sixteen calls | Compiler shape |
|---|---:|---:|---:|---|
| 1 `_find_next_zero_bit` | 847 | 2,456 | 292 / 355 | [Save advanced word index after an all-ones read](../../../../../archive/experiments/proto/archive/loops/bitmap-zero-verified-steps/README.md#exact-compiler-shape-for-u) |
| 2 `pcpu_chunk_refresh_hint` | 847 | 960 | 57,046 / 57,109 | [Three loops after real-helper inlining; retain scan position and written hints](../percpu-hint-verified-steps/README.md#exact-compiler-shape-for-u) |
| 5 `_find_last_bit` | 846 | 1,392 | 841 / 910 | [Save decremented index and next-word mask; keep exhaustion exit](../bitmap-last-verified-steps/README.md#exact-compiler-shape-for-u) |
| 6 `ktime_get_coarse_real_ts64_mg` | 846 | 588 | 436 / 501 | [Two retry headers; retain pre-loop floor and timestamp writes](../../../../../archive/experiments/proto/archive/loops/coarse-clock-verified-steps/README.md#exact-compiler-shape-for-u) |
| 9 `strcmp` | 846 | 748 | 142 / 2,010 | [Save both incremented pointers after equal nonzero bytes](../../../../../archive/experiments/proto/archive/loops/strcmp-verified-steps/README.md#exact-compiler-shape-for-u) |
| 14 `__lookup_mnt` | 845 | 760 | 268 / 400 | [Save the already-read next node and search keys](../../../../../archive/experiments/proto/archive/loops/mount-lookup-verified-steps/README.md#exact-compiler-shape-for-u) |

These are **6,904 separate-native comparisons**, zero recorded errors, and
twelve accepted forms under unchanged 1,000,000-instruction limits. Five
functions have independent named primitive checks and ordered access traces.
`strcmp` has entry-context primitive checks and a named sixteen-call group;
its results/input bytes match native, but a complete ordered read trace and
independent primitive admission are unmeasured. No stronger claim is inferred.

The rank assumes `vma_interval_tree_augment_rotate`, `_find_next_bit` and
`pcpu_next_md_free_region` admit. Counts overlap and do not predict additive
admission gains. WK still records these originals as rejected or unchecked;
U integration and subsequent whole-image closure measurements are pending.
Private encoded pointers and checked adapters leave live object type,+lifetime, ordering and writer authority open. The reused dirty diagnostic
KVM image has stock verifier/JIT semantics and limits; it differs from WK's
current L1 image. Source code above low-level assembly stays compiled; no
KOperation, native-set entry, product change or new full run is added.

[busybox-next-layer.csv](busybox-next-layer.csv) joins the selected WK rows
to the committed measurement/case tables, including admission context and
raw-retention status. Earlier successful raw folders have been retired after
publication; their committed extracts remain. The new bitmap raw is retained.
The readback checks every selected form's case count, zero error columns and
pending count without repeating any measured compiler question or guest run.

Raw `results/proto-busybox-next-layer-shapes-20261013/` contains one scoped
extraction of five canonical source descriptions and their two real helpers,
the extraction command/result and compressed readback report. It supplies
no new admission or execution claim. [Source-edge CSV](busybox-next-layer-shapes.csv)
records seven source-edge descriptions, including two helper copies after
inlining. Numeric labels refer to these unwrapped canonical bodies; the
earlier prepared modules and inlining can rename cloned blocks. The new
bitmap's own measured [boundary extract](../bitmap-last-verified-steps/boundaries.csv)
records its actual cut labels.

The separate [timer execution follow-up](../../native-abi/hrtimer-active-jit/README.md)
closes the coordinator's earlier `hrtimer_active` gap: 80 actual JIT
comparisons, 3,136 reads, both retry paths and a permanently odd pending
control. It is not one of these six next-layer entries.

```sh
python3 experiments/proto/archive/loops/core-verifier-loop-cuts/busybox-next-layer.py
# If the source-description raw has been retired, recreate only that description:
python3 experiments/proto/archive/loops/core-verifier-loop-cuts/busybox-next-layer.py --describe-source --raw results/<fresh-description>
```
