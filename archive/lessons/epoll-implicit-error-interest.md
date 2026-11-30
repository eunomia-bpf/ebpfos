# Copying a disabled epoll mask added active hangup interest

An internal registration mask is not necessarily round-trippable through its public API. Passing a disabled one-shot watch's observed mask to epoll ADD or MOD can add error/hangup interest and make the supposedly disabled registration observable again.

## What happened

The 2026-10-10 [653d73b8 control](https://github.com/eunomia-bpf/ebpfos/commit/653d73b8) compared native timerfd and pipe watches after a delivered one-shot event. Their observed masks contained only `EPOLLONESHOT`. Recreating or modifying with that mask avoided immediate unread `EPOLLIN` replay, but all sixteen pipe cases delivered `EPOLLHUP` after the writer closed. Untouched reference watches stayed quiet. Timer-only controls would have missed this distinction. Evidence: [prototype report](../../experiments/proto/archive/process-versions/epoll-oneshot-state/analysis.md), `results/px1-epoll-oneshot-state-20261010a/console.log.gz`, and the report's Linux `fs/eventpoll.c` analysis. All eighty cases checked their stated outcomes; no eBPF function was admitted by this native process diagnostic.

## Root cause

One-shot delivery retains only private epoll bits, and callbacks treat absence of ordinary poll bits as disabled. `do_epoll_ctl` adds `EPOLLERR | EPOLLHUP` to both ADD and MOD arguments. The API therefore cannot reproduce the inspected disabled state simply by accepting those same bits.

## Options and trade-offs

Copying the observed mask is inexpensive and avoids one replay, but changes hangup/error behavior. Retaining the actual disabled watch preserves the tested state without mutation, while retaining its old cookie. A faithful replacement operation needs source-specific state and lifetime reasoning, rather than an invented generic field-copy guarantee. That work fits [Design P4/P5 and Safety](../../docs/design.md); it must itself compile and admit in the end state. The controls measure neither that runtime nor product performance, and their mutation ranges establish no latency bound.

## Decision and rule location

[Design Safety](../../docs/design.md) owns abstract-state preservation and effect rebinding. The prototype leaves general disabled-watch migration open; this lesson adds no kernel API, product policy or verifier extension.

## Notice it early

Test an event source with hangup/error behavior as well as ordinary readability. Inspect API-added defaults and compare internal state before and after a purported round trip, using an untouched reference until explicit rearm.

## Related lessons

[One-shot delivery state](px1-epoll-oneshot-rearm.md), [state layout versus meaning](state-layout-versus-meaning.md), [epoll alias lifetime](px1-epoll-alias-watch-lifetime.md), [effect retirement](effect-ledger-retirement.md).
