# SC: whole-image call target sets

[Private-helper incoming repair/CSV](ASSEMBLY-CALLER-EFFECTS-20261012.md)
retains native assembly callers and code-address exposure outside LLVM uses,
including aliases; exact data operands and compiled KOperations retain their
existing effects. APIC read/write stay open; WK acceptance and differential
remain pending.

[Callback-storage assembly repair/CSV](CALLBACK-ASSEMBLY-EFFECTS-20261012.md)
retains symbolic writers without losing private array producers or permitting
identity encoding. MC-proved non-writing streams still close. The two saved
mutable delay slots retain their targets but stay open in the thirteen-body
canonical query; WK impact and KVM differential remain pending.

[Private-key assembly repair/CSV](KEY-ASSEMBLY-EFFECTS-20261012.md) preserves
symbolic writers outside LLVM use graphs and refuses unsafe publication.
Both known ordinary keys survive. The eleven-body paired APIC rows stay
identical and open; no admission gain or KVM differential is claimed.

[APIC registration effects and CSV](APIC-REGISTRATIONS-20261011.md) recover
the selected driver at four boot probe/installer loads using exact linker
sections and source initializers. APIC read/write are the current priority;
their two known non-NULL targets each still leave writer/key and NULL-phase work.
WK admission and separate differential remain pending; clock read follows.
[Compiled void NULL states/CSV](STATIC-NULL-STATES-20261012.md) add APIC write's
return-only target while preserving source NULL values. Read's non-void NULL
state stays unresolved; unknown writes/updates still block both bindings.
[Guarded-copy effects/CSV](APIC-GUARDED-COPIES-20261011.md) remove known NULL
producers from the two guarded APIC read/write copies. Unknown writes/updates
and read's initial NULL semantics still block dispatch.
[Selected-driver store check/CSV](APIC-POINTER-STORES-20261011.md) confirms
the existing source index already carries both boot drivers through all 31
`apic` reads; no additional pointer-slot rule is needed.
[Assembly closure repair/CSV](APIC-REGISTRY-ASSEMBLY-20261011.md) keeps
symbolic writes outside LLVM use graphs as explicit registry obligations.

Latest completed WK `210138`: **17,643 compiled / 3,002 own-body / 2,776
closure-complete** out of 20,965. Its mixed compiler delta is
+5 / -10 / -8; no isolated SC credit. APIC read/write
remain open, blocking **12,631 / 12,630** overlapping compiled closures;
unresolved indirect target sets still stop **2,189** bodies.
[WK analysis and CSV](../../archive/history/wk-runs/wk-20261011T210138Z.md).

The selected-area, selected-container, source-merge, finite-field pointee and
frozen offset/callable-value rules have no isolated admission or closure delta
established by this mixed run. Separate KVM differentials remain pending.
The latest loss readback has nine loop rejections, six entry jump-limit stops
and one unchecked `lcm` body with no load diagnostic; no call-binding loss is
named. The void NULL-state rule awaits its next containing WK run.

Rule ledger (rule → functions newly admitted → differential test):

| Rule | Functions newly admitted | Differential test |
| --- | --- | --- |
| Bounded leading-array effect candidate withheld after paired applicability check | 0 claimed; [two secondary span repairs leave all 36 data classifications unchanged](CORE-RING-EFFECTS-20261011.md); no product change | Failed baseline/passing candidate compiler controls; four core source diagnostics; no KVM |

## Open problems

- `__switch_to_asm` lacks its incoming RSP binding (**10,588** compiled
  closures blocked in WK `020934`); the saved assembly failure belongs to P.
  Its unavailable effects remain. WK `175901` retains eight unresolved key
  updates and 19,538 unattributed writes; APIC/clock stay open, counts overlap.
- The source type walk follows fixed-array record elements and the first record
  in a flexible tail. The canonical tracepoint registration writer gains two
  stores to `struct callback_head.func`, both `rcu_free_old_probes`; eight other
  stores remain identical. This supplies source effects only.
- Producer-site retention and stable publication pass three compiler controls
  (28 source rows; report on/off IR byte-identical); the canonical query covers
  only seven hub writers — no closed target set or admission gain is claimed.

## Links

- [Ranking](PRIORITY.md); [source-effect prerequisites](effect-prerequisites.md)
- Older status narrative, candidate detail and the archived 2026-10-10-era ledger rows: [SC status detail before condense](../../archive/history/2026-10-11-sc-static-calls-status-detail.md)
- Raw: `results/sc-hub-source-20261010.tar.gz`, `results/sc-key-escape-20261010.tar.gz`, `results/sc-core-container-effects-20261010.tar.gz`, `results/sc-hub-verdicts-20261010.tar.gz`, `results/sc-wk-hubs-20261010.tar.gz`
- Committed extracts: `source-effects-20261010.csv`, `wk-001808-summary.csv`, `wk-001808-losses.csv`, `wk-001808-targets.csv`
