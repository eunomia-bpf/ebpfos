# An SDK credential requirement did not establish endpoint access

A client library can require credentials before making a request even when the specific public endpoint can be read without them. Treating a local SDK constructor error as a server access verdict can incorrectly block research.

## What happened

The June 29 [trajectory export probe](https://github.com/eunomia-bpf/ebpfos/blob/d8a39e53/docs/tmp/2026-06-29-agent-trajectory-export-probe.md) records that `docent-python` rejected construction without an API key. Direct no-auth POST requests to the public collection’s DQL endpoint nevertheless returned counts and two pages of rows. Raw: `results/research-probes/20260620T-agent-trace-download-probe/`. The finding describes that endpoint at that time, not a current access guarantee or permission for private data.

## Root cause

Credential enforcement occurred in the SDK constructor; the endpoint’s public collection access policy was a separate layer. Both outcomes are directly recorded by the probe.

## Options and trade-offs

Obtaining credentials adds an external dependency when public access already suffices. Reading the documented public endpoint directly costs client integration work and must retain errors and pagination scope. Giving up preserves effort but loses an available artifact. None changes Linux fidelity, verifier acceptance or runtime performance; this is research infrastructure.

## Decision and rule location

The historical probe used the public endpoint for bounded reads and found a separate command-fidelity limitation. [AGENTS.md Precedence](../../AGENTS.md) owns genuine credential constraints; [AGENTS.md Safety invariant](../../AGENTS.md) owns honest result reporting. No authentication mechanism is part of today’s compiler architecture.

## Notice it early

Locate where an access error originates: local construction, transport or server response. Test only the intended public resource and report the observed access scope without inferring access to other collections.
