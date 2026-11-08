# Short finite loops with several choices

| Rule | Functions newly admitted | Differential test |
|---|---|---|
| Extend the existing synchronous callback rule to short, proved finite loops with several choices per traversal | **Original `inactive_is_low`: before 1,000,001-instruction rejection; after admission at407 processed,35 total/peak states. One isolated gain; containing WK/BusyBox measurement pending.** | **2,048 complete calls match the same Linux function built natively and run in a separate KVM guest.** |

WK assigns this core function a verifier-work failure; its common closure
appears in14,346 image closures (overlapping). Its loop already has a proved
maximum of64 backedges, but the previous selection required8,192 aggregate
backedges. Repeated conditional choices can exhaust verifier work even when
the source loop is short. The generic C++ selection now also accepts a loop
with at least eight proved backedges and three conditional branches,
nonconstant selects or switch alternatives. These are profitability
thresholds. The helper still covers the entire proved source maximum;
unknown loops acquire no cap. The existing cut, scalar state, ordinary
interface, source completion and execution-context rules are unchanged.
The [end-state argument](../../docs/idioms/constant-loop-counts.md) remains
in the existing rule document. No new verifier analysis or budget is added.

The candidate uses65 callbacks and64 bytes of private stack, including its
original scalar argument; the independent scalar state is56 bytes. Its
original body, state step and synthetic entry all admit. The test entry also
checks at432 processed,35 total/peak states. Both original volatile counter
reads occur on the initial source path; saved progress preserves the derived
values. No current kernel counters are replaced or executed by the fixture.

One final ten-load group (four-CPU/4,096-MiB KVM):

| Original | Before / after emitted slots | Before / after result |
|---|---:|---|
| `inactive_is_low` |97 /170|1,000,001 processed,37,403 total/41 peak; admit407 processed,35 total/peak.|
| `int_sqrt` |77 /142|Prior admission retained:14,599 processed,345 total/81 peak;344 processed,36 total/35 peak. All real global helpers checked.|
| `_find_last_bit` |242 /242|Prior admission retained at505 processed.|
| `_find_next_zero_bit` |147 /147|Infinite loop at66 processed.|
| `pcpu_chunk_refresh_hint` |341 /341|Infinite loop at53 processed; real children retained.|
| `ktime_get_coarse_real_ts64_mg` |56 /56|Infinite loop at57 processed.|
| `strcmp` |37 /37|Infinite loop at37 processed.|
| `__lookup_mnt` |70 /70|Infinite loop at117 processed.|

The six requested objects and field tables are byte-identical to the previous
step after regeneration with the new compiler. Their new gain remains zero;
source progress, extent and publication obligations remain open. Two other
selected core functions have finite bounds but unsupported ordinary-call
interfaces/state and do not change. Other extracted source diagnostics add
no load or admission credit. No whole-image batch was run.

An initial pair extracted directly from canonical IR stopped before the body:
the optimized scalar formal still had its old source pointer description.
The actual pair uses WK084455Z's prepared selected units, which carry the
existing physical-argument descriptions. Both arms then share the exact same
unit, frozen025513Z lowering products and registered-L1 image, differing only
in the new loop selection. The first preparation is retained; no gain is
attributed across different inputs. The before object's8/16/32/64-MiB
level-two logs fill; the existing level-one fallback gives the complete
1,000,001-instruction verdict. Full logs are never treated as admission.

Execution initially exposed a fixture call using the C convention against
Linux's LTO `fastcc` definition. LLVM treats that mismatch as undefined and
removed the entry's work; **both native and BPF controls failed at case0**.
The C++ test-link adapter now matches each defined callee's actual convention
when its exact function type agrees; incompatible types and must-tail calls
refuse. It changes the fixture call, not the canonical callee body or any
product contract. Both failed artifacts and records remain compressed.

The final representative entry writes two controlled slots in its private
61-counter array, then invokes the actual selected `inactive_is_low` interface.
It compares the exact boolean result, one-time prefix, input fields and guards
against separate native Linux and an independent unsigned arithmetic result.
All2,048 cases match:169 pairs spanning zero, threshold boundaries, signed
extremes and negative values, plus1,879 deterministic random pairs; valid
indices0–59 and source wrapping products. This proves compatibility for the
measured cases, not SMP behavior, a complete ordered-read trace, performance
or live reclaim execution. Host diagnostics add256 complete short-loop cases
with matching volatile effects;108 existing bounded pairs, two NULL calls,
four nested completions, eight refusal bodies, two large source-count controls
and the address-bearing-state refusal also pass.

Compiler: LLVM18.1.3. Verifier: registered-L1 image SHA256
`11d33b167c3eff45a75a9aaeae7329227c53f093c60fb1d7ebb2984477d41ab2`, stock
semantics/budgets with the previously approved generic contracts; this is not
an unchanged upstream binary. Separate native oracle image SHA256
`b068d04e3e74e261e0965cd01ffe4f54b0ce3c3b590388b64130ab5476a0cba3`.
**Annotations +0 manual,1 existing total.** No field nullability promotion,
source pointer contract, kernel change, native-set entry or KOperation is added.

Raw: `results/u-short-source-loops-20261013/`, compressed commands, complete
and filled logs, serial output, records and failed candidates. The
[2,066-row CSV](short-loop-callbacks-20261013.csv) is below1 MB.
`compiler-and-selected-inputs.tar.gz` retains complete compiler include layout,
selected source/prepared units, frozen products, objects, fields and executors.
Canonical IR/BTF/images remain in place and are not copied. Restore it under
`.build/u-short-source-loops`; the [scoped runner](short-loop-callbacks-20261013.py)
supports `build --frozen`, `controls`, `prepare`, `group_prepare`, `fixture`,
`native`, `bpf`, `scope` and `readback`. WK's active run predates this change;
no completed whole-image increase or BusyBox closure gain is claimed.
