# Linker-reserved storage compiler prerequisite, 2026-10-07

The compiler now retains an explicit, zero-filled linker reservation as
ordinary owned LLVM storage and replaces matching source aliases with byte
views of that allocation. In the original RCU source retry,
`__top_init_kernel_stack` becomes the view at byte 16,216 of the source's
16,384-byte reservation. Whole-source dependency selection gets past that
missing symbol and stops at **`init_top_pgt`**, an assembly-defined page-table
object whose initializer is still absent from LLVM.

**The RCU read-side pilot is incomplete.** No Linux function is newly admitted
or executed. The storage compiler fixture passes **2,048 paired four-vCPU
KVM cases**, with zero return or forty-word state differences. Confirmed lane
totals remain **25 accepted/running functions, eight traced, 44,096 paired
cases**. The adjusted-view bound fix is complete; user-memory transfers still
follow the unfinished read-side pilot.

## Compiler behavior and scope

The C++ compiler reads final ELF symbols and the actual linker map. A
location-counter increment supplies an allocation extent; an address-shaped
symbol alone supplies none. The allocation must be inside writable allocated
data, contain no existing ELF object or defined LLVM storage, and have zero
contents or zero-initialized NOBITS semantics. Pending relocations disqualify
it: zero file bytes alone do not establish the loaded initializer. The
compiler allocates source bytes, rather than importing a native runtime
object or its address.

Every selected alias must fit the reservation, including its declared type
and native symbol extent. All aliases share the same allocation. One-past
views retain their offset and supply no readable bytes beyond the allocation.
Alignment padding is not an independent owner. A zero-sized section-start
declaration is not rebound to a smaller unrelated reservation. Ambiguous
reservations or symbols stay unresolved. The rule currently handles declared
alignments through eight bytes; it does not manufacture stronger alignment
from the native address. LLVM verification checks the resulting module.

The geometry comes from the compiler's linker inputs, not a function-name
case, replacement body, native import, verifier modification, budget increase
or post-codegen rewrite. Pointer fields, CPU selection, lifetime and machine
context remain separate compiler obligations. This rule supplies no RCU scope
or current-CPU capability.

## Original Linux retry

The source linker macro reserves the initial stack after its own alignment
statement. The architecture script defines the frame pointer view as the end
minus 168 bytes. The ELF confirms that reservation is zero-filled. The tool
retains only `__top_init_kernel_stack` in this retry. It preserves the original
C definitions, initializers and scheduler-thunk body; the actual failure is:

```text
LLVM ERROR: external storage dependency: init_top_pgt
```

`init_stack` remains an external `[2048 x i64]` declaration with alignment 16,
outside this rule's alignment contract. The all-source direction-flag control
also remains rejected. These failures precede stock admission. No CPU instance,
aligned hardware stack, page-table owner, scheduler execution, RCU lifetime
domain or owner-constructor closure is claimed complete.

Earlier attempts are retained and excluded. The first full-source attempt
stopped on duplicate local ELF names; the corrected compiler keeps those
symbols ambiguous without blocking unrelated allocations. An early rule also
selected alignment padding and a section boundary; the final rule retains
them unresolved. A borrowed LLVM name corrupted the early JSON diagnostic
after its declaration was erased; the report now owns its strings. The
relocation control caught treating ELF's null target section as ordinary
nonallocated debug data; dynamic relocations now disqualify their actual
target region. No failed attempt contributes execution or Linux coverage.

## Verification

The host diagnostic compares original linker-created storage with compiler
output on **10,000 constructor/update/read inputs**, zero differences. Nine
controls retain absent, ambiguous or insufficient reservations, alignment
padding, section-start views, unsupported alignment, nonzero fills, existing
objects and pending relocations. The last two edited ELFs are structural
failed controls and are never executed.

The KVM fixture constructs all sixteen bytes through its own `region_reset`
export, writes through the interior alias with `region_put`, and reads through
both views. It observes every byte before and after the update and the
allocation's extent. Native execution uses the original C and linker script
in a separate guest. The compiled closure retains the constructor, update,
two reads and driver as five loaded bodies; ordinary optimization folds the
pure extent query to the same sixteen-byte result. The whole object passes
the unchanged stock verifier: **331 processed instructions at the 1,000,000
limit**, nineteen total/peak states, five JIT subprograms and 1,555 JIT bytes.
All 2,048 returns and full forty-word states agree. This compiler fixture is
neither a Linux stack nor an RCU implementation.

## Reproduction and raw output

```sh
clang++-18 tools/componentizer/idioms/linker_storage.cpp \
  -o .build/v-linker-storage/lower-verified-fixed \
  $(llvm-config-18 --cxxflags --ldflags --libs core irreader bitwriter \
    object support --system-libs) -std=c++17 -O2
python3 tools/componentizer/idioms/test_linker_storage.py \
  --lower .build/v-linker-storage/lower-verified-fixed \
  --out results/v-linker-storage-20261007/verified-final-unit
python3 experiments/v-verifier/run-linker-storage.py \
  --canonical /workspaces/canonical/20261006-2d3e88d9f \
  --image .build/kernel-x86_64/arch/x86/boot/bzImage \
  --lower .build/v-linker-storage/lower-verified-fixed \
  --abi-plugin .build/v-rcu-ordered-count-machinedeps/abi_debug.so \
  --closure-tool .build/v-assembly-closure/closure-tool \
  --out results/v-linker-storage-kvm-verified-20261007 \
  --build .build/v-linker-storage-kvm-verified
python3 experiments/v-verifier/run-rcu-thunk.py \
  --canonical /workspaces/canonical/20261006-2d3e88d9f \
  --lifter .build/v-rcu-df-final/lift \
  --lifter-sources results/v-rcu-df-20261007/compiler-final \
  --sections-plugin .build/v-rcu-machinedeps/sections.so \
  --closure-tool .build/v-assembly-closure/closure-tool \
  --linker-storage .build/v-linker-storage/lower-verified-fixed \
  --out results/v-rcu-linker-storage-verified-20261007
```

LLVM 18.1.3; source `2d3e88d9fb7725029ffa85e56a6374b204d77a57`;
source IR SHA256 `d391012a6ba403eb27fae7e187634b678f07a3567e3f0176e1e3df291d356fea`.
Execution image SHA256 `7ed994436eaea0a6cc4859b5eb10d71cccf3710da2972cf20d7b70f3b094821b`,
Linux `7.1.8-00303-g48cdc9785170`; verifier source SHA256
`54413fe458bf1b579af78b76415fb27935aab82f41e4c794847dce63da1bb8b1`.
Final compiler SHA256 `f2fe738dc0478012f7c383d784d6515bcc399f8d6cc383bb69fd7854c8d6badf`;
fixture object SHA256 `05c5d624407903e0991990b842e1ac22b3d078174ca21408e909d89d83d776b9`.
Raw directories retain final source/compiler snapshots, exploratory failures,
commands, original and lowered objects, guest output and the full stock log.
The actual prebuilt direction compiler is retained in the source retry's
`frozen-direction-compiler/`; its working-tree headers changed concurrently.
The orchestrator can now copy the supplied prebuilt source directory directly.

Each archive was read back and every payload hash compared with its expanded
directory. `results/v-linker-storage-archive-readback-20261007.json` records
the comparisons, including the excluded exploratory runs. Final evidence:

| Archive under `results/` | Files | SHA256 |
|---|---:|---|
| `v-linker-storage-20261007.tar.gz` | 281 | `e7988bd068453494bed6c13fcfc560474ac4bbcd847740c38348d5746fcba838` |
| `v-linker-storage-kvm-verified-20261007.tar.gz` | 35 | `735a32421723730c8a1c982a8c017b4f98ff4a2dac1462941ee0c0c35150c964` |
| `v-rcu-linker-storage-verified-20261007.tar.gz` | 70 | `3733049f4350f49511a1a25ee839fb188bc8165d4c7ece833fb6820f86a7cc04` |
