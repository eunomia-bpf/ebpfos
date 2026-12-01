# Security policy

## Report a security issue privately

Email the maintainer at [yunwei356@gmail.com](mailto:yunwei356@gmail.com)
with a subject beginning `eBPFOS security`. Use this channel for a suspected
security issue rather than posting its details in an issue or pull request.
The address is also listed on the [maintainer's profile](https://github.com/yunwei37).

Include the affected revision, component and execution tier, the impact you
observed, and a minimal reproducer or the steps needed to investigate.
Attach relevant logs after removing credentials and unrelated private data.
You can send a short initial description and arrange any sensitive file
transfer with the maintainer privately.

Discuss a fix and disclosure timing in that private conversation. This
research project does not promise a response deadline or maintained release
branches. Report the revision you used even if you have not tested main.

## Security expectations

eBPFOS is a research prototype. Verified components rely on the contracts
accepted by the in-kernel verifier; trusted components do not provide those
verification guarantees. Scope selection and rollback do not isolate all
kernel state or undo completed data writes. See the
[component concepts](docs/concepts.md) and [status and limits](README.md#status-and-limits).
