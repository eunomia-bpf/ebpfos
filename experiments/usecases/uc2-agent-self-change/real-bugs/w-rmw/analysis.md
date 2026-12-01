# Original wide-RMW write authority

## Question

Can the existing machine decoder recover original Linux wide memory-RMW write scope without weakening admission? The benchmark remains all 103 real fix pairs and the complete 4,887-root Native49/AOT51 `native_call_contract` class. Admission catches modeled bugs, not malice.

## Setup and repair

Both field tools and the image exporter use one main snapshot, `39238799500ddf0e5effa7357050b16ab4748859`; only the recorded W patch differs between field-tool arms. The existing `liftMemoryRmw` decoder now exposes an optional, non-mutating destination footprint after its MC operand, width, address and element checks. It rejects GS queries because that footprint does not retain CPU-instance selection. The field extractor consumes this existing decoder alongside CMPXCHG/XADD. Querying an original destination does not require an emitter binding; actual lowering retains its descriptor requirements and unchanged emission tail.

The field/BTF span checks and the kernel's object, stored-value, type, nullability and lifetime checks remain. No pointer capability, Native complete-memory tag, new unsafe body, function-specific annotation, call-path check or wrapper was added. Production changes are 12 added / 2 removed lines in two existing modules; no test or fixture was added.

The whole-class arm holds BPF objects, frames, pools, kernel and exporter fixed; only `field-authority.tsv` differs. Both tables are generated from the original Native49 `linked-ir.bc` and native BTF. Every one of the 4,887 canonical targets matches the existing prepared-entry set. Counts use canonical `loads.csv` rows with verified tier, load_error=0 and verified_error=0; preferred helper exports and trusted-tier success receive no credit.

The 103-pair arm holds the Native48 kernel and all 183 existing packages fixed. Both tables use the same retained 97 original native/baseline-lowered units, retaining each root's own rows through the existing terminal-authority convention. These original-image units are not the proposed pre/post bodies. Both resulting tables are byte-identical: 4,266 rows, 128,727 bytes. Different image generations are never combined into one causal count.

Commands and inputs are in `config.json` and `results/uc2/w-scope-02/`. From the repository, the recorded after command can be rerun with:

```sh
python3 -c 'import json,subprocess; subprocess.run(json.load(open("results/uc2/w-scope-02/class-after-command.json")),check=True)'
```

Observe the maintainer's memory threshold before replaying. The original source tables and actual compiled tools remain under `/workspaces/uc2-inputs/w-scope-02/`.

## Results

| Metric | Before | After |
| --- | ---: | ---: |
| Whole-class first diagnostic: field authority |5|3|
| Whole-class verified roots /4,887 |14|14|
| Newly verified / lost roots |-|0 /0|
| Post-fix verifier admission /103 |1|1|
| Post-fix verifier plus differential effects /103 |1|1|
| Established defect-attributed pre-fix refusals |0|0|
| Original authority table rows |1,829,263|1,852,599|

The 23,336 added exact-span rows affect 548 original function scopes; none were removed. These include compiler-width variants, so they are not 23,336 distinct source stores. No new whole-image verified share is claimed. The previous W report had 6 field refusals; current main already advances `tear_down_vmas` before this patch. Only 5 → 3 belongs to this repair.

| Original Linux function | Before | After |
| --- | --- | --- |
| `___free_pages` |missing field authority, type 49415 / offset 52 / size 4|Native `__free_frozen_pages` lacks complete memory contract|
| `_perf_event_refresh` |missing field authority, type 50896 / offset 908 / size 4|Native `_perf_event_enable` lacks complete memory contract|

The remaining field refusals are `folio_end_writeback_no_dropbehind`, `blk_mq_start_stopped_hw_queue` and `vfs_open`. All 14 accepted roots are identical before and after. `class-results.csv` contains every canonical root.

The only admitted real-fix pair is 87, `ring_buffer_iter_dropped`; its pre-fix version also verifies. Fresh current-main differential-effect tools allow the fix and refuse the reverse proposal with `affected_effects_differ`. This is not evidence that the verifier detected that Linux defect. Across 206 members, 21 frontend/extraction stops and 2 backend stops remain in the denominator. Of 183 packaged members, 171 produce verifier refusals, 10 fail import/loading without a verifier log, and 2 verify. `pair-results.csv` separates these stages. No bug body was activated or executed.

Four unchanged upstream selftest bodies were loaded with the after authority table; all stayed refused and exported no code:

| Existing case | Kernel diagnostic | errno |
| --- | --- | ---: |
| `read_uninitialized_register` |`R2 !read_ok`|-13|
| `read_invalid_register` |`R15 is invalid`|-22|
| `t_init_r0_before_exit` |`R0 !read_ok`|-13|
| `stack_out_of_bounds` |`invalid write to stack R10 off=8 size=8`|-13|

The existing host locked-RMW test passes 10 operations × 100,000 value comparisons and both four-thread sums of 400,000. Its five unsupported-form controls stay refused. The executed evidence is `host-lowering-executed.log`; an earlier direct-script invocation that did not call main receives no test credit.

## Limits and resource handling

These are projected function versions under retained current configurations, not full historical pre/post kernel builds. The original 97-unit pair context is not a complete-image closure. Field permission alone does not establish correct values, ownership, publication or behavior. Logic errors and locking/lifetime errors outside the verifier's model can still admit; no malicious-author protection is claimed. The two advanced functions remain trusted because their Native-call barriers are unresolved.

The broad Native48 reader was stopped at 2 GiB shared availability and is excluded. The Workspace container subsequently restarted at 22:21:53 UTC with Error 1; its previous log ends in a WireGuard watchdog timeout, not an established OOM verdict. Completed tables, tools and source edits survived on the persistent volume. Two local guest-setup errors launched no guest and are excluded. A repeated same-input before export/collection through the HA exec helper yields no additional scientific or timing credit; the preserved complete raw rows agree. The after run used one explicit control-plane host. Its output stream timed out, so the existing job was watched without redispatch until rc 0. No timing comparison is claimed.

KVM starts observed 26, 24 and 12 GiB available. Own ended scratch was deleted; no other workstream's scratch was removed. Recorded manual deletion reclaimed at least 75,431,936 allocated bytes, excluding automatic restart/staging removal. Receipts are `cleanup.json`, `cleanup-trials.json` and `cleanup-ended-scratch.json` in the raw directory. The conservative entire-UC2 input bound is 15,031,308,288 bytes, below 20 GB; current W inputs occupy 235,671,552 bytes. No kernel link or `tools.eval measure` was run.

## Conclusion

W reduces its target first-diagnostic count 5 → 3 with 0 new verified functions and 0 lost functions. This is a source-authority repair that other mechanisms can compose with, not a completed admission claim for those two functions. Keep working on W's remaining byte-RMW and copy/write-scope cases.

Independent result review: VALID supporting scope repair, no blockers. The fresh reviewer independently reproduced all canonical root and pair verdicts, table/input comparisons, differential effects and unchanged negative controls. No authority bypass or scope violation was found. Production growth is 12 added / 2 removed lines with zero test growth; the complete-population CSV sizes are justified. No additional experiment is required. W remains incomplete.
