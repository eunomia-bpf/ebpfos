# Generated `/dev/zero` large-read boundary, 2026-10-02

The char KVM oracle now accepts a configurable large-read size and checks a
native read on the held `/dev/zero` FD before the component epoch. It checks
the same size during the generated provider's live takeover. The provider is
built from unchanged `drivers/char/mem.c`; all loads below used the stock
verifier on Linux `7.1.8-00216-g4f7c21d9b5fb`.

At 65,536 bytes, the previous generated package returned 16,384 while the
native path returned 65,536. The generic `clear_user` lowering allowed only
four page-sized effect calls, despite the file wrapper's existing 65,536-byte
input cap. Raising that lowering budget to 16 page quanta fixed the mismatch:
the rebuilt package returned 65,536, and null/zero/full takeover, fault
fallback and native return all passed in KVM. This changes the generated
source lowering only; it does not change verifier limits or bytecode after
generation.

At 131,072 bytes, native returned the full request and the rebuilt component
returned 65,536. This is the wrapper's per-call cap. The route currently
returns that short result; extending the request needs an explicit generic
continuation contract that preserves partial-progress and fault semantics.
The 131,072-byte oracle intentionally failed, so it is a measured boundary,
not a takeover pass for that size.

Raw build and guest logs: `results/m3-char-large-boundary-20261002/`.
Per-run results: `large-read.tsv`. Incremental cost: zero new effects, zero
arch headers, zero driver implementation lines; one generic lowering budget
change and a configurable oracle. This provider does not use an arena;
arena compat elsewhere supplies isolation, not verification.
