# R18: use the existing BPF bounded callback iterator

Question: can the frozen producer represent this component's input-bounded
iteration with the kernel's existing bpf_loop helper and obtain complete
ordinary I/O verdicts after r16/r17 repeatedly exhausted the guest's memory?
The OOM traces identify no precise exploding loop. This is a different
iteration mechanism,not another arithmetic or call-boundary spelling.

The frozen source already supplies BPF_FUNC_loop in kernel/bpf/helpers.c,
the callback implementation/prototype in kernel/bpf/bpf_iter.c:727-762 and
callback verifier handling in kernel/bpf/verifier.c:set_loop_callback_state.
Existing syscall captures identify the component's program type26 andflags1024.
Source availability does not establish helper availability in the actual
frozen runtime or that the producer retains callbacks as BPF functions.

Replace only three existing loops:the decimal digit scan,the simple reply's
CRLF scan,and stream compaction. The same comparisons and failure decisions
move into callback state;numeric overflow is returned to the same caller.
The line scan increments the same cursor until its existing stopping test.
Compaction copies the same bytes in the same order;the old initial signed
loop comparison chooses zero or the original positive remaining length.
All parser callers operate within the existing4096-byte window. Each scan
therefore needs at most n callbacks and compaction at most used-consumed;
these are input-derived bounds,not an added cap or an early truncation.
Flags are0. No helper error is expected for these reachable arguments;no
new helper-error check or failure mode is added to change parsing decisions.
Keep r16address indices,outer stream/array loops and every other source guard.
Keep maps,mutex,ordering,invalidation,Native calls and benchmark unchanged.

The existing host protocol diagnostic uses a host iterator executing the
same callbacks and the kernel's stop/iteration-count semantics for reachable
inputs. Its existing binary,prefix,nested,pipeline/full-window cases remain;
no new test case is added. ASan/UBSan checks host framing only,not actual
helper execution,admission,mutex/lifetime or application correctness.

Commit,then compile/run that diagnostic and produce the same three-root
single component through the existing producer. Inspect actual emitted helper
calls/callback symbols. If produced,take the first ordinary/item19 report of
only the two changed I/O roots and their originals. Do not repeat close's
unchanged verified2755/siteopen60 load. Its independent site obligations
remain even if both I/O roots obtain terminal results. Keep helper relocation,
callback,ordinary rejection,incomplete and site evidence honestly. No new
compiler/verifier/JIT/check/contract/grant/budget,image build,publication,
execution or timed cohort is authorized by this source step. The frozen
6144MiB/4CPU/4workers/60CPU/log7 and12GiB hostAS remain unchanged. Redis's
five-pair median-throughput rule is unchanged and its cohort unconsumed.


## Repair: redis-loop-missing-callback-provider

Report2031 has complete ordinary controls:-ENOENT rc_number_step,0instructions
for both I/O candidates. The same originals verify. The units extractor
explicitly leaves function-valued callbacks as declarations requiring a
separate compiled provider. The experiment driver selected only publication
roots,so the three new callback bodies never entered source-providers.json.

Expose the existing source_proposal functions/targets distinction through
--support-function on this same experiment adapter. Compile the three actual
callbacks from the same proposed TU as support providers;targets remain the
three original publication roots. The unmodified original TU contributes its
actual original roots/facts only;new callback names supply no original fact,
new contract,permission or synthetic Native address. Existing source-provider
composition must decide whether the references resolve as BPF functions.
A compiled support provider is not a published or separately admitted entry.

C semantics and host diagnostic2030 are unchanged. Preserve initial producer
2029/report2031 and raw data;use the same producer with a new output record
for this named missing-input repair,then first repaired ordinary/site report
of four I/O requests. Inspect actual callback symbols/imports and retain
failure honestly. No compiler/verifier/JIT/loader rule is changed or relaxed;
no image build,extra check,contract,grant,budget,timing or trusted fallback.
