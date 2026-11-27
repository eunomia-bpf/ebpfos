# Sixteenth source version: fixed-window address indices

Question (RQ7/RQ5): does a shared fixed-window address representation allow
the existing verifier to follow this component's already bounded accesses?
Both report1997 I/O controls rejected at the connection map's end after
the framing helpers had inlined. Changing only call boundaries was insufficient.

Use one always-inlined rc_frame_index(index)=index&(RC_FRAME-1) for variable
byte accesses in number/command/reply framing, the saved argument address and
both sides of stream compaction. Keep all original comparisons, cursor
updates, returned lengths, parsing decisions and loop bounds. rc_word still
reads a parsed span with the existing literal word extent; no arbitrary
window is assumed for that subspan. No compiler, loader or verifier changes.

Source argument for reachable equivalence: all parser callers pass n<=4096.
The receive staging window uses min(len,RC_FRAME);stream append already tests
incoming n and used against RC_FRAME;rc_fill already limits its reply size.
Existing guards precede each variable byte access:cursor<n,or both CRLF bytes
inside n. A complete bulk frame has at+size+2<=n,so even a zero-length saved
argument starts below4096. Compaction consumes a successful frame within used,
so i<used-consumed and consumed+i<used<=4096. Consequently every actual
address index is0..4095 and the mask is the identity. No cursor,length,copy
count or result is masked;no loop cap or truncated workload is introduced.
These are the existing component's internal invariants,not a new Native
return/argument contract or permission. The host diagnostic is still required
and does not prove their inductive preservation in the actual kernel run.

Compile/run the existing binary/prefix/pipeline/full-window protocol diagnostic
with ASan/UBSan,then the unchanged three-root producer. Take this source
proposal's first ordinary/item19 report;the previous reports are not repeated.
Keep refusals and incomplete traces. Actual shared IDs in report1997 already
establish shared state2/socket3/cache9 for that guest,not application lifetime
or complete site proof. No publication,execution or timing follows from this
source step;no gain is predicted. Source semantics,ordinary bounds,site
premises and runtime ownership remain distinct evidence obligations.


## Continuation after report 2002's guest OOM

Report 2002 is already recorded by 7eedb92250. Its kernel log names OOM
kills of three python3.12 helpers and image_export; outer return code zero
and RT_COMPONENT_COMPLETE do not supply the missing I/O loader results.
Both I/O roots remain unknown/open2. Close is ordinary verified (2755
instructions) but site open60, including unresolved map-state mutex and
cookie call correspondence; a repeat close load cannot resolve those facts.

The next admission step reuses producer2000's exact retained r16 objects,
with each I/O root and its original in a separate report. This removes
simultaneous verification of the two complex candidates as a possible cause
of the named guest OOM. It changes only request grouping. Frozen 6144 MiB,
four CPUs, four loader workers, 60 CPU seconds and log level7 stay unchanged;
there is no producer/image build, new contract, budget increase, publication,
execution or timed repeat. This is infrastructure recovery for incomplete
admission, not another performance cohort or a new source spelling. The
existing report tool executes each pair's ordinary and verbose captures.
Keep any further OOM or CPU-limit/incomplete result. Once the jobs end,
collect/review with the existing sites module, retaining raw data and the
ordinary controls. Close's existing open60 remains a distinct unresolved
site obligation even if the two I/O loads complete.
