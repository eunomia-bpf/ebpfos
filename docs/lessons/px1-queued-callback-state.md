# Queued callbacks retain both implementation and state layout

An ordered native Linux queue held 2,000 jobs across an RCU grace period
before any callback ran. Rebinding code alone made every old-layout payload
produce wrong field values, even though both layouts occupied 24 bytes.
Retaining old registrations preserved every value but executed 2,000 old
callbacks after the grace period. Migrating payloads and registrations while
blocked also preserved every value; all references were released on drain.
Evidence: `results/px1-queued-layout-20261010a/console.log.gz`.

## Cause and trade-off

Pending work had not entered an RCU read section, so the CPU grace period
could finish while future old-code calls remained queued. A callback binding
and its captured state cannot be changed independently. Retaining the old
registration delays retirement until completion; converting its payload
requires knowing and blocking every affected holder. The prototype supplies
that registry and writes its migration explicitly; it does not establish
automatic discovery, BTF-generated migration or individually unload code.

## Existing rule

[Design Safety](../design.md) owns effect-ledger holders, whole-call epochs
and coordinated type-layout migration. This native result extends the
[callback entry snapshot](px1-callback-entry-snapshot.md) and
[effect retirement](effect-ledger-retirement.md) evidence to callbacks that
have not started; it adds no product mechanism or admission rule.
