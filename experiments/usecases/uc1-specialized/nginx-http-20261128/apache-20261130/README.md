# Apache: the nginx receive component applied to a second web server

This folder holds the committed records of use case C2 of [the use-case inventory](../../../../docs/evaluation/use-cases.md#c2-apache-the-nginx-receive-component-applied-to-a-second-web-server): The same per-request wake-up and parse cost exists in Apache's event MPM; a stock kernel has no way to give it a fast path for only that service.

The problem, the change and its scope, the setup, every recorded run with its job id and the other records of this use case are written in that section.

## Reproduce

Command line from the record (`config.json` holds the same parameters):

```sh
python3 tools/eval/workloads/nginx.py --tree /workspaces/store/trees/edit-loop-native --package /workspaces/store/trees/edit-loop-native/raw/nginx-http-component-20261128/package --out /workspaces/store/trees/edit-loop-native/raw/apache-http-20261130/cohort --server apache --cohort
```

`--preflight` runs the finite correctness comparison and `--prepare-only` prepares a launch without starting a guest. The README of `experiments/usecases/` gives the single-candidate example with the retained image and packages.
