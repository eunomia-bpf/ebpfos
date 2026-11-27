# Fifth source version: ordinary maps and an unchanged receive callee

R4's SK_STORAGE helper is refused by the frozen extension context. This
version uses ordinary lookup/update/delete helpers and a HASH map instead;
the helper-allowed callback, program type and kernel verifier are unchanged.
The key is Linux's existing `sock_gen_cookie`, not an invented digest or
raw recycled socket address. Both cookie functions exist in the frozen
Native callable inventory and the source uses `linux/sock_diag.h`.

The HASH value remains the inline connection/FIFO record. A one-element
ARRAY provides its kernel-zeroed initial record to map_update_elem on first
use; no 22 KiB stack fixture or raw heap pointer is needed. This zero-template
map is never modified by the component. First insertion and later deletion
run under the same shared mutex; allocation/capacity failure disables caching
before a writer can go unobserved. Connection capacity derives from the same
64 MiB payload bound and record size, with NO_PREALLOC; the cache has its own
existing 64 MiB payload bound. Kernel map bookkeeping is additional. These
are explicit implementation bounds, not changes to Redis/client settings or
parameters adjusted from timing results.

The existing proposal splicer now accepts an optional original-callee import.
For `tcp_recvmsg_locked` it leaves the exact original C declarator and removes
only its body from the proposed unit. The original source tree and frozen
image body are untouched. Existing producer symbol/type binding must resolve
that existing function and its actual ABI; missing or incompatible binding
is an ordinary recorded failure. This avoids privately emitting an unchanged
queue walker inside a new caller. It introduces no new pointer contract,
function implementation or Native wrapper around a refused helper.

Compile the same three roots with the existing producer and
`--import-callee tcp_recvmsg_locked` into `raw/redis-tcp-map-import-20261127`.
Inspect whether the artifact really imports the original callee, then run
the ordinary/site report on these new objects. All earlier failures remain
recorded. No candidate is yet published, and the hardware-entry/value witness
and single five-pair Redis cohort remain unrun.

Report 1951 completed: receive -13 at nullable `msg_get_inq`; send -13 with
misaligned stack store at -133 (direct parser incomplete, normal control
rejected); close ordinary verified. Site comparison rejects all three,
including private-helper shared writes and changed refcount-warning sites.
This is partial ordinary progress only; no publication or execution.
