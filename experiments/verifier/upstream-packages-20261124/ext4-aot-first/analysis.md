# ext4 AOT normal verifier, first pass (RQ2/RQ5)

Job1313/trial1795519916129830258 joins842 entry-program records:46 verified,
131 rejected with diagnostics,660 incomplete and5 load infrastructure.
The confirmed share46/842=5.46% is a lower bound while665 entries remain
open. The two guest receipts are1/137 despite orchestration return0.
This uses the actual AOT2395 package and frozen c642 AOT. Program bytes,
log15/16MiB,6,144MiB/four vCPUs/four loads and60CPU seconds are unchanged;
no producer, image build or component publication runs. CC/LD/AR0/0/0.

| Rejection class | Count |
|---|---:|
|pointer_provenance|78|
|memory_bounds|20|
|offset_bounds|14|
|global_linkage|9|
|register_initialization|5|
|call_structure|2|
|other|2|
|pointer_member_access|1|

batch000 retains no direct verdict for its512 entries and ends after the
600-second console inactivity bound. batch001 retains46 verified/131
rejected,137 without an observed direct-load result,11 without a terminating
diagnostic and5 stopped/infrastructure results. Its kernel log records
global guest OOM kills of python3.12 and image_export. Unknown rows remain
separate from verifier refusals; the exact object/program/function, batch,
status and first diagnostic are in entries.csv, and full diagnostics and
kernel/failed-console records are retained alongside it.

The same unknown-only20-entry guest replay used for Native is prepared for
the665 open AOT entries. Only guest partitioning changes; all per-load
parameters, image and code stay as above. The original first pass remains
separate. The Native/AOT original packages also differ in their retained
entry ABI projections/bindings;46 versus45 is not an isolated kernel-mode
effect or a completed comparison of rejection rates. Actual verified-tier
publication must observe its own fresh load/publication/restoration receipt.
