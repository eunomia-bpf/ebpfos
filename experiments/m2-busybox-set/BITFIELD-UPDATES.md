# Private bitfield updates: independent measurement

M2 reviewed V `f8f01130` and repeated exact-object stock admission on the
canonical four-vCPU KVM guest. This adds **one** configured-image function:
`alps_decode_buttons_v3`. The headline becomes **60/21,462 (0.2796%)**;
31 distinct admitted selections have 58,432 recorded paired cases, zero
differences. These are checked private caller contexts, not arbitrary kernel
entries or a complete subsystem. Neither selected function was BusyBox-traced.

| Selection | Source closure | Fresh canonical admitted bodies | Recorded paired cases | Headline gain |
| --- | --- | --- | ---: | ---: |
| ALPS input/output byte aliases | `alps_decode_buttons_v3` only | driver, fixture, named source body | 4,352 | 1 |
| Private kset construction | `kset_init` only | driver, fixture with source ordinarily inlined | 1,024 | 0 |
| Earlier composed control | both source roots in one fixture | stock load rejected before execution | native 5,120 / BPF 0 | 0 |

## Source and observation audit

M2 rebuilt the archived C++ LLVM/libbpf extractor against the pinned original
linked IR and frozen raw BTF. Selected source bitcode, declarations and source
graphs match the producer bytes for both roots. No source body, signature,
load/store, pointer store or loop was rewritten. The overwritten canonical
ELF is not used to regenerate layouts or repinned.

The unchanged source/body/output join qualifies ALPS. It rejects the kset
root with `measured source root absent from verified program`, even with the
positive inline census supplied. This is an accounting limitation, not a
stock-verifier rejection of the inlined algorithm. The diagnostic ledger
records the constructor without bypassing that join.

M2 built the archived read-only C++ LLVM observation inventory. Final ALPS
source has seven byte loads and six byte stores; the fixture has forty
volatile byte observations. The kset fixture has sixteen volatile byte loads,
ten volatile pointer loads, four original volatile pointer stores and one
volatile 32-bit store. The separate inline-owner pass attributes twelve
non-debug instructions in the verified kset fixture to the source constructor,
with embedded source scopes. Neither count proves translation or complete
inline lineage.

The [numeric report review](bitfield_state_review.py) checks every recorded
return and forty-word state. ALPS initializes a complete 40-byte source-layout
object and supplies either a separate packet or a legal byte view of that
object. Its six source assignments preserve the two low flag bits and every
other object byte. In the 256 alias cases, later packet reads observe earlier
flag updates: final flag bytes 0, 10, 245 and 255 each occur 64 times. Merging
all updates from one initial snapshot differs on **240** cases. This concrete
counterexample explains why a disjointness assumption would change semantics.
All 174,080 recorded ALPS byte observations match the fixture expectations.

Kset uses a complete 96-byte private allocation, initially NULL pointers and
varying integer/padding bytes. Its own source export constructs both lists,
sets refcount one, zeros the lock word and sets the lifecycle low nibble while
preserving the upper nibble and neighboring padding. Four banks cover all
256 prior flag bytes. All 16,384 byte observations and 10,240 pointer-identity
comparisons match. These are actual volatile observations; scalar comparisons
optimized to constants are not substituted as pointer evidence.

The earlier composed native control matches the first 4,096 ALPS and all
1,024 kset states. Its BPF arm failed once at the constructor's first self-link
store: `cannot spill pointers to stack into stack frame of the caller`.
The control belongs to **one fixture program**, not two independently rejected
source roots. The rejected-fixture ledger now contains ten contexts, all
failing at load. Five diagnostic algorithms use four latest selections and
4,096 distinct paired inputs; the shared wait/swait fixture is counted once.

## Execution identities and limits

Source: Linux `2d3e88d9fb7725029ffa85e56a6374b204d77a57`, LLVM 18.1.3;
canonical `/workspaces/canonical/20261006-2d3e88d9f/`.
Fresh admission uses canonical image SHA256
`b068d04e3e74e261e0965cd01ffe4f54b0ce3c3b590388b64130ab5476a0cba3`.
ALPS processes 761 instructions, maximum one state per instruction, seven
total/peak states; kset processes 194 instructions, seven total/peak states.
Both retain the stock 1,000,000 limit. Object SHA256:
ALPS `337b562581554234f51c642feff7b60cd82740141a777cafed392fdbe68349f8`;
kset `b8029b4833b0c40e61087a739f7979efd910a22af5c01dba75cf805706078713`.

The recorded producer native and BPF execution arms ran separately in
four-vCPU KVM with Linux `7.1.8-00303-g48cdc9785170`, test image SHA256
`7ed994436eaea0a6cc4859b5eb10d71cccf3710da2972cf20d7b70f3b094821b`,
recorded verifier source SHA256
`54413fe458bf1b579af78b76415fb27935aab82f41e4c794847dce63da1bb8b1`.
The canonical guest lacks syscall test-run. M2's two new guest runs repeat
admission, not differential execution; paired outputs are the archived V runs.

This adds no generally handled bitfield/write idiom, public constructor,
shared synchronization, device processing, migration or concurrent switching
proof. A layout change must preserve aliases and every retained field under
the existing migration obligations; this bounded storage pilot does not
discharge them. Candidate envelopes and partition measurements are unchanged.
Pipes remains the smallest measured lifecycle envelope, with exact complete
closure unresolved. Complete subsystem admissions and switching tests remain
zero; compiled discovery, drain, reference migration, publication, inverses
and independent handover are still absent.

Raw: `results/m2-bitfield-update-round-20261007.tar.gz` contains the two fresh
canonical logs, exact objects, projection comparisons, numeric reviews,
read-only inventories, unchanged-join diagnostic and refreshed closure joins.
Producer execution archives and reviewed members are recorded there.
See [V's source pilot](../v-verifier/TYPE-CLOSURE-BITFIELD-UPDATES.md).
