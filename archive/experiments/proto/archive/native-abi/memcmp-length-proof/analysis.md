# A caller extent bounds both memcmp loops

The unchanged 51-slot `memcmp` body admits in static caller context through
the tested 0–4,096 length range. Ordinary LLVM induction cleanup offers no
emitted-code or proof-work benefit. Independently verified globals lose the
diagnostic caller range and hit the stock pending-jump limit instead.
This selected-function result is feedback for generic compiler work, not
an all-caller contract or WK admission gain.

## Real input and source shape

The saved WK row is prepared ID 20759, `memcmp`, 51 own-body slots and 83
loaded slots. The historical row reports `The sequence of 8193 jumps is too
complex.`, with errno 28, an eight-MiB log-capacity limitation and own-body
`not_checked`. It must not be promoted to a historical named root rejection.
[wk.csv](wk.csv) preserves both source/load messages and that limitation.
It comes from `results/wk-20261011T002309Z/per-function.jsonl.gz`, with cached
verdict origin `results/wk-20261010T201109Z`. This prototype runs no WK batch.

The input unit is recovered from its selected compilation cache record
`3286d5c2466b9e5ac536f994d72fb5c77b718c292bab0ce9e988315f64983dff`.
The saved driver from the earlier bitmap prototype adds the same stock
`syscall` load entry using canonical BTF in place. Its scalar-tail ABI passes
length in argument one and two encoded buffer addresses in a 16-byte tail
object in argument two. Two original read functions implement unaligned
64-bit and byte reads and retain their `arg:untrusted` BTF annotations.
This is the existing WK diagnostic read/entry contract, not a new typed
kernel-object interface or an object-lifetime proof.

Linux `lib/string.c:673` first compares eight-byte words while count is at
least eight. Equal words advance both pointers and subtract eight. A word
mismatch leaves count and pointers at that word and enters the byte loop.
The byte loop returns the signed difference of the first unequal unsigned
bytes, or zero when count expires. The two loops therefore use contents to
select exits and a numeric remaining count to bound work. A mismatching word
does not give this diagnostic verifier a relation between the separately
loaded word and byte values. The experiment retains the complete fallback;
it does not assume it can be capped at eight bytes or return equality early.

## Experimental changes

[shape.cpp](shape.cpp) changes only the root's linkage/debug ownership and
the load entry's length operand. A bounded entry applies unsigned remainder
by `max_length + 1`, producing the inclusive range zero through that maximum.
This is a synthetic caller premise, not a mask installed in arbitrary Linux
or a proof about all its actual call sites.

The static mode clones immutable DISubprogram metadata with local-to-unit
linkage and remaps retained source scopes. It does not drop source debug/BTF
information. [btf.csv](btf.csv) retains all emitted FUNC records. The two global
controls contain named independent root checks; neither succeeds. The seven
static admissions have no independent `memcmp` success, while reachable
read helpers retain independent global checks.

Two static controls additionally run
`function(loop-simplify,lcssa,loop(indvars)),verify`, at maxima 512 and 4,096.
The cleanup inserts loop preheaders and exit PHIs but yields the same BPF
root bytes. Every one of the ten roots has exactly the same emitted 51-slot
body and zero BPF stack. [shape.csv](shape.csv) records the pre-cleanup
88-instruction IR count, including debug instructions; it is not a post-pass
IR size report. Every module passes LLVM verification before code generation.

## Completed stock measurements

The final guest runs all ten objects sequentially. [admission.csv](admission.csv)
retains syscall results, loaded counts, full proof statistics, named root
check/success flags, code equality and raw paths.

| Root linkage / caller length | Shape | Processed | Total / peak states | Result |
|---|---|---:|---:|---|
| global / unrestricted | original | 155,827 | 1,653 / 1,653 | 8,193-jump rejection |
| global / 0–64 | original | 155,828 | 1,653 / 1,653 | 8,193-jump rejection |
| static / unrestricted | original | 155,818 | 1,653 / 1,653 | 8,193-jump rejection |
| static / 0–7 | original | 185 | 10 / 10 | admitted |
| static / 0–8 | original | 416 | 20 / 20 | admitted |
| static / 0–64 | original | 2,918 | 81 / 41 | admitted |
| static / 0–512 | original | 25,430 | 597 / 52 | admitted |
| static / 0–4,096 | original | 205,526 | 4,718 / 141 | admitted |
| static / 0–512 | cleanup | 25,430 | 597 / 52 | admitted |
| static / 0–4,096 | cleanup | 205,526 | 4,718 / 141 | admitted |

The three rejects reach the pending-jump limit before the million-instruction
budget. Their complete 44.7–51.9 MB logs fit the 256 MiB diagnostic buffer,
so their syscall result is E2BIG (-7), not the historical ENOSPC (-28).
Increasing diagnostic storage did not raise a verifier budget. The two
global logs identify the rejected root as `__wk_btf_6d656d636d70`.

A range ending at seven cannot enter the word scan. Stock eliminates its
unreachable word path/read helper: the successful translated program has
39 slots and two global functions. Starting at eight makes the word path
reachable: the other successful translated programs have 81 slots and three
globals. The compiler-emitted root remains 51 slots in all cases. The loader's
`load_instructions` uses successful translated program size on admission
and its assembled program count on failure, so it is not a uniform measure
of compiler output. No JIT or performance comparison is made.

At 4,096, admitted proof work exceeds the unrestricted rejecting control's
processed count. Total explored states and maximum pending paths are different
quantities; a processed count alone does not predict admission. Work rises
across the tested finite lengths, but this grid establishes neither a maximum
admissible length nor a general scaling formula. No larger extent is tested.
The successful rows' errno 22 is stale; rc 0 establishes admission.

## Interruptions and recovery

Exactly three KVM guests start, all on the same canonical image and object
bytes. The first attached runner disappears after uname, with no result bundle.
The second disappears during compressed/base64 transport, again with no
closing marker or live runner/QEMU afterward. Termination causes and any
connection to the intervening continuation messages are unobserved; no OOM
or deadline diagnosis is claimed.

The second serial prefix contains `PROTO_RESULTS_BEGIN`, emitted only after
the ten loader commands return. A partial gzip/tar decode recovers exactly
one complete member, object 9's JSON load result: rc 0, 81 translated slots,
three globals. Its verifier statistics are unavailable in that recovered
prefix. [partial.csv](partial.csv) reports it separately; it is not used for
the final proof-work curve. [attempts.csv](attempts.csv) distinguishes returned
loader commands, recovered JSONs and complete JSON/log triplets.

The recovery uses [resume.py](resume.py) on the already compiled objects.
It launches with `start_new_session=True`, detached stdin and file-backed
output. PID 2816097 is observed with PPID 1 and its own session; it subsequently
returns a complete ten-triplet result bundle and compressed scratch archive.
This supplies completed recovery evidence, not a general guarantee across
future supervisor/user boundaries or a diagnosis of the earlier losses.
There are ten complete final load controls, three rejections and seven
admissions. Earlier attempts remain separate and no BPF entry executes.

## Identity, raw paths and scope

[guests.csv](guests.csv) records actual uname for each guest: Linux `7.1.8 #10
SMP PREEMPT`, built October 6 at 18:08:32 UTC; four vCPUs, 4 GiB and KVM.
Clang/LLVM is Ubuntu 18.1.3, BPF v3. The loader links canonical
`libbpf-current-cc0b.a` and uses a 256 MiB level-2 log buffer. The canonical
image/BTF are read in place. No full IR, BTF or image is copied.

Raw root: `results/proto-memcmp-length-proof-20261011/`:

- `loads/{0..9}.{json,verifier,libbpf}.gz` and
  `stock-final-guest-output.tar.gz`: final completed loads and complete logs.
- `stock-final-serial.log.gz`, guest commands, `completion.json.gz` and
  detached-runner output: completed transport and setup.
- `interrupted-stock-serial.log.gz`, `interrupted-second-serial.log.gz`,
  attempt records and `interrupted-second-members/9.json.gz`: partial attempts.
- `{0..9}.{bc,ll,o}.gz`, BTF extracts, module/build/disassembly/stack logs,
  selected input/cache/WK records, driver and source snapshots: compilation.
- `work.tar.gz`: compressed copies of this experiment's selected units,
  tools, objects, small initramfs contents and all three guest serial files.
  It contains no copied canonical image, BTF or whole module.

All raw remains compressed. Its analysis and seven small CSVs must be pushed
before own scratch is retired. There is no native oracle, BPF entry execution,
buffer-lifetime proof, re-entry runtime, production change or WK gain here.
The conclusion is that these real word and byte loop shapes already admit
under finite caller facts. A separately verified global or split function
must still express and establish those facts without inventing a source cap.
