# px3-repe-cmps-fault-flags-20261010-01

Raw: `results/px3-repe-cmps-fault-flags-20261010-01`. Date, storage and raw availability: [inventory](INDEX.md).

This native KVM module measures literal REPE CMPSQ register progress, arithmetic flags and page-fault address on mapped pages with unmapped guards, in task and pinned hard-timer contexts. Frozen `b809cfaaf37b` headers, GCC 13.3.0 and the existing Linux `7.1.8-00269-gb809cfaaf37b-dirty #63` image define the tool/input scope. The guest runs on AMD under KVM. The case CSV preserves armed/returned/fault-frame flags, RSI/RDI/RCX, compared words, selected fault side, context and elapsed time; compressed guest exports are readable to completion.

This initial attempt expected a partial fault to restore the initially armed flags. Its first partial source fault instead returns and saves the flags from the completed equal comparisons, causing the diagnostic assertion to fail. Two module initializations stop at that same stage; the extract keeps each initialization separately. The guest exits with failure and a clock-watchdog notice is retained. This is an observed disagreement with the diagnostic expectation, not a passing instruction-equivalence test. The [later run](px3-repe-cmps-fault-flags-20261010-02.md) changes the expectation and records the behavior without erasing this failure.

CSV extracts: [px3-repe-cmps-fault-flags-20261010-01.001.csv](px3-repe-cmps-fault-flags-20261010-01.001.csv), [px3-repe-cmps-fault-flags-20261010-01.cases.csv](px3-repe-cmps-fault-flags-20261010-01.cases.csv), [measurements.csv](../../../experiments/proto/archive/native-abi/repe-cmps-fault-flags/measurements.csv).

Reader inspection version: 9.
Table format revision: 2.
