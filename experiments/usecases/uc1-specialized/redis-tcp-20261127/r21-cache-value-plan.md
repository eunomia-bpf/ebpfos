# R21: serialized cache-fill storage and one validated reply length

2046 ordinarycontrols reject both I/O roots for minimum pointer ranges
(recv159510/send9563instructions). Send's complete direct log ends atPC302
in scratch-write/map-update code. Receive direct log is truncated,so cache-copy
source tail is not exact terminal attribution. These are hypotheses about
source storage/dataflow,not a claimed cause or proof of improvement.

Move the existing rc_entry scratch field from each connection to rc_shared.
The same component mutex already serializes rc_fill,cachelookup/invalidation
and connection bookkeeping. Map update copies the scratch value synchronously
before unlock;no temporary pointer survives the call. This is one existing
field with a serialized owner,not another map,allocation or Native object.
Remove the now-unused connection parameter from the private fill helper.
All established connection/shared fields retain their previous coordinates;
append scratch after existing shared fields and remove it at connection end.
Connection value size shrinks and shared value size grows. The same RC_BYTES
payload bound remains;the existing connection-entry formula reflects its
new value size. No benchmark/census setting or performance tuning changes.

Have rc_lookup return the same locally checked reply_length alongside its
cache pointer. Parent copies and fast_length use that checked observation,
without reloading it from the map. The component mutex prevents another
component operation from changing the reply in that critical section.
No new guard,contract,permission or supported command is added. Cache epoch,
length limits,data and ordering decisions are unchanged. Scratch tail bytes
remain outside the returned reply length;no application reads them.

Protocol/parser code is unchanged,so reuse2045's framing diagnostic without
rerunning it;it does not test these changed kernel dataflows. Compile the same
three-root single component with the existing producer. Because shared and
connection map value definitions change,request the new close candidate too
in this version's first six-request ordinary/item19 report. This is not a
replay of the old close object,whose verified2755/siteopen60 stays historical.
Keep every refusal. Frozen image/kernel/Native/compiler/verifier/JIT/checks,
contracts/grants/budgets,6144MiB/4CPU/4workers/60CPU/log7/hostAS12GiB,workload
and five-pair median rule remain unchanged. No publication or timing claim.
