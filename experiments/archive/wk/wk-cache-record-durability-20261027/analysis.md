# Completed cache-record storage recovery

The current joint A–D census stalled near 19,300/21,594 recorded attempts with the offline cache accounting at 23,999,998,357 bytes of its 24 GB limit. Worker threads waited on the cache budget lock; this is a host storage problem, not a compiler or verifier refusal.

All 99,039 selected cache records predate the census launch. Their 1,600,002,912 payload bytes are retained in `results/wk-cache-record-durability-20261027/old-records.tar`. The maintenance controller read back every archived payload before retiring its identical cache copy under the existing reader and writer locks. No blob output or raw evidence was removed, and no cache or verifier budget was raised. The retirement released 1,704,214,528 allocated bytes. Cache accounting fell to 22,399,995,445 bytes; later census writes continue normally. Removing these cache copies can cause later cache misses; their archived bytes remain available.

An independent reader rehashed all 99,039 archived payloads and the complete archive, checked all six previously published scientific metadata files, and observed compilation advance beyond 19,300 without restarting the source controller. Per-record sizes, hashes and saved stamps are in the raw `payloads-*.csv`; the completed extract is [results.csv](results.csv). Launch, full maintenance source, before/after accounting and both readback receipts are retained beside the archive.

This finished storage operation changes no compiler or framework source, program instructions, admission, binding or STATUS. It does not finish the source census or validate the mandatory helper repair and frozen entry replay. Those phases continue separately; no regression matrix was restarted.
