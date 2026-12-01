# Redis: GET answered on the receive path

This folder holds the committed records of use case C5 of [the use-case inventory](../../../docs/evaluation/use-cases.md#c5-redis-get-answered-on-the-receive-path): Every Redis GET of a hot key still crosses the Redis event loop in a stock kernel.

The problem, the change and its scope, the setup, every recorded run with its job id and the other records of this use case are written in that section.

## Reproduce

Committed in the folder: `guest-get.py`, `integrity.c`, `live-takeover/{inet_accept.c,tcp_close.c,receive.h,state.h,preamble.h,prepare.py}`, `site-config.json`. The site analysis command recorded in the 2097 config is `python3 -m verifier.tools.componentizer.effects.sites replay --config experiments/usecases/uc1-specialized/redis-tcp-20261127/site-config.json --tree /workspaces/store/trees/edit-loop-native --out <out>`.
