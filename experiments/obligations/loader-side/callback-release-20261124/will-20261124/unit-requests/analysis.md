# Selective original-unit restoration (RQ2/RQ4)

Coordinator10:58 replaces full-unit restoration: inputs/build/src are final,
and the full04-isolation-restored.marker will not appear. This is a data
preparation result, not a candidate production or execution result.

Job1305/trial1795518178697583693 reads the frozen prepared provider map and
per-unit inputs.json/provider-units records, using32 parallel readers. It
also includes the pair instrumentation's explicit bpf_trace_vprintk native
declaration. The request file is written at the requested local location,
/workspaces/.agent-state/coordinator/units-request.txt, one exact units/<dir>
per line, preserving any earlier requests. No image/compiler/producer runs;
CC/LD/AR0/0/0 and guest0. Returncode0,0.64s.

| Producer | Requested original directories |
|---|---:|
|Item8 A/B filemap pair, RQ4|5|
|Item23 W1, RQ2|187|
|Item21 update stream, RQ2|285|
|Union|435|

The five pair inputs are units/0_21192 (__folio_batch_release),
units/0_17581 (filemap_get_pages), units/0_14891 (folio_mark_accessed),
units/0_17686 (touch_atime) and units/0_4841 (bpf_trace_vprintk). Both retained
pair roots have empty provider-units lists, but native-call Source ABI
consultation still reads original source.bc: empty private-import lists do
not establish that no original unit is consulted.

units.csv retains1309 original dependency relationships, including overlap.
The363 missing-name rows (W1264, stream99) have no original unit in the
frozen provider map; they are additions, uncompiled names or inventory
limits, not363 missing archived directories. No guessed directory is
requested for them. Changed versions can introduce private imports absent
from these original records. The actual producer's next dependency record
extends the request then; this report does not claim a complete read trace
of code that has not been produced.

Producer readiness uses raw/units-<dir>-restored.marker for its requested
directories, alongside the already restored inputs/build/src. Existing
runtime packages and the active Native retirement run need none of this
unit restoration. The Native/AOT/item24 runtime order remains unchanged.
