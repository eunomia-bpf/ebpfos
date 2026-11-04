# px3-adx-independent-carry-flags-20261010-01

Recorded from `results/px3-adx-independent-carry-flags-20261010-01`. Storage, age and raw availability are in the [inventory](INDEX.md).

This native four-vCPU AMD EPYC/KVM module executes ADCX and ADOX in both orders at 32/64-bit widths, with separate destinations/sources and independently armed CF/OF combinations. It varies carry and signed-boundary inputs in task and hard-timer contexts. GCC 13.3.0 uses `b809cfaaf37b` headers; the guest is diagnostic Linux #63. ADX and flag-seeding support are reported present. No BPF replacement, compiler lowering or verifier admission ran.

The [case CSV](px3-adx-independent-carry-flags-20261010-01.cases.csv) retains both results, full source registers, armed/middle/final flags, expected carry calculations, signed-overflow comparisons, context checks and elapsed intervals. Both instruction orders match the independent carry chains. ADCX changes CF while preserving OF; ADOX changes OF while preserving CF. The tested ADOX OF is an unsigned carry and differs from signed overflow in some saved cases. Other observed arithmetic flags remain as armed, including a preserved zero flag with a nonzero arithmetic result. Full source registers and context checks pass, the completed workload reports no failures and the guest reports zero exit.

Current assessment: a faithful lowering needs two independent flag channels and preservation of the other source-observed flags. It cannot reuse the signed-overflow result of ordinary ADD for ADOX. These bounded native controls supply machine semantics evidence, not a compiled replacement, processor-independent timing or current WK gain. The intervals include clock and flag handling; memory and aliased-register forms remain untested.

Earlier observation extracts: [px3-adx-independent-carry-flags-20261010-01.001.csv](px3-adx-independent-carry-flags-20261010-01.001.csv), [px3-adx-independent-carry-flags-20261010-01.002.csv](px3-adx-independent-carry-flags-20261010-01.002.csv).

Reader inspection version: 9. Table format revision: 2. Key-data format revision: 2.
