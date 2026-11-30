# Extracting a buffer extent from LLVM IR

This experiment asks whether a byte-capacity assertion for a generated
state binding can come from a compiled call site instead of a hand-entered
number. `extract.cpp` reads LLVM 19 IR, finds one named initializer call,
accepts a constant or bounded call-site range for byte size and element
size, and traces its buffer argument to a specified offset in the `state`
map lookup result. The call
name, map name and expected offset are inputs, not inferred ownership.
The expected offset comes from the descriptor-binding plan generated from
DWARF. The extractor emits a byte upper bound as JSON; the
runner passes that value to the existing experimental array-length check.

```sh
sh archive/experiments/kfifo-ir-capacity/run.sh \
  results/kfifo-binding-x86-v5-wide3-20261002 \
  results/kfifo-binding-x86-v6-wide-short-20261002 \
  results/kfifo-ir-capacity-<run>
sh archive/experiments/kfifo-ir-capacity/run-dynamic-kvm.sh \
  .build/kernel-x86_64 \
  results/kfifo-lifecycle-persistent16migraterename-20261003 \
  results/kfifo-binding-x86-v5-wide3-20261002 \
  results/kfifo-ir-capacity-dynamic-kvm-<run>
sh archive/experiments/kfifo-ir-capacity/run-dynamic-kvm.sh \
  .build/kernel-x86_64 \
  results/kfifo-lifecycle-persistent16migraterename-20261003 \
  results/kfifo-binding-x86-v5-wide3-20261002 \
  results/kfifo-ir-capacity-dynamic-generated-<run> generated
sh archive/experiments/kfifo-ir-capacity/run-dynamic-lifecycle-kvm.sh \
  .build/kernel-x86_64 \
  results/kfifo-lifecycle-persistent16migraterename-20261003 \
  results/kfifo-binding-x86-v5-wide3-20261002 \
  results/kfifo-ir-capacity-dynamic-lifecycle-<run>
sh archive/experiments/kfifo-ir-capacity/run-dynamic-lifecycle-kvm.sh \
  .build/kernel-x86_64 \
  results/kfifo-lifecycle-persistent16migraterename-20261003 \
  results/kfifo-binding-x86-v5-wide3-20261002 \
  results/kfifo-ir-capacity-dynamic-layout-v2-<run> v2
sh archive/experiments/kfifo-ir-capacity/run-dynamic-migrate-kvm.sh \
  .build/kernel-x86_64 \
  results/kfifo-ir-capacity-dynamic-full-wrap-20261002 \
  results/kfifo-ir-capacity-dynamic-migrate-<run> correct
sh archive/experiments/kfifo-ir-capacity/run-dynamic-migrate-kvm.sh \
  .build/kernel-x86_64 \
  results/kfifo-ir-capacity-dynamic-full-wrap-20261002 \
  results/kfifo-ir-capacity-dynamic-migrate-swap-<run> swap
sh archive/experiments/kfifo-ir-capacity/run-dynamic-migrate-kvm.sh \
  .build/kernel-x86_64 \
  results/kfifo-ir-capacity-dynamic-full-wrap-20261002 \
  results/kfifo-ir-capacity-layout-migrate-<run> layout \
  results/kfifo-ir-capacity-dynamic-layout-v2-20261002
sh archive/experiments/kfifo-ir-capacity/run-variable-esize.sh \
  results/kfifo-binding-x86-v5-wide3-20261002 \
  results/kfifo-ir-capacity-variable-esize-<run>
sh archive/experiments/kfifo-ir-capacity/run-variable-esize-kvm.sh \
  .build/kernel-x86_64 \
  results/kfifo-lifecycle-persistent16migraterename-20261003 \
  results/kfifo-binding-x86-v5-wide3-20261002 \
  results/kfifo-ir-capacity-variable-esize-kvm-<run>
sh archive/experiments/kfifo-ir-capacity/run-variable-esize-kvm.sh \
  .build/kernel-x86_64 \
  results/kfifo-lifecycle-persistent16migraterename-20261003 \
  results/kfifo-binding-x86-v5-wide3-20261002 \
  results/kfifo-ir-capacity-variable-esize-init-<run> init
sh archive/experiments/kfifo-ir-capacity/run-variable-esize-kvm.sh \
  .build/kernel-x86_64 \
  results/kfifo-lifecycle-persistent16migraterename-20261003 \
  results/kfifo-binding-x86-v5-wide3-20261002 \
  results/kfifo-ir-capacity-variable-esize-init-in-<run> init_in
sh archive/experiments/kfifo-ir-capacity/run-variable-esize-kvm.sh \
  .build/kernel-x86_64 \
  results/kfifo-lifecycle-persistent16migraterename-20261003 \
  results/kfifo-binding-x86-v5-wide3-20261002 \
  results/kfifo-ir-capacity-variable-esize-init-out-<run> init_out
sh archive/experiments/kfifo-ir-capacity/run-variable-esize-kvm.sh \
  .build/kernel-x86_64 \
  results/kfifo-lifecycle-persistent16migraterename-20261003 \
  results/kfifo-binding-x86-v5-wide3-20261002 \
  results/kfifo-ir-capacity-variable-esize-specialized-<run> specialized
```

`results/kfifo-ir-capacity-range-20261002/` records LLVM 19.1.1 tool output,
the two extracted JSON records, generated binding output, negative-control
errors and hashes. Both wrappers yield 32 declared bytes, two-byte
elements and map-value offset 20. Binding that extracted requirement to
the 32-byte array succeeds; binding it to the 16-byte array fails before
code generation with `required 32 bytes, found 16`. A deliberately wrong
state offset 36 is rejected by IR pointer tracing.

The separate `dynamic_probe.bpf.c` supplies a runtime size constrained by
the entry to either 16 or 32 bytes. LLVM `LazyValueInfo` finds a 32-byte
unsigned upper bound at the initializer call, and that bound passes the
32-byte DWARF array check. Compiling the same fixture without the entry
constraint produces an unbounded range that the extractor rejects.

The dynamic fixture also ran in four-vCPU KVM at
`results/kfifo-ir-capacity-dynamic-kvm-20261002/`. The wrapper linked the
unchanged-C-derived `__kfifo_init` method after the recorded bit-scan
lowering. The stock verifier admitted it. Calls with 16 and 32 byte
requests returned masks 7 and 15 for two-byte elements, and two direct
map lookups checked those masks, zero counters and element size. The
bounded LLVM upper bound (32 bytes) passed the DWARF array check before
code generation. The wrapper writes scalar state by hand; the generated
binding header is diagnostic here and is not used by the executing BPF
program. This demonstrates dynamic initializer execution with a map-backed
buffer, not automatic stateful takeover.

`results/kfifo-ir-capacity-dynamic-generated-20261002/` runs the same
two sizes with scalar writeback from the DWARF-generated binding header.
The execution wrapper's IR is analyzed again after header insertion; its
32-byte upper bound matches the analysis wrapper. The source-derived
initializer passed the stock verifier and both KVM map checks again.
The manual control also passed at
`results/kfifo-ir-capacity-dynamic-manual-regression-20261002/`.
In that run the wrapper still selects `value->data` explicitly for
initialization; it covers generated scalar writeback, not automatic pointer
ownership or complete-object takeover.

`results/kfifo-ir-capacity-dynamic-pointer-20261002/` then used the
generated `fifo_bind_from_state` helper before initialization and passed
its reconstructed `fifo.data` to the original method. The execution IR's
buffer pointer still traced to map offset 20, and the same two KVM calls
and map checks passed. The relation `data→data` remains an explicit input
to generation; this positive run cannot prove that relation automatically.

`results/kfifo-ir-capacity-dynamic-lifecycle-20261002/` extends the
generated binding to the original `__kfifo_in` and `__kfifo_out` method
closures. One persistent map value is initialized at 16 bytes, written
and read, then reinitialized at 32 bytes and written and read again.
The four-vCPU guest loaded the stock-verifier program and passed six
cross-call operations with six direct map checks of masks, counters and
two-byte data. The bound extracted from both the analysis and execution
wrapper IR is 32 bytes. That six-call run is a small dynamic stateful
lifecycle; it does not test full or wrapped queues, concurrent calls,
live handoff or automatic discovery of the pointer and field meanings.

`results/kfifo-ir-capacity-dynamic-full-wrap-20261002/` extends the same
program's guest sequence to fill and drain both capacities. Each capacity
also checks a rejected write when full, a zero-count read when empty, and
a write/read at the wrapped ring index. The stock-verifier program passed
58 calls and 58 direct map checks in four-vCPU KVM, including all two-byte
payloads and counters. The source methods and generated bindings are the
same as in the six-call run; this remains a single map value with no live
handoff or concurrent caller test.

The same generated BPF object was then exercised through fresh maps and
program loads. For each 16- and 32-byte capacity, the guest filled the
queue, read some elements, wrote new elements across the ring boundary,
and left a full logical queue pending. A DWARF-generated field-copy plan
moved the pointer-free map value to a fresh map; after the old program
closed, the new load drained every pending two-byte element in order.
`results/kfifo-ir-capacity-dynamic-migrate-control-20261002/` records
three loads, two sequential migrations, 68 calls and 38 map lookups in
four-vCPU KVM. The plan is same-layout and copies all eight fields; the
ephemeral pointer is reconstructed on each call. This tests quiesced
state continuity, not a live concurrent cutover or layout conversion.

An explicit but wrong `produced↔consumed` migration mapping has the same
field shapes. It generated a plan and reached the new program, but its
first pending read returned `-3` instead of one element in
`results/kfifo-ir-capacity-dynamic-migrate-swap-20261002/`. The correct
plan passed again after this negative control. The field relation still
needs a semantic oracle; layout compatibility alone cannot certify it.

A replacement layout adds a leading `epoch` field, moving all existing
fields by four bytes and changing the map value from 116 to 120 bytes.
`results/kfifo-ir-capacity-dynamic-layout-v2-20261002/` independently
passed the same 58-call KVM sequence using a newly generated descriptor
binding for its moved offsets. The DWARF migration generator produced an
old-to-new plan with eight field copies and `epoch=2` initialization in
`results/kfifo-ir-capacity-layout-plan-20261002/`. The standalone v2 run
does not by itself test migration of live state.

The old-to-new plan was then exercised with a pending wrapped queue at
32-byte capacity. `results/kfifo-ir-capacity-layout-migrate-20261002/`
records two verifier-loaded programs, one generated migration, 44 calls
and 24 map lookups; the replacement drained all sixteen pending elements
in order. Its map value is 120 bytes and its generated descriptor binding
uses the moved offsets. An old-to-new plan with the same field shapes but
swapped `produced/consumed` reached the replacement program and failed its
first read in `results/kfifo-ir-capacity-layout-migrate-swap-20261002/`.
The original same-layout route passed again at
`results/kfifo-ir-capacity-samelayout-postv2-20261002/`. The experiment
uses sequential quiescence and a pointer-free copied value; it does not
establish concurrent cutover, rollback or automatic semantic mapping.

`variable_esize_probe.bpf.c` allows both byte sizes (16, 32) and both
element widths (1, 2). The host-only run in
`results/kfifo-ir-capacity-variable-esize-run-20261002/` found a 32-byte
upper bound and a two-byte element-width upper bound at the original-C
initializer call. The generated binding accepts `data[32]`; the same
bound is extracted from the wrapper after header insertion. Removing the
element-width guard makes the analysis reject an unbounded or zero width.
The earlier constant-width analyzer had rejected the bounded fixture, so
this step widens the static subset. That host-only step did not establish
verifier loading or KVM execution for a variable-width lifecycle.

The three-method variable-width object did reach KVM at
`results/kfifo-ir-capacity-variable-esize-kvm-20261002/`, but the stock
verifier rejected its first variable-width write into the map value:
`R5 unbounded memory access` after 249 processed instructions. No method
call executed. The BPF object, final IR, verifier log and source-derived
method closure remain in that result directory. Static capacity bounds at
the initializer call did not establish a verifier-visible bound for the
later `in/out` copy offset. The same rejection was reproduced by the
current harness at `results/kfifo-ir-capacity-variable-esize-control-20261002/`.

The `init` control keeps the same map layout, runtime `size/esize` guards,
generated binding and source-derived `__kfifo_init`, while excluding the
`in/out` paths. The stock verifier admitted it, and all four combinations
passed four KVM calls and four direct map checks at
`results/kfifo-ir-capacity-variable-esize-init-20261002/`. Restoring the
three-method closure reproduced the unbounded write rejection at
`results/kfifo-ir-capacity-variable-esize-all-postinit-20261002/`.
The two copy methods were then loaded separately with init. Both failed
before execution: `init+in` reported `R5 unbounded memory access` after
264 processed instructions in
`results/kfifo-ir-capacity-variable-esize-init-in-20261002/`, and
`init+out` reported `R6 unbounded memory access` after 243 instructions
in `results/kfifo-ir-capacity-variable-esize-init-out-20261002/`.
Thus each variable-width copy path independently exceeds the verifier's
available offset bound in this exact build. No verifier budget or bytecode
was changed.

An experiment-only finite branch split the already validated widths into
separate `esize=1` and `esize=2` source-method calls. It preserves the
valid-input behavior and uses ordinary LLVM lowering, but the stock
verifier still rejected the resulting program at a map write:
`R7 unbounded memory access` after 279 instructions in
`results/kfifo-ir-capacity-variable-esize-specialized-20261002/`.
Its BPF ELF grew from 263,088 to 265,448 bytes; neither run reached the
complexity limit. Specializing the call alone did not supply a bound on
the persistent ring offset in this compilation shape.

The source-derived methods in these two wrappers were separately executed
in four-vCPU KVM: the full target passed 19 calls and 13 map checks in
`results/kfifo-binding-x86-v5-wide3-20261002/`; the short target loaded
through the stock verifier but its ninth two-byte write changed an adjacent
guard byte in `results/kfifo-binding-x86-v6-wide-short-20261002/`. The IR
extractor itself is a host-side analysis, not a guest execution.

The experiment does not prove that the callee respects its size argument.
Its API contract must say that argument is an upper bound in bytes; the
original `__kfifo_init` source is the semantic oracle here. Unbounded
size, multiple matching calls, unexpected pointer provenance and unknown
element width fail closed. This small call-site analysis is evidence that
the byte bound can be transported through IR and DWARF for this case, not
an automatic ownership or whole-kernel componentizer.
