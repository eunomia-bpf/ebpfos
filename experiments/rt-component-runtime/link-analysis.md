# Compiled runtime link preparation

`runtime/link/compiled/link.c` implements publication-time symbol resolution.
One manager owns a scan over an immutable export registry. Begin records
the required symbol, canonical BTF callable prototype, interface layout
versions and number of exports. Each step consumes one export. A foreign
symbol is skipped; a matching symbol with another prototype or layout is
refused; a second matching symbol is ambiguous. Finish refuses unscanned
exports, returns a missing-export error if no match exists, or makes the
single selected handle available to the loader. No registry-size maximum
or ordinary-call bookkeeping is introduced.

The C++ `runtime_contract.cpp` reads actual BTF through the existing
`tools/ownership/btf_model.cpp` and libbpf's C API. It hashes the symbol,
canonical prototype and canonical interface type-version dictionary with
SHA256, emitting three 32-byte fingerprints and a readable report. The
canonical Linux `minmax_running_min` contract exactly matches the independently
compiled diagnostic declaration with the same source layouts. Reordering
`minmax_sample.t/v` leaves the callable prototype and record sizes unchanged
but changes the layout fingerprint, which the compiled runtime refuses.
The layout-only fixture bodies are never loaded or used as Linux replacements.

Raw runs are `results/rt-link-20261012-01/` through `-04/`, compressed and
untracked. Each retains actual build/pass commands, runtime source and final
IR/object, BTF reports/contracts, separate four-vCPU native/compiled KVM
commands and serial, loader/verifier logs and every state snapshot.
[Attempts](link-attempts.csv) and [selected state data](link-cases.csv) are
under 1 MB each. LLVM 18.1.3 uses WK `235356Z`'s retained lowering recipe and
plugins. Both separate guests reuse L1 image
`1d1d9af62b9402bd05f1d4c7090e6010f212f22cb5dc6531be3bd82da1efae08`
in place; canonical BTF/IR and images are never copied.

The final runtime/test object admits with 269 BPF instructions, 1,254 JIT
bytes, four JIT functions and 288 verifier-processed instructions
(limit 1,000,000). The entry contains inlined begin/finish code and calls
the independently checked consider function; two compiler read helpers
are also present. Begin and finish have no separate admission claim.
The runtime algorithms are C, compiled through the project's pipeline;
C++ and libbpf are bootstrap/test controllers, not a native runtime route.

The first run passes 101 cases/307 snapshots per guest but misses the
registry-completion condition. Run `-02` adds a two-definition registry and
requests finish after only its first matching definition. Both native and
compiled code return success with selected handle 29 and mark the scan
finished. The following duplicate is refused as a late step rather than
invalidating that selection. Each controller reports five expected assertion
failures and exits 11. No code is actually published: this is the observed
selection bug. Native/compiled agreement does not make it correct.

The fix adds a remaining-export count supplied by the immutable registry.
Consider consumes it; finish returns `-EAGAIN` without sealing a partial
scan. The duplicate can then be consumed and refused with `-EEXIST`, clearing
the selected handle. Run `-03` passes all 102 cases/312 snapshots, zero
assertion failures. Run `-04` also checks empty and two-distinct-export
registries and records the remaining count at each phase: 104 cases,
319 snapshots per guest, identical native/compiled results, zero assertion
failures. The counterexample is retained, not converted to a passing run.

The final matrix flips one bit in each of the 96 contract bytes separately.
All 32 symbol changes yield a missing export, all 32 prototype changes and
32 layout changes yield `-EPROTO`, and the actual reordered BTF layout also
refuses. Exact contracts select handle 29. Identical and incompatible second
definitions both refuse as ambiguous. A step after completion refuses;
repeated successful finish is idempotent. Empty registries refuse an extra
step and finish missing. Two different symbols consume the entire registry
and select the unique match. These are finite correctness diagnostics, not
a proof over arbitrary registries or concurrent loader mutation.

This is a partial implementation of step 2. The handle is opaque metadata;
no new code is admitted through this policy, no executable call site is
bound or patched, and no code reference is retired. The caller must supply
the actual immutable registry and separately verified, live code references.
The serializer covers callable-interface layouts; the compiler's complete
read/write type dependencies, actual callee argument/context contracts,
all code holders and joint publication still belong to the loader.
Fingerprints do not replace those checks or static verification. Ordinary
call cost and switch latency are unmeasured.

The first-component [analysis/CSV](selection-analysis.md) retains WK's open
`bpf_check`, JIT, loader, scheduler, RCU and text-publication dependencies.
The native L1 executor's per-entry counters and binding search cannot be
used to claim the requested compiled, direct-call runtime. Consequently
steps 2's operational loading/binding and 3–5 are still open; no switching,
effect rebinding or live layout migration result is claimed.
