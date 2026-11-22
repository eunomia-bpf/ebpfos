# M10 1812: switching and reclamation

Question: what pauses and reclamation did the completed final-image composition run actually observe?

Setup: job1812/trial1795246806688829237, kernel c6426300d8, relink1804 AOT
bzImage6,685,696B, four vCPUs and8GiB guest RAM. It ran two rounds of left/right
cgroup bindings for alloc_pid, filemap_get_entry, inet_hash_connect and loop_add:
16 phases. The raw run is
`/workspaces/store/trees/edit-loop-native/raw/components/four-scoped-20261121T074006/`.
Its saved `observations.json` already parses the loader control timestamps,
four-second getpid pause probe, delayed program-ID queries and vmalloc readings.
Host-only reader1923/trial1795317689203956546 returned0; no guest or build was
replayed. The existing measurement-I/O control1925 passed1 in2.80s; the later
1927 run also exercises the actual option-report CLI after its import repair.

| Observation | N | Minimum | Median | Maximum |
|---|---:|---:|---:|---:|
| Publication operation, ms |16|8.736983|13.303195|15.862515|
| Detach operation, us |16|34.617|56.4055|125.578|
| Application's maximum gap in its four-second window, ms |16|1.221022|6.250119|111.023905|
| No-publication baseline maximum gap, ms |2|1.131164|2.071196|3.011228|

[pauses.csv](pauses.csv) retains all raw-ns durations, sample totals and counts
over1ms. There are two baseline windows, one per round; eight phases reuse each
baseline. They are not16 independent controls. Publication/detach durations are
the loader's control-operation wall times, not global stop-the-world intervals.
The application maximum spans loading and publication and includes scheduling;
subtracting a baseline maximum would not isolate a causal switch cost.

| Reclamation observation | Result |
|---|---:|
| Program ID still findable immediately after loader references close |16/16|
| Program ID absent with ENOENT at the delayed3s query |8/16|
| Program ID still findable at that query |8/16|
| Phases returning24,576B of observed BPF/module vmalloc area by the later reading |12/16|
| Phases returning0B |4/16|
| Last recorded matching vmalloc area |98,304B|

[reclamation.csv](reclamation.csv) preserves every ID and both vmalloc samples.
The four zero-return phases are the loop_add left/right phases in both rounds;
their IDs also remain present at3s. The final matching area is96KiB. The probe
waits3s before the ID query and another3s before the second vmalloc reading;
these are two observation times, not exact reclamation latencies. Some IDs
remain present at the earlier query even when the later area reading falls.
The existing vmalloc probe sums caller names matching bpf_jit, _module_alloc,
bpf_prog or bpf_jit_binary; it does not attribute individual physical pages or
prove that every executable allocation is reclaimed. A missing ID alone does
not prove memory release, and a present ID is an observed retained reference,
not proof of a permanent leak.

Conclusion: publication takes8.737–15.863ms here and detach34.617–125.578us.
Application gaps reach111.024ms under this instrumented run. Reclamation is
partial within the recorded window; an all-code-reclaimed claim is unsupported.
The original16 phases publish/restore successfully and witness JIT execution,
but their actual load tier is trusted. These observations add no static-safety
or confinement claim and change none of the six coverage definitions.
