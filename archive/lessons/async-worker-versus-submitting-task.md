# The pathname worker was mistaken for the submitting task

A pathname operation executed by an asynchronous worker need not run in the task that submitted the application work. Selecting a view solely from the currently executing task can therefore lose the intended request identity.

## What happened

The [July 16 review](https://github.com/eunomia-bpf/ebpfos/blob/3022791a/docs/review/技术担忧清单-2026-07-16.md), per-process session and persistent-worker discussion, raised this mismatch for shared libuv workers and io_uring io-wq execution. Its common-pattern summary explicitly distinguishes worker scheduling from a hook selecting by current. It also notes that an external controller cannot bind a persistent worker’s internal request merely from information unavailable outside that process. This is a historical design critique, not a recorded incorrect lookup or a new execution; its cited intermediate doc22 is not retained in this review package.

## Root cause

Inference from the proposal: the selector keyed execution-task identity while the view contract referred to the work submitter or an internal request. Those identities require a real transport relationship rather than an assumed equality.

## Options and trade-offs

A process-wide view is cheap and may suffice when all submitted work shares one view. Dedicated workers preserve an easier association at thread/process cost. Explicit request-context transport can support shared workers but requires integration, retained credentials/references and complete async lifetime handling. Looking up the worker’s current task is cheap but cannot recover missing information. Compiling Linux’s actual saved execution context and ownership fits P4/P7; inventing a submitter from a task label does not. Stock memory-safety acceptance cannot establish this identity relationship, and no performance comparison was executed here.

## Decision and rule location

The old hook and candidate integrations were retired without a retained general async-view solution. [Design P4/P7, Components and execution](../../docs/design.md) owns source effects and real contexts; [AGENTS.md Product architecture](../../AGENTS.md) owns compiling the runtime itself. The proposed external request binding remains **open**, rather than a completed current feature.

## Notice it early

Trace both submission and execution tasks for one shared worker, including two concurrent clients with different views. Follow the actual stored context and its lifetime; test cancellation and reuse before assuming current identifies the caller.
