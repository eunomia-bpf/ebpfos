# Independent result review

Fresh read-only reviewer: e1_support_results. The reviewer received the E1 question, reviewed plan/code/config, raw ten-boot outputs and extracted CSVs, without a desired verdict. No extra job or script was run.

Run status: valid and complete for the stock/support-native control. The reviewer independently confirmed ten boots, all controller and workload return codes0, all forty output comparisons matched, TSC retained throughout, and no kernel fault strings. CPU/RAM/boot settings match. Both paging observations have LA57 clear. Actual configuration and producer-flag differences justify the combined-support-build qualification.

Raw-output recomputation matches all primary median paired ratios and ranges: getpid0.9680 [0.9624,0.9979]; fork through first getpid1.0689 [0.7629,2.3760]; pread1.0184 [0.7852,1.1067]; pwrite0.9974 [0.9175,1.0214]; pathname stat0.9121 [0.6389,0.9821]; BusyBox wall1.0977 [0.8925,1.8571]; lmbench fork1.2683 [0.2112,3.5307]; lmbench exec1.1190 [0.7125,1.3301].

The analysis correctly separates paired ratios from group medians and treats lmbench total wall time as adaptive-calibration diagnostics. The excluded virtio preflight is a setup failure, not a proposed-method win.

Tested hypothesis: inconclusive for a general support-overhead magnitude; valid workload-specific observations with substantial shared-host spread. Research value: supporting. Paper impact: additional E1 evidence, not an AOT or specialization result. Next decision: retain these controls; the matched AOT arm and frame comparison remain necessary.

Two wording corrections were applied: the live export diagnostic shows an active load at crc32_be, not necessarily completion through it; and a positive support gap is an observed combined-build difference, not a precise causal cost. Other jobs, including the export during part of the matrix, prevent that stronger attribution.

No blocking arithmetic or execution defect was found. No new compiler, verifier or runtime check is proposed or needed.
