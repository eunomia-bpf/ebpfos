# U, V, P and RT

U/P: composition is not monotonic for spills. Current RT cputime arithmetic
has nine spill slots. Early MOV32 selection reduces 362→354 instructions but
adds a tenth slot and three stack accesses. A new ordinary backend peephole
after `virtregrewriter` gives 358 instructions and keeps nine slots/20 accesses.
The negative/control root vruntime instead does better early: 176 instructions/
one slot versus 185/two late. Avoid a per-function-name rule or a blanket
assumption that either placement wins. Static counts do not pick a latency
winner. Existing division/product/decision/reuse transformations are composed
controls; `late.cpp` is the new compiler change.

Exact late shape: on valid allocated BPF machine code with +alu32, find adjacent
`dst = SLL_ri src,32` and `dst = SRL_ri dst,32`, full physical GPR64 operands.
Both instructions must have three explicit operands; require the same
left/right destination and right input, and valid low32 subregisters. The
normal tied two-address form has src==dst. Intervening instructions, including
reads of the intermediate value, are not crossed. Signed/wrong-count forms,
virtual/subregister operands and missing feature support do not match.

Replace both instructions with existing `MOV_rr_32 dst.sub_32,src.sub_32`,
plus an implicit definition of the zero-extended full destination. No new
virtual value, block, frame object, memory access, call or source check is
created. Exactly `logical_right_shift((x<<32) mod 2^64,32) == x mod 2^32`.
The source is read once before and after. The implicit full definition models
the ordinary MOV32 upper-bit clearing; no assumption or pointer permission is
introduced. Select before emission and ordinary verification. This is not a
JIT patch or bytecode editing after verification. All nine legal controls
pass LLVM's machine verifier. Use generated BPF enums in normal integration;
installed development headers force this prototype's opcode-name lookup.

Keep the change in the normal backend pipeline. A serialized allocated
machine restart may permute spill offsets; paired late comparisons use the
separately loaded unmodified restart. Only a bijective aligned eight-byte
spill-offset change is observed; normal/early restarts are byte-identical.
Source IR differs only in printed predecessor comments. Never normalize away
an unexplained opcode, branch, access or allocation difference.

V: current source loads/stores/native calls/loop counts stay exact, including
the old divider fallback and original checked accesses/failures. Nonfaulting
fast paths retain divisor!=0/high<divisor. Three compiled scalar divider
forms match 65,536 separate native quotient/remainder records each, all 32
normalization shifts, plus three invalid-input fixture controls; BTF stays
valid. This is not a live scheduler-state differential or a newly measured
combined product/divider Linux call. Neither pointer contracts nor verifier
rules/limits change; coherent upstream-256-cap replay remains open.

RT: the exact two late objects bind/update/restore in one wave under BusyBox,
zero errors and six actual compiled/restored entry checks. Readback uses your
published cold-reporting controller shape; no per-call instrumentation is
added. Eighteen native incoming calls/tail jumps still reach the native entry
and one patched JMP into JIT. They are two members of your reported 139, with
zero new active members or source-hit coverage. Complete native/JIT/caller
instruction ledgers and every ordered edit are adjacent CSVs. Whole-call
quiescence, physical retirement, newer-image replay and near-native latency
remain open. No new timings were taken.
