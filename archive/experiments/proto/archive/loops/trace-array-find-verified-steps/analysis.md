# Linux trace-array lookup, 2026-10-12

Raw attempts: `results/proto-trace-array-find-verified-steps-20261012-01/`
and `results/proto-trace-array-find-verified-steps-20261012-02/`. This selected
prototype asks whether the unchanged generic backedge cut preserves the
composition of a circular-list traversal and the actual Linux `strcmp`.
The preceding anonymous-memory iterator prototype listed this question.
The [core failure inventory](../../../../../../experiments/proto/archive/loops/core-verifier-loop-cuts/wk-core-failures.csv)
records `trace_array_find`'s original infinite-loop refusal. Its source shape
has one unbounded natural loop before inlining `strcmp`; retaining that
helper exposes a second loop. No caller-gain count is inferred from this shape.

The selected recursive LLVM extraction contains `trace_array_find`, the
real `strcmp` body and the external `ftrace_trace_arrays` list head. The
native original keeps its source instructions and calls the real helper,
renamed only to avoid collision with the controller's libc. The separate
observation clone inlines that helper before recording loads. The eBPF forms
inline the same helper and bind the source list head to a private circular
head. The compiler checks the selected original `trace_array` layout: 592
bytes, list at zero and name pointer at byte 16. This is a private source
fixture; Linux's caller-held `trace_types_lock` is not modeled as a live lock.

The unchanged generic cut sees the outer list loop first and the nested
string loop second. It spills cross-block values and PHIs, and returns pending
at either source backedge. Resume enters the appropriate source header;
the next node still starts a fresh comparison. The record has 24 full-width
cells (192 bytes), including 18 conservative spill cells. Neither a list
length nor a string length is used to truncate source execution. The second
form makes up to sixteen ordinary calls to that independently checked step.

The 888 fixtures cover 0, 1, 2, 7, 31, 127 and 257 list entries; empty through
4,095-byte query names; bytes 97, 128 and 255; first, middle, last and duplicate
matches; all-NULL and mixed-NULL names; final-byte differences; and names
shorter or longer than the query. Original-sized objects use a placement
permutation rather than allocation order. Every node's unused bytes carry
sentinels. The native controller defines the source's real external head;
the compiled controller constructs equivalent pointer fields in a BPF map.
An independent scan of fixture bytes supplies the first matching object or
NULL. Native also runs the unchanged original separately from its observation
clone. Complete input arrays and the native external head are checked for
mutation in the successful run.

The first attempt builds successfully and runs native only. All 888 original,
clone and model results agree and inputs remain unchanged. Nine traces exceed
the controller's 16,384-event allocation, reaching 16,707 reads, so the native
controller returns 3 and compiled execution is not started. The second attempt
raises diagnostic storage to 32,768 events and the controller's noncompletion
guard to 16,384 entries. It also checks the native external head directly.
These are fixture repairs, not source bounds or verifier-budget changes.
Both attempts' frozen sources and actual outputs remain compressed.

The successful second run admits the step at 244 processed instructions and
19 states, and the sixteen-call group at 304 instructions and 26 states.
Named global successes establish independent checking of the primitive and
group. The limit remains 1,000,000; unsplit rejects for an infinite loop at
instruction 46, after 170 instructions/18 states. The loaded programs have
177/240 BPF slots and 937/1,222 JIT bytes. The cut function and entry use no
BPF stack space; the read helper uses eight bytes. Source helpers are retained,
not replaced by accepting stubs.

Both forms complete all 888 requests, yielding 1,776 original-native/eBPF
comparisons and 2,255,238 matching ordered reads. Single-step execution returns
pending 538,422 times: 30,459 list advances and 507,963 string backedges. The
group returns pending 33,264 times: its last primitive call resumes a list
advance 1,734 times and a string comparison 31,530 times. These group phase
counts describe the final call of each group, not all sixteen internal calls.
At every pending return the trace prefix matches native and the result sentinel
remains untouched. Result/trace/input/read/test-run errors are all zero.
After completion, another entry returns complete without changing state;
invalid phase 99 returns refusal without mutation. Call totals include these
two post-completion controls. The controller's map update/readback transports
the entire diagnostic buffer at every call; this is not a runtime performance
measurement or a recommendation for product re-entry.

One- and eight-byte source loads use a diagnostic nofault helper in the eBPF
forms. The adapter returns the original value and records address, width,
pointer/scalar kind and value. Comparison logs normalize private allocation
addresses; the native external head normalizes to the equivalent offset-zero
map head. Actual source comparisons still see their real addresses. Logging
is comparison transport, not a typed-pointer admission mechanism.

Each guest uses the existing Linux
`7.1.8-00269-gb809cfaaf37b-dirty` #63 image, SHA256
`af0d0727a7a349ad748a572d518170f3f7cd8d576e17fcf53aabe1145a167e39`,
four vCPUs and 1 GiB RAM. The image was built with GCC 13.3.0/binutils 2.42;
selected eBPF is compiled by LLVM 18.1.3 for BPF v3. This is not a pristine
upstream or current WK L1 image. The canonical prepared module, BTF and image
are read in place; only the small derived unit and compressed build/guest
evidence are retained. No whole-image batch runs here.

The current [native-set decision](../../../../../docs/native-set.md) supplies
low-level assembly through original native functions and checked kfunc calls.
Its completed matching-image WK admission result is pending at selection.
The new BusyBox report reads the pre-native cohort; it cannot rank measured
post-native rejections yet. This is compiled system logic and builds no new
KOperation, native registration or product change. Live typed objects,
locking, lifetime and compiled re-entry remain open. A finite fixture match
does not prove general equivalence, and this result supplies no WK gain.
