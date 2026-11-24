# ext4 Native normal verifier, first pass (RQ2/RQ5)

Job1312/trial1795519915363462797 returns0 at the census orchestration level.
The individual guest receipts are1 and137, and their incomplete results
remain explicit. This pass reads the actual842-program Native2470 runtime
package, frozen c642 Native and the unchanged exporter. It uses normal
verify-only loads with log15,16MiB logs,6,144MiB/four vCPUs per guest,
four load workers and60CPU seconds per proof. No trusted retry, component
publication, producer or image compilation runs; CC/LD/AR0/0/0.

| Entry-program result | Count |
|---|---:|
|Verified|45|
|Rejected with a terminating diagnostic|130|
|Incomplete|661|
|Load infrastructure|6|
|Total|842|

45/842 is the currently confirmed verified share,5.34%, with667 entries
still open. It is not a completed admission denominator. The ordinary
rejection classes are pointer_provenance77, memory_bounds20,
offset_bounds14, global_linkage8, register_initialization6, call_structure2,
other2 and pointer_member_access1. entries.csv retains each exact
object/program/function, diagnostic, status and batch; diagnostics.json.gz
retains the full logs rather than only the first diagnostic.

All512 entries of batch000 lack a retained direct-userspace verdict. Its
serial shows original exporter progress and then a600-second console
inactivity timeout while objects492/491 were in progress. No final guest
kernel log/export survives that termination. A serial rc=-13 line is not
a retained normal replay verdict with its complete diagnostic, so those
entries remain open. batch000-failed-serial.log.gz is the exact evidence.

batch001 retains45 verified and130 rejected entries,138 without an observed
direct-load result,11 with a syscall error but no terminating diagnostic,
and6 stopped/infrastructure results. Its kernel log records global guest
OOM kills of python3.12 and image_export. Those are guest resource failures,
not proof of program rejection. The six infrastructure entry names are
update_tind_extent_range, write_end_fn, write_mmp_block,
write_mmp_block_thawed, xattr_find_entry and aio_ring_mremap. Their joined
diagnostic is "no direct-load diagnostic"; attributing each stopped child
to a particular OOM kill rather than another termination needs its missing
child-PID/result join. Raw kernel evidence and all original records remain.

The next replay isolates only667 incomplete/infrastructure entries into
guests of at most20 through the same census runner, following the retained
small-guest real-fix replay method. Program bytes, kernel, per-proof budget,
logs, guest RAM/vCPUs and load concurrency remain unchanged. Guest
partitioning changes from512 to20; this is failure isolation, with the first
pass retained separately. --retry-census selects recorded unknown statuses
through the accepted-replay selection machinery without pretending they
were accepted, overwriting prior verdicts or changing any of the six
measurement definitions. Its focused existing test passes after installing
the missing host-only pytest dependency; that installation builds no image.
Verified-tier publication follows the retained actual results and must
observe its own execution_tier rather than trusting a manifest label.
