# R22: express the bounded cache-value copy with indexed callbacks

2054 first verifies recv185967 and close2755 ordinarily;site remainsopen2/60.
Send still rejects-13 atbyte-storePC311,10692instructions,in cache-fill
scratch-copy neighborhood. The shared owner alone did not remove that refusal.

Replace only rc_fill's generic memcpy of reply data with the existing BPF
bounded iterator. The original guard already requires1<=n<=RC_VALUE+32(544).
Copy the first real byte directly to retain a private noinline callback,then
copy remainingn-1 bytes through the same helper. Callback index+fixedbase
addresses modulo544;for every actual0..n-1 index this is the identity,not a
cap,truncation or additional runtime guard. Source and destination belong to
different existing connection/shared maps,so forward copy preserves memcpy
semantics. Return/order/length/invalidation and map definitions do not change.
No new allocation,map,check,contract,grant or Native call is added.

Use the existing three-root single-component producer,then firstfour-I/O
ordinary/item19 report. Close body/mapdefinitions unchanged,so preserve2054
verified/siteopen60 rather than reloadit. Protocolunchanged;reuse2045host
framing diagnostic without replay,not a proof of this changedkernelcopy.
Keep all failures. Frozen kernel/image/Native/compiler/verifier/JIT,budgets,
6144MiB/4CPU/4workers/60CPU/hostAS12GiB,benchmark and five-pair median
rule stay unchanged. No publication,program execution or timing is implied.


Diagnostic correction after2054:sites.py defaults to and requires level15;
log7 is ring-buffer mode and lost the normalized function listing. Frozen
bpf_verifier.h definesbit8 as BPF_LOG_FIXED. Use the existing report-only
default15,which preserves the log prefix. Ordinary controls staylevel4;
program bytes/load flags/log-buffer size/CPU/memory/benchmark are unchanged.
This is a log-capture repair,not a new check or performance tuning. Preserve
all old log7 results and any remaining truncation/open obligations honestly.
