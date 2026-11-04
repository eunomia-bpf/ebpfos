# XArray load returning-step result

The reported run is `results/proto-xas-load-verified-steps-20261012-02/`.
Both separate native and stock-JIT KVM controllers return zero. Raw retains
frozen sources and relative C++ dependencies, selected/generated IR and objects,
verifier logs, stack sizes, native observations, commands and full guest output.
LLVM/Clang 18.1.3, BPF v3, QEMU 8.2.2, KVM/four CPUs/1 GiB. Both guests use
existing diagnostic Linux 7.1.8 `b809cfaaf37b-dirty` #63, GCC 13.3.0, built
October 3. This is its stock verifier, not WK's current L1 context. Commands
record the actual image hash. The native original is compiled from the selected
Linux IR and executes in userspace inside its separate Linux guest; it is not
a call to the guest kernel's exported `xas_load`.

The parser's [priority CSV](../integer-parser-verified-steps/priority.csv)
ranks this function seventh, reaching 12,269 compiled callers in WK `175901`'s
recorded graph. Counts overlap and contain other blockers. Existing XArray
READMEs measure `xas_find_marked` and public-cursor versus local-state behavior;
they neither transform this function nor execute its BPF form. This prototype
extracts only `xas_load` and its real `xas_start` helper from WK `235356`'s
prepared module. The helper is inlined for the cut and observation clone;
the original native function retains its real source call. There is no
supplied native provider, full-image run or product change.

The selected IR has one node-descent loop and no sibling-resolution loop.
Its source debug paths identify the canonical de109 build; that retained
`kernel.config` has no `CONFIG_XARRAY_MULTI` definition. The emitted
`xas_start` reloads a positioned slot directly. Source configuration is thus
distinct from the diagnostic guest build, whose config enables multi-index
support. Raw `source-config.gz` and `guest-build-config.gz` retain those
readbacks. These standalone comparisons use the extracted function for both
native and BPF execution, and claim no sibling or multi-index handling.

The real start helper distinguishes a valid positioned cursor, a cursor error,
and a fresh/bounds cursor. It reloads the current slot or root, checks range,
sets bounds on an out-of-range input, or clears the node for a valid root
start. The loop checks whether the entry is a node, compares the requested
shift, loads the indexed child, writes the actual node and offset into the
cursor, and either exits at shift zero or repeats. It can return NULL, a data
pointer, an encoded value, an internal entry or a tagged node above the requested
range. Those returned bits and the entire final cursor are compared.

The C++ transformation reuses the parser's LLVM loop/dominance cut. Eighteen
full-width spill slots and six adapter slots use 192 bytes; the seven-word
source cursor follows them, making 31 slots/248 bytes. During construction,
constant cursor-relative addresses remain constant operands rather than spill
values. After the cut determines its extent, each cursor access derives its
address from the typed record argument. The actual BTF extent is 248, not the
larger 1,024-byte diagnostic reserve. The complete map is 13,600 bytes including
the input and trace arrays. No arbitrary source pointer type is inferred from
the record. Cursor writes remain actual byte/eight-byte stores through the
checked record, with logging after each access. Tree reads use the diagnostic
nofault reader; cursor reads do not.

Phase zero runs the source prelude, phase one resumes its real loop header,
and phase two is complete. The cut saves loop PHIs and cross-block values on
their original edges before returning pending. Source exits retain the full
returned address. No caller depth guard, loop count or early source answer is
inserted. The sixteen-call group stops on completion and independently calls
the same primitive; all tested paths finish within its first source entry.
Userspace test-run calls supply re-entry, not a compiled runtime dispatcher.

| Calls per entry | Loaded slots / JIT bytes | Processed / states | Pending returns | Test-run calls | Source events |
|---:|---:|---:|---:|---:|---:|
| 1 | 300 / 1,618 | 439 / 34 | 1,780 | 5,614 | 19,283 |
| 16 | 363 / 1,903 | 497 / 40 | 0 | 3,834 | 19,283 |

Unsplit returns -EINVAL with `infinite loop detected at insn 165`, 159
processed instructions and fourteen states. Its adapter includes the 56-byte
cursor within 104 bytes and retains the source loop. Failed-load translated/JIT
sizes are unavailable; CSV zeros mean missing measurements. Both accepted
loads name `load_step` as independently safe against nullable memory of extent
248. The sixteen-call group also verifies independently as `parser_group_16`,
as do the read and event helpers. Every processed-instruction limit remains
1,000,000. Counts include entry/logging/group work. Step, group and entry use
zero stack bytes; the reader uses eight. No code-size count establishes speed.

There are 1,278 inputs. The 1,125 main cases cross depths 1/3/11, five leaf
kinds (pointer, NULL, retry 1026, zero 1030, encoded value 247), three requested
shifts (0/6/61), five indices (0/1/63/64/UINT64_MAX), and five starting modes
(restart, bounds, positioned root, positioned leaf, encoded ENOMEM). Forty-five
additional cases use a valid NULL node at index zero. Another 108 use empty,
direct-pointer and encoded-value roots across three shifts, three indices and
four cursor modes. These are aligned, private byte-layout tables with a
16-byte root and 576-byte nodes, not Linux insertion/erase constructions.
All backing storage stays allocated and unchanged; there is no staged writer.
Some cursor/index combinations are deliberately supplied without a Linux
construction invariant, including valid NULL nodes with nonzero indices in
direct-root controls. They test the emitted function's defined mapped accesses;
they do not establish that Linux callers construct those states.

For every input, the native guest runs the uninstrumented original, resets the
fixture, then runs an observation clone of that source. They match returned
bits and all 56 cursor bytes. The clone records all source accesses, including
cursor reads/writes, and clears inherited function attributes because logging
has effects. Native full input bytes remain unchanged. Its saved oracle is
transferred to the separate BPF guest before execution. Event addresses use
input offsets or cursor offsets in a separate range starting at 65,536;
pointer values normalize allocation offsets plus 4,096, preserving NULL,
tags and literal internal/error entries. Cursor normalization applies only to
known pointer fields, leaving the packed shift/sibling/offset/padding bytes
intact. Both real byte stores and untouched padding are checked.
There are 97 distinct native cases returning NULL with an allocated node
cursor, 97 returning retry, 97 returning zero, 112 returning an encoded value,
and 370 returning a tagged node. These are separate source outcomes rather
than pending statuses.

Each compiled form matches 19,283 events: 7,741 tree reads, 7,108 cursor reads
and 4,434 cursor writes. All 2,556 results, full cursors, exact event sequences
and input tables match native, with all eight error columns zero. The largest
case has 83 events. One-call entries make 1,780 pending returns, with at most
13 total entries including completion and two phase controls; the sixteen-call
form makes none. Totals exclude one setup entry per accepted load. The trace
capacity protects diagnostics and does not cap source work; the controller's
8,192-entry limit detects an incomplete test rather than returning a truncated
Linux answer. Completed/invalid phase controls produce no further source effects.

`results/proto-xas-load-verified-steps-20261012-01/` stops at host compilation:
one C++ `auto` declaration incorrectly mixes `IntegerType` and `Type` pointers.
It emits no object and runs no guest. Giving that declaration the common
explicit `Type *` repairs construction in the reported attempt. Host logs
also retain the shared parser driver's renamed unused-function warning and
mixed x86/BPF target-layout warning before the pass selects BPF. The unused
driver is never called. Canonical IR/BTF and images are read in place.

This finite execution establishes neither arbitrary tree/cursor construction,
typed-node lifetime/write authority, RCU/IRQ/preempt context across re-entry,
concurrent updates, multi-index semantics, compiled dispatcher admission,
timing, whole-image gain nor kernel boot. Cursor storage, retained loop values
and verifier admission are concrete here; those broader obligations remain.
