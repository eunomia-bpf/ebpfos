# Completed run: admission-loss routing and next cache context

Raw readback: `results/wk-20261013T140427Z/loss-routing-readback/`.
[Every named loss, current cause and workstream](wk-20261013T140427Z-loss-routing.csv);
[cache census and identities](wk-20261013T140427Z-cache-context.csv).
The [completed analysis](wk-20261013T140427Z.md) and its independent audit
retain 18,435 compiled, 3,231 own-body admitted and 2,987 closure-complete
out of 20,965. The deltas are +5/+46/+63; BusyBox stays 60/1,012.

All **36 own-body losses and 23 closure losses** appear in the named extract
(38 distinct functions, including two closure-only losses). The original
report's owner formatter incorrectly defaulted `dependency not compiled`
to V. Its 18 affected losses now route to **P/U/V/SC (callees)**. An unchecked
caller supplies no verifier-workstream rejection. Concrete BTF extern diagnostics
and the independently compiled callee's cause/workstream are separate CSV columns;
they do not turn a transitive source blocker into an observed callee rejection.
The generic formatter is repaired for future reports.

`tnum_sbin` routes to **U's callback metadata producer** on the evidence in
the [seven paired emitter controls](wk-20261013T140427Z-callback-metadata.md).
Repair `028481d8e` is recorded separately from the unisolated causal
introduction commit. Other losses retain their measured cause and triage workstream;
no causal commit is invented. The fix has no new whole-image admission credit.
The one lost BusyBox closure is `i8042_wait_write`: its saved load diagnostic
names `__const_udelay`, whose independent compilation stops at unresolved
indirect targets (SC). This gives a concrete callee workstream for that loss.

The next active run, `results/wk-20261013T184705Z/`, keeps the same canonical
IR, image `533673dfcfd0`, BTF `e4a481228f72` and loader `040c5db5b497`.
The content-keyed load cache is active. A census of the completed run's saved
keys finds **17,224 distinct retained verdict receipts** with JSON and both
log members, versus 17,227 completed loads. This is the unchanged-input reuse
ceiling, not a prediction that changed compiled ELFs will match. The three
loads without a retained receipt need a normal cache miss. Exact reuse waits
for the next run's complete ELF and object-scoped authority keys; changed
compiler source alone does not invalidate matching load keys.

The readback checks receipt headers and JSON, not a fresh replay of every
verifier payload. It records zero malformed/missing scanned records and
preserves receipt origins compressed. All 19 reporting controls pass.
This step invokes **zero compilers and zero KVM guests**, changes no verdict,
closure, budget or verifier semantics, and keeps the active compiler fixed.
