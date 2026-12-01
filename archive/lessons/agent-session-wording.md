# Kernel wording triggered an agent-session risk flag

An external coding-session classifier interrupted legitimate compiler and kernel research when it was described using takeover terminology.

## What happened

The starting lessons records an agent session flagged as a cybersecurity risk and recommends plain compiler descriptions and a fresh session. The inherited report is retained in [the review record](../history/2026-10-10-lessons-review.md); no raw classifier transcript, session ID or reproduction is available to this workstream. Historical documents do use that wording, including [abandoned paths](../history/2026-10-01-abandoned-paths.md), but that alone does not prove a particular classifier cause.

## Root cause

Inference only: ambiguous wording may have obscured the authorized source-compilation and live-update context. The actual classifier decision logic is unknown.

## Options and trade-offs

Accurate compiler, verification, linking and OS terms make the authorized work intelligible with little effort. Hiding the goal or bypassing a real safety block is not a valid option. Restarting a broken session can restore availability without changing the technical task or constraints. This has no Linux semantic, verifier or runtime performance effect; it is a tooling fact with limited evidence.

## Decision and rule location

The current operator request asks for plain compiler and OS descriptions; [CONTRIBUTING.md](../../CONTRIBUTING.md) requires honest identities and failures. No new product rule is added.

## Notice it early

When a session is flagged, retain the exact notice if available and distinguish the tooling interruption from a compiler rejection. Describe the actual authorized operation plainly.

## Related lessons

[workspace dev image](workspace-dev-image.md), [transitional removal](transitional-removal.md), [successor verifier frontier](../history/lessons/successor-verifier-frontier.md).
