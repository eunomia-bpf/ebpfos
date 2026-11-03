# Independent result review

Fresh read-only reviewer `uc2_result_review`, 2026-11-03 UTC, inspected the implementation and raw primary runs without a desired verdict and recomputed the timings directly.

- Run status: valid, bounded. Five distinct targets plus two functional-error controls publish as verified programs and restore. Peer completes 15,048,865 iterations with zero syscall/shared-byte errors; 106 focused effects controls pass.
- Tested hypothesis: supported for the observed scoped admission and rollback. Functional correctness is separately contradicted by the wrong getuid return and stale geteuid after credential change. The refused getpid proposal does not demonstrate fork invalidation.
- Research value: supporting. Five useful speedups are not established. Median paired candidate/original ratios are 1.0181417, 0.9724414, 1.0221743, 1.0042229 and 1.0103883; faster-pair counts are 2/9, 5/9, 3/9, 2/9 and 1/9.
- Paper impact: mechanism/workload boundary. Across the 126 primary guest updates, median BPF_LINK_UPDATE interval is 55.0915 us (43.291?110.283 us), and median through first observed output is 60.2965 us. The five main proposals activate in 4.075?5.532 s.
- Next paper decision: retain the scoped verified-admission demonstration and semantic counterexamples; claim neither five speedups nor general safe self-modification.

Review limitations: upstream negatives retain socket contexts rather than tracing/component argument contracts; the successful model request uses the native gateway ID local-small after the literal fleet/local-small request failed; model-generation time is excluded from proposal-to-active; shared bytes are read-only; descriptor transfer and queued work are untested. The plan/config needed the two added targets and actual update measurements, now recorded. Each identity-preserving primary version lacks an output that distinguishes it from the original; getuid's wrong-return control independently establishes observable selection for that target. A separate five-target wrong-return witness run addresses the mechanism-engagement gap while preserving that exact-body limitation and all original timing data.


## Targeted follow-up: separate witness run

The same reviewer examined only the new scope-witness-01 results addressing its concrete mechanism-engagement concern. All five targets are verified, effects admitted, published and restored; A observes 31337 and 90 updates alternate correctly with original results. B completes 10,125,097 iterations with zero output/shared-byte errors. Guest exit 0, empty controller stderr and no warning/crash. The follow-up confirms observable selection per target, while retaining that these are separate versions/guest from the timed bodies. It does not change the five timing judgments.
