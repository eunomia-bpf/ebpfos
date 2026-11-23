# Item20: retained census publication set and container run plan

Host data preparation, no guest/compiler/producer:

```
python3 experiments/case5-verified-view/view.py --out experiments/case5-verified-view/view-20261123/prepared
```

Use --dry-run first. The existing census1802 service-path table supplies
1368 uniquely matched verified definitions out of2218 exact matches. Its
716 trusted and134 unknown matches, plus206 absent names, stay excluded and
listed separately. The reader uses the common paginated read_tiers routine
for complete verification/compilation tables. It writes exact requested
names, the original source/tier rows, a loader request and per-reproducer
function-presence records. No symbol aliases or absent verdicts are guessed.

On phobos, read the actual existing frozen-image producer map and select
the retained objects as data through the existing prepare adapter:

```
python3 -m tools.aot.prepare --requests experiments/case5-verified-view/view-20261123/prepared/requests.json --output /workspaces/store/trees/edit-loop-native/raw/case5-view-20261123/prepared --dry-run
python3 -m tools.aot.prepare --requests experiments/case5-verified-view/view-20261123/prepared/requests.json --output /workspaces/store/trees/edit-loop-native/raw/case5-view-20261123/prepared
```

requests.json references the existing inputs/prepared/export/files.json.
If the kept census1802 cohort instead names a retained map, pass that path
to view.py --files before creating the requests. Return the actual mapping
from every requested definition to program/target/member. Definitions can
be internal helpers or nonresident targets; report unrepresented names and
whole-object private members rather than saying1368 entries were published.
No object is compiled, re-emitted or filtered by a new loader gate.

Run three arms from plan.json: Native with no container rule, AOT with no
rule, and AOT with this requested publication set scoped to the container.
The same trusted nginx/PostgreSQL processes run in a disjoint cgroup beside
the container in every arm. Reuse existing application_cases/q1_nginx setup,
client configuration, data disk, prebuilt applications and correctness
archive, unchanged across arms. Place the container root process in its
cgroup before it forks; record cgroup.threads/procs and process descendants.
The outside container uses the same namespace/rootfs/workload and no rule.

For the inside arm the existing scoped publication command is:

```
/image-link --result /output/view.transaction.json --jit-metadata --cgroup /sys/fs/cgroup/case5-container /view/image.tsv -- /path/to/existing/container-workload-command
```

Map the actual prepared plan(s) and their referenced existing files into
the guest using the existing guest launcher. Keep independently prepared
authority groups separate if the adapter returns several plans; each is
reported with its actual targets. The container command is the existing
runner's unchanged service/correctness command, not a new root image or a
shell that only samples stat/fork. Capture application request/byte results,
trusted-peer performance, per-member tier/flags and full transaction data.
Return actual loader errors and partial maps; this manual report refuses
nothing and does not add an admission rule.

Two frozen-interface facts must remain in the result. image_link.c accepts
--verified-only as a compatibility spelling and ordinary publication sets
BPF_F_TRUSTED_KERNEL. Publishing a census-selected body through that binary
does not establish a runtime verified-tier gate. Also, unbound/unreplaced
calls retain the image baseline, which includes the850 non-verified matched
definitions. Consequently this run can establish a partial census-selected
view and its effects, while a complete verified-only execution/isolation
claim remains open. Report actual flags and fallback coverage. No loader,
kernel or image rebuild is requested to change those facts.

The six listed candidate reproducers are kernel selftests or public
collections, with their current kernel entry functions checked against the
compiled image table. Their executable availability is separate. The known
retained x86__test_mremap_vdso_64 case is in the final1976/2016 selftest
archive. Check that archive for the two overlayfs selftests. The0386/FUSE,
Dirty Pipe and Dirty COW inputs run only if their existing disposable-file
test binaries and dependencies were retained; otherwise record unavailable,
with exact missing path. Nothing is compiled to make a missing reproducer
appear. Do not substitute a second vulnerable kernel for a positive control.

Primary source references, reviewed2026-11-23:

- Linux's [dev_in_maps regression](https://github.com/torvalds/linux/blob/master/tools/testing/selftests/filesystems/overlayfs/dev_in_maps.c)
  compares mapping device/inode with stat; its [layer-FD tests](https://github.com/torvalds/linux/blob/master/tools/testing/selftests/filesystems/overlayfs/set_layers_via_fds.c)
  exercise mount-parameter behavior. They are regression tests, not active
  exploitation claims. The local pinned copies remain the run source basis.
- The [0386 collection](https://github.com/xkaneiki/CVE-2023-0386) needs FUSE
  inputs. Pinned copy_up.c already rejects unmapped ownership with EOVERFLOW;
  a vulnerable Native outcome is not assumed.
- The [Dirty Pipe discoverer's report](https://dirtypipe.cm4all.com/) and
  [Dirty COW PoC collection](https://github.com/dirtycow/dirtycow.github.io/wiki/PoCs)
  are historical reproducers. Their relevant current functions exist, but
  that does not make this frozen kernel vulnerable. Keep Native/view
  identical negative results separate from a demonstrated view-mediated
  mitigation, which would require an actual positive control and causal
  path evidence.

No public collection is cloned and no payload is downloaded by this host
preparation. Any already retained gVisor/VM control uses its existing
runtime/data; missing runtime or root inputs remain named open results.
Record each dry run, source/job/trial, CC/LD/AR0/0/0, raw application/kernel
logs and parsed counts through Git. One image/base lives in phobos and arms
run there sequentially. Results go to this experiment and todo20 only;
all paper and numbers.tex edits stay paused.
