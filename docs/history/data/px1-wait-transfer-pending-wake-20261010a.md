# Pending-wake transfer attempt failed during module insertion

Recorded from `results/px1-wait-transfer-pending-wake-20261010a/`; storage, date and raw status are in the [index](INDEX.md).

This real native KVM attempt loads a pending-wake transfer probe into diagnostic Linux `7.1.8-00269-gb809cfaaf37b-dirty #63`. The saved command and console remain in the [original extract](px1-wait-transfer-pending-wake-20261010a.001.csv). The guest reports module failure at index zero with error -22, `insmod` reports Invalid argument, and `PX1_EXIT=22` precedes poweroff. The [failure extract](px1-wait-transfer-pending-wake-20261010a.failures.csv) preserves repeated failure observations and the separately recorded guest exit.

No successful case table, completed wake-transfer oracle or BPF admission is retained. The raw failure code does not identify which internal prerequisite failed; diagnosing that needs the matching module source and a separate corrected attempt. This record remains a failed native fixture, not evidence for successful wait ownership transfer or preserved pending wakes. Repeated failure markers are not independent experiments. Poweroff does not turn the reported guest failure into success. No compiler or guest was run during this review.

Reader inspection version: 9. Table format revision: 2. Key-data format revision: 2.
