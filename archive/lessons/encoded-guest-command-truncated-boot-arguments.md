# A long guest command displaced the root-mount arguments

Passing repeated long artifact paths through an encoded guest command can exhaust the kernel command line. Later boot arguments then disappear before the intended program can run.

## What happened

The August 2 [mdtest reconsideration attempt 1](https://github.com/eunomia-bpf/ebpfos/blob/08c4f6b4/docs/tmp/2026-08-02-rq2-mdtest-reconsideration-preflight-attempt-1.md) records a real stock-kernel boot ending in inability to mount root. The actual command line retained the large base64 virtme.exec payload but lost the later 9p root and init arguments; a short official-launcher dry run retained them. The diagnosis attributes truncation to six repeated absolute paths. The runner instead passed one MDTEST_RUN_ROOT and derived the paths in guest Make. [Attempt 2](https://github.com/eunomia-bpf/ebpfos/blob/3f7fe086/docs/tmp/2026-08-02-rq2-mdtest-reconsideration-preflight-attempt-2.md) then completed stock, unattached, PASS and SELECT, but FUSE failed separately. Raw: results/experiments/mdtest-cold-metadata-rq2-preflight/20260802T013000Z-mdtest-reconsideration-preflight01/ and 20260802T084214Z-mdtest-reconsideration-preflight02/.

## Root cause

The wrapper encoded repeated paths ahead of required boot arguments. The retained command line and shortened-command control support the report diagnosis; no measured command-line threshold or mdtest fault is claimed.

## Options and trade-offs

Derive paths from one run root or pass a short guest script, reducing argument size at small orchestration effort while preserving inputs. Moving required boot arguments earlier may change which argument is lost and leaves the size defect. Copying inputs into a shorter private tree wastes shared disk and risks changing the experiment. This repair preserves normal Linux boot behavior and changes no stock verifier rule; no timing gain follows.

## Decision and rule location

The historical guest command was shortened. [AGENTS.md Execution evidence](../../AGENTS.md) and [design Bootstrap and Measurement](../../docs/design.md) require actual boot/workload scope; a root-mount failure is infrastructure evidence.

## Notice it early

Inspect the actual guest command line, including its tail, before attributing missing readiness to the application. Exercise the longest result path through the real launcher.
