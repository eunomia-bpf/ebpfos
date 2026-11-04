| Rule / group | Functions newly admitted | Differential test |
|---|---|---|
| Apply landed b0da5edeb: preserve unused scalar registers; all5 residual unknown-size entries | Advanced5,newly linked5,lost0;body admission gain0 | 64 compiled `input_seq_stop` calls;192 matching procfs readbacks in separate-native/compiled KVM |
| Apply address-word rule beff0a7e0 to the sole signed-offset entry refusal | Newly linked1:`LZ4_setStreamDecode`;lost0;body admission gain0 | Same shared procfs control;LZ4 calls0 |

Raw: `results/v-entry-bounds-20261019/`. [Functions and costs](functions.csv),[summary](summary.csv),[three-arm workload records](differential.csv). All7 inputs,writer tables and complete-body ELFs match. Complete admissions7→7;one unrelated entry still refuses. Linked0→1→6;frozen linked-name union3665→3671,scheduler linked in place297/827 unchanged. WK next full-image readback remains pending.

The borrowed entry tool predates RT's unused-register repair. A matched rebuild reverses only b0da5edeb with identical headers:1→6 links. Its older emitted code matches the borrowed tool on all6 generated entries. All77 [dependency records](compiler-dependencies.csv) match committed source;[identities](identities.csv). No new lowering,pointer authority,hint,per-CPU or verifier change. Inherited million-instruction/2048-subprogram limits unchanged.

The5-entry repair adds no NULL checks(8→8),adds5 BPF slots(233→238);cycles unmeasured. The address-word application adds1 guard and4 slots(22→26). Final shared RT switches6→0→6→0,checks30 entry-byte states and restores all6. The generic procfs workload uses existing Linux callers;individual return comparisons remain unmeasured.23 host refusal/positive controls and25,220 native-backend state pairs pass;these are not BPF executions.

[Regression readback](regression-readback.csv):source retention advances `tracefs_alloc_inode` past the saved undefined operand to `R1 must be referenced or trusted`,PC13. This reproduces its earlier30-root source test;new recovery credit0. The trust obligation remains.

After9eea90b36 was pushed,retired this step's owned build and compressed raw;[counts](retirement.csv). No canonical input removed.
