# The pinned ratio, replicated

## Why this cohort exists

`pinned.md` reported 1.0482 [1.0474, 1.0502] from one pinned cohort of five
pairs, against 1.0512 over twenty-five unpinned pairs. One cohort is a
measurement; two are a replication. This is the second, same command, same
images, same `SPECIAL_CPUSET=0-3`, new run name.

| Sample | Ratio | Range | Pairs |
|---|---:|---:|---:|
| `pin-20261110` | 1.0482 | [1.0474, 1.0502] | 5 |
| `pin2-20261110` | 1.0484 | [1.0462, 1.0500] | 5 |
| **Ten pinned pairs pooled** | **1.0483** | **[1.0462, 1.0502]** | **10** |

The two cohorts' medians differ by 0.02%. All ten pairs lie between 1.0462
and 1.0502, a span of 0.4%, and stock is faster in all ten.

## What this settles

The number to quote for this comparison is **1.0483 [1.0462, 1.0502]**, ten
pairs with the guest on four P-cores. It agrees with the unpinned median of
1.0512 to 0.3%, so pinning did not manufacture the result: it removed the
placement noise the unpinned cohorts carry, and left the same answer.

Reproduced twice, the figure is no longer one cohort's outcome. The unpinned
twenty-five remain in `headline.md` as what the isolation configuration
produces when it is left to the host's scheduler.

## What it does not settle

The compiled arm's own cost is untouched by pinning: generic still measures
181.1 to 181.6 ms against stock's 164.5, a uniform 10%. That is the image,
attributed at instruction level in `bodygrowth.md`, and it is what a change
to the emission would have to move.

## Evidence

`TREE/raw/specialization/measure/{pin,pin2}-20261110/`, each boot recording
its cpuset in `cpuset.txt`. Queue jobs 305 and 307; commits 409edcd9b4 and
d7a1b7dbad for the control and the first result.
