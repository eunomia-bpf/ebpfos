# The two execution states are the boot's, not the image's

## What was claimed and what is true

The previous report called the ratio's spread "a state of the compiled image",
because the compiled arms ran in two modes about 9% apart while stock's cells
looked flat. That reading was too strong, and the boots' own records show why.

Every compiled boot runs the workload **before** publication, when the Native
body is still in place. So each boot carries a probe of its own speed that has
nothing to do with the compiled image. Grouping the fifteen boots by that
probe:

| Arm, twenty boots | Fast | Slow | Fast median | Slow median |
|---|---:|---:|---:|---:|
| Matched stock (`selected`, no loader) | 19 | 1 | 164.5 ms | 184.9 ms |
| Generic (`before` publication) | 18 | 2 | 164.4 ms | 185.3 ms |
| Specialized (`before` publication) | 13 | 7 | 164.5 ms | 185.1 ms |

The same two values appear in all three arms, including stock, which never
loads a compiled body at all: 164.5 and 185.1 ms for the identical Native
function body. So the states are the machine's, not the image's.

And they carry into the measured stage. Grouping each specialized boot by its
own pre-publication stage:

| Pre-publication state | Selected stage, median | Boots |
|---|---:|---:|
| Fast (164.5 ms) | 173.4 ms | 10 |
| Slow (185.1 ms) | 187.7 ms | 5 |

Ten of fifteen boots agree between the two stages on which state they were in.
So a boot that is slow before anything is published is slow after, and the
specialized/fast figure of 173.4 ms is what the body costs on a normal boot.

## What this corrects in the ratio

The ratio's spread is host state, and the correct comparison uses it. Paired
within each boot, the specialized and stock cells of one boot share its
state, so the ratio is already state-corrected, which is why the pooled
median is stable at 1.0512 across three cohorts while the individual pair
values run from 1.0151 to 1.1446. The high pairs are slow boots where the
two arms did not move by quite the same amount.

There is a smaller question inside that, and twenty boots now bear on it: the
specialized arm's boots were slow seven times, the generic arm's twice and the
stock arm's once. A one-sided Fisher exact test gives p = 0.022 against stock
and p = 0.064 against generic. So the specialized boots are slow more often
than stock's, at about the 2% level, which is suggestive rather than settled,
and no mechanism is proposed: the arm differs from generic only in the
constant-field substitution, which acts inside one call chain and would not
be expected to change a whole boot's speed.

Because the pairing is within a boot, this does not bias the ratio. It does
mean the specialized arm contributes more of the slow pairs, which is why its
range reaches 1.1446 while the median stays at 1.0504.

## Not the explanation

The boots record CPU frequency and host instruction counts, and neither tracks
the state: 3186.9 to 3187.6 MHz in every boot, and instruction totals
overlapping freely between fast and slow boots. So it is not clock scaling
visible to the guest and not a difference in how much work the boot did.

## Limits

- Fifteen boots, grouped post hoc by a threshold at 180 ms. The two clusters
  are far apart and all five cohorts' boots fall into one or the other, so the
  grouping is not arbitrary, but it is still a threshold.
- The pre-publication stage is one workload execution per repetition, three
  per boot, so a boot's state is inferred from three samples.
- Nothing identifies the host-side cause. A per-boot record of the guest's
  vCPU-to-host-CPU mapping, or of the host's load at that moment, would be
  the next probe; the current boots keep neither.

## Evidence

`TREE/raw/specialization/measure/{os-20261110,os2-20261110,os3-20261110}/measure.csv`
and each boot's `guest/{before,selected,after}-*.csv.gz`. The grouping above
is recomputable from those two files alone.
