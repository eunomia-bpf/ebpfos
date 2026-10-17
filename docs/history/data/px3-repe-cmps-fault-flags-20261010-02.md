# px3-repe-cmps-fault-flags-20261010-02

Raw: `results/px3-repe-cmps-fault-flags-20261010-02`. Date, storage and raw availability: [inventory](INDEX.md).

This native KVM module measures literal REPE CMPSQ register progress, arithmetic flags and page-fault address on mapped pages with unmapped guards, in task and pinned hard-timer contexts. Frozen `b809cfaaf37b` headers, GCC 13.3.0 and the existing Linux `7.1.8-00269-gb809cfaaf37b-dirty #63` image define the tool/input scope. The guest runs on AMD under KVM. The case CSV preserves armed/returned/fault-frame flags, RSI/RDI/RCX, compared words, selected fault side, context and elapsed time; compressed guest exports are readable to completion.

The [experiment report](../../../experiments/proto/archive/native-abi/repe-cmps-fault-flags/README.md) changes the initial flag expectation into an observation while preserving the instruction and fixture. The final workload reports no errors: complete and mismatch-terminated compares, partial/immediate source/destination/both faults and zero count are covered forward and backward. Partial faults retain flags from the preceding equal comparisons; immediate faults and zero count retain initial flags. The fault frame and continuation agree, both pointers advance only for completed comparisons, and neither page is modified. Both-invalid cases select the destination in this run, unlike the source choice in the earlier REP MOVS control.

These are platform-specific native observations; the discrepancy with the cited Intel description has no established cause here. Neither instruction supplies a universal fault-priority rule. There is no BPF compiler/verifier/JIT execution or WK gain. Timings include guest bookkeeping and stock fault handling; resumption, other machines and other instruction sizes remain unmeasured.

CSV extracts: [px3-repe-cmps-fault-flags-20261010-02.001.csv](px3-repe-cmps-fault-flags-20261010-02.001.csv), [px3-repe-cmps-fault-flags-20261010-02.002.csv](px3-repe-cmps-fault-flags-20261010-02.002.csv), [px3-repe-cmps-fault-flags-20261010-02.003.csv](px3-repe-cmps-fault-flags-20261010-02.003.csv), [px3-repe-cmps-fault-flags-20261010-02.004.csv](px3-repe-cmps-fault-flags-20261010-02.004.csv), [px3-repe-cmps-fault-flags-20261010-02.005.csv](px3-repe-cmps-fault-flags-20261010-02.005.csv), [px3-repe-cmps-fault-flags-20261010-02.cases.csv](px3-repe-cmps-fault-flags-20261010-02.cases.csv), [measurements.csv](../../../experiments/proto/archive/native-abi/repe-cmps-fault-flags/measurements.csv).

Reader inspection version: 9.
Table format revision: 2.
