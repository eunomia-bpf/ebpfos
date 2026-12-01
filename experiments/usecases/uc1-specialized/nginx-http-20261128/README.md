# nginx: hot static GET answered on the TCP receive path

This folder holds the committed records of use case C1 of [the use-case inventory](../../../docs/evaluation/use-cases.md#c1-nginx-hot-static-get-answered-on-the-tcp-receive-path): In a stock kernel a hot static GET reaches the nginx worker through the socket wake-up, the worker parse and the send path, even when the answer is the same 4096-byte file every time.

The problem, the change and its scope, the setup, every recorded run with its job id and the other records of this use case are written in that section.

## Reproduce

Committed in the record folder `experiments/usecases/uc1-specialized/nginx-http-20261128/`: `guest-run.py`, `guest-http.py`, `inet_accept.c`, `build.md` (component build steps) and `cohort-2159/pair-*/launch.sh` (one launch script per arm, as run). The same component package is the input of the Apache run (C2).
