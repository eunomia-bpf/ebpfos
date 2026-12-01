# Request-boundary selection of an HTTP service

This folder holds the committed records of use case C12 of [the use-case inventory](../../../docs/evaluation/use-cases.md#c12-request-boundary-selection-of-an-http-service): A stock kernel selects behaviour per machine or per process; an HTTP worker serving different files cannot get a different kernel function per request.

The problem, the change and its scope, the setup, every recorded run with its job id and the other records of this use case are written in that section.

## Reproduce

The runs named in `config.json`: `20261123-request-http-ordered-native`, `20261123-request-http-ordered-aot`, `20261123-request-http-witness-native`, `20261123-request-http-witness-aot`. Driver `tools/eval/workloads/request_choices.py` (committed).
