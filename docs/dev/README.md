# Developer documentation

Use these guides when you change eBPFOS itself or build a new kernel image.
For using a prepared system, start with the [project guide](../../README.md).

| Task | Guide |
|---|---|
| Set up the development container | [Building from source](building.md) |
| Find code and command entry points | [Code map](../code-map.md), [tools](../../tools/README.md) |
| Compile Linux C into components | [Componentizer](../../tools/componentizer/README.md) |
| Link an ahead-of-time image | [AOT build](../../tools/aot/README.md) |
| Load and publish components | [Runtime](../../runtime/README.md), [component interface](../../runtime/link/component_version.md) |
| Work with scope and state contracts | [Context](../../runtime/link/context_contract.md), [state](../../runtime/link/state_contract.md) |
| Run focused host and guest tests | [Testing](../testing.md), [test fixtures](../../tests/README.md) |
| Submit build and guest work | [Job commands and build tree](../../tools/README.md) |
| Read architecture and implementation decisions | [Design](../design.md), [design topics](../design/README.md) |
| Find current work | [Implementation](../implementation.md) |
| Investigate build and runtime failures | [Lessons](lessons.md) |
| Work on standalone verifier studies | [Verifier](../../verifier/README.md) |
| Read formal models and assumptions | [Formal project](../../formal/README.md) |

Research records are indexed in [Paper and evaluation](../evaluation/README.md).
