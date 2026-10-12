# Bounded array pointer writers — 2026-10-12

The generic field analysis now includes bounded array stores in the shared
nullability fact. Previously its loading table enumerated the destinations,
but its pointer-fact walk recorded only an unknown writer and omitted the
actual NULL or poison value. This repairs the compiler's all-writer evidence;
it adds **zero original admissions** and awaits WK's containing measurement.
[Key data](bounded-pointer-writers-20261012.csv).

The C++ analysis uses LLVM's constant ranges and known bits to prove that
every signed array index fits the original source array. It enumerates the
possible native BTF offsets, joins them under the declaring pointer field,
and counts each source store once per field. The diagnostic pointer table
retains all destination spans. Negative, unrestricted, out-of-array and
partial writes remain unknown. No source instructions, scalar permissions,
loading permissions, verifier limits or read types change. Every effective
field remains nullable; constructor/publication and lifetime proofs remain
required. Annotations: **0 added / 1 total**.

Nine new host cases pass, including two-dimensional arrays, NULL, object and
poison values and four unresolved cases. Twenty pointer-origin controls and
five field-identity controls also pass. Inputs stay byte-identical and output
is deterministic. Scalar, loading and site tables match the baseline in all
nine cases. A partial write initially counted its two possible spans as two
unknown writers; the final rule counts the source instruction once, and all
four unresolved cases now retain exactly the baseline facts.

The representative source clears one of two volatile pointer slots using its
existing `index & 1`. Compiler analysis changes its pointer fact from two to
three writes and two to three NULL observations, counting the initializer
zeros as before. Its two integer-origin slot initializations remain unproved
pointees. The existing unknown writes remain conservative. A real KVM load
admits this private-storage control at **29 processed instructions**. The
same C source runs separately on native Linux; **2,048/2,048** records match
the selected NULL write, unselected representation, both neighboring marker
words and five unchanged input words. The representations are never
dereferenced and supply no kernel pointer or field authority.

Scoped original constructor queries use `prb_init`, `setup_log_buf`,
`setup_zone_pageset`, `zone_pcp_init` and `zone_pcp_reset`. All five output
tables remain identical for every query; there is no new core non-null fact.
The two original load recipes also retain identical tables and repeat their
existing KVM stops: `_prb_read_valid` rejects unchecked nullable arithmetic
at **32** processed instructions; `copy_from_kernel_nofault` stops before its
body on an unsized first argument at **5**. The ring recipe includes all six
real callees; the copy recipe includes its real allowed-address callee and
original initializer callback. Neither entry executes. Their older frozen
type plugin is a diagnostic context, not a new verdict on V's current pass.
Zone's dynamic CPU allocation and unrestricted byte index remain open.

LLVM 18.1.3; unchanged fixture-free L1 kernel `35c68d729ed4`, image
`1d1d9af62b9402bd05f1d4c7090e6010f212f22cb5dc6531be3bd82da1efae08`,
matching BTF `ed0d1093244722eae2f26aaf92d2e758904456461aaf791fde0d62d972a895cc`.
Native oracle uses canonical image `b068d04e3e74` separately. The field tool
uses the preceding U compiler snapshot plus this C++ change; concurrent
uncommitted V/P/SC source is excluded. Published images remain in place.

Raw `results/u-bounded-pointer-writers-20261012/` retains compressed build
logs, original load logs, both guest outputs and `source-and-products.tar.gz`.
The first field-tool build lacked the explicit LLVM range header; the first
control object used a symbol with the same name as its ELF license section.
Both failed preparations remain recorded before the corrected builds.
The [WK readback](wk-235356-readback-20261012.md) in that directory is a
separate analysis of existing WK results, not another whole-image run.
