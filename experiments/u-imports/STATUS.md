# U status (2026-10-06)

- Phase: effect-idiom design and pilots; broad registration rollout stopped.
  [Locking](../../docs/idioms/locking.md),
  [allocation/transfer](../../docs/idioms/allocation.md),
  [references](../../docs/idioms/reference-counts.md): three drafts written.
- Each design records L1/compiler split, soundness obligations, limits and
  three real cohort candidates. New-design admitted/running: 0/0, untested.
  M2's first 2d3e census: lock candidates 285, references 240, allocation 74;
  aggregate-layout candidates are not proven idioms or predicted gains.
- Candidate pilots require complete idiom coverage: inode_io_list_del needs
  linked lock pairs plus list authority; owned input/output needs a genuine
  caller handoff; blocking mutexes need sleepable L1 entries (currently rejected).
- Latest completed matching round remains R e8e-5bc8: 839 compiled /26
  admitted /23 running; 293 native permissions across 222 callees.
  No new measured movement. Current canonical pin is 2d3e88d9f /1,012 roots.

| Historical first-denial class (e8e) | Roots | Callees | Compiled / admitted callees |
|---|---:|---:|---:|
| Scalar-effect/extent candidates under the unlanded proposal | 8 | 6 | 6 /0 |
| Explicit lock/IRQ effects | 42 | 22 | 15 /0 |
| Pointer-result lifetime/ownership | 76 | 50 | 25 /0 |
| Known sleep from nonsleepable entry | 1 | 1 | 0 /0 |
| Other effects/types (unknown sleep remains here) | 166 | 143 | 84 /1 |
| Total | 293 | 222 | 130 /1 |

- No lock/ownership callee in that table is both compiled and admitted.
  hrtimer_active is the one admitted callee in other; hints are not verdicts.
- Unlanded scalar-extent production changes and fixtures reverted by their
  own patches; no rollout commit. Pending extraction produced no KVM result.
  Raw canceled trial/ledger: results/u-fixed-memory-e8e-20261006.tar.gz;
  archive content readback passed. Retired 3.6 GiB canceled cut IR plus
  612 MiB obsolete own outputs; one kernel cache retained.
- Global resource serialization/caps removed; shared output writes/snapshots
  use one output-local lock. Four relevant host regressions pass; broad
  host suite also contains missing retired-plugin fixtures (raw logs retained).
- Next: refine census candidates into source-proven effect regions, select
  two or three complete real pilots per design, then implement/prove them.
- Initial census snapshot and output-lock tests:
  results/u-effect-designs-2d3e-20261006.tar.gz (readback verified).
