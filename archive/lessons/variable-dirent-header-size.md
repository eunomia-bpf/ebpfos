# A variable-length directory record used the wrong header size

A directory record with a trailing variable-length name must be parsed from the name field’s offset. sizeof the C structure can include trailing padding that is not the record’s fixed wire header.

## What happened

The August 1 [portal RQ2 implementation](https://github.com/eunomia-bpf/ebpfos/blob/d8a39e53/docs/tmp/2026-08-01-rq2-official-xdg-portal-implementation.md) records host smoke catching getdents64 parsing based on sizeof(struct linux_dirent64). The repair used offsetof(..., d_name) and retained full directory enumeration in the shared transaction. This was a host parser defect caught before KVM; the later closed performance preflights do not provide a rate result for the repair.

## Root cause

The parser confused the compiler’s complete structure extent with the Linux record prefix preceding its variable member.

## Options and trade-offs

Use the actual Linux record layout and validate each record length and name boundary, at small parser effort. Assuming a fixed structure size is easy but can skip valid name bytes or reject short records. A libc directory interface can avoid manual parsing but may change buffering and the measured operation. Today’s C++ compiler must preserve actual source layouts and bounds under the stock verifier; Python is appropriate only for reports, not source memory analysis. No performance gain was measured here.

## Decision and rule location

The historical shared transaction used the field offset. [Design Types and layouts, P4 and Measurement](../../docs/design.md) and [AGENTS.md Product architecture](../../AGENTS.md) own original Linux memory semantics and honest diagnostics.

## Notice it early

Compare the source record layout with its documented length field. Test short valid names and multiple variable-length records rather than only long names.
