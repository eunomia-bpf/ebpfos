# Writing a component

You need the catalog, type information, compiler tools, and runtime library
for the kernel you intend to run. Start with the [developer setup](dev/building.md)
when a matching prebuilt bundle is unavailable.

## Choose an entry point

For a large catalog, start with a small page. Use `--summary` to get just
the component `id` and `entry_points` for each match. Even a single complete
row can include thousands of private members. Omit `--summary` to inspect
the full records. Both forms return a JSON array in catalog order.

```sh
ebpfos list --catalog catalog.json.gz --summary --limit 10
ebpfos list --catalog catalog.json.gz --summary --offset 10 --limit 10
ebpfos list --catalog catalog.json.gz --entry kernel_function --limit 2
```

`--entry` matches an exact entry point. The offset skips matching rows
and the limit stops the scan as soon as the page is full. Each call reads
from the beginning, so a late match or an absent name can still take a full
scan. A single match on a limited page does not establish uniqueness.

For MCP, pass `{"catalog":"catalog.json.gz","entry":"kernel_function","limit":2,"summary":true}`
to `list`. Pass the chosen `id` as `component` to `component_build` with the
same catalog. This lets the build stop at that ID. Without a limit, `list`
returns all matching rows. These options apply only to catalogs, including
saved build directories.

To avoid scanning the same catalog again for the first build, save the
full rows from a successful query against the target kernel. Choose the
component ID explicitly from the saved page.

```sh
ebpfos list --catalog catalog.json.gz --entry kernel_function --limit 2 > matches.json
ebpfos list --catalog matches.json --summary
ebpfos component build change.c:kernel_function --catalog matches.json --component COMPONENT_ID
```

For MCP, save the `structuredContent.result` array from `list` and pass
the file path as `catalog` to `component_build`. Omit `--summary` (MCP
`summary`) when saving the page because summaries omit component members.

Use an entry listed in that catalog. Preserve its C prototype and the
contracts of functions and storage it shares with the rest of the kernel.
A renamed function or a guessed address does not establish compatibility.

## Build your change

Put your changed implementation in a C file. For a file named `change.c`
with the selected entry `kernel_function`, the command pattern is:

```sh
ebpfos component build change.c:kernel_function --out change.component
```

Replace those two names with your actual source file and catalog entry.
If a name matches several components, the diagnostic shows up to five
IDs, even when you supplied an outdated ID. Check which component you
intend to edit before retrying. Run
`ebpfos list --catalog catalog.json --entry kernel_function --summary`
on the same catalog to see all entry matches. Pass one ID with `--component`.
For a private function, select an owning component from the diagnostic.
Use `--bundle` before the subcommand when selecting a
non-default matching bundle.

The output directory holds the selected component description, intermediate
compiler output, and `version.o`. Building a component does not publish it.
Use a new output directory for each build. For example, `--out edits/v2/change.component`
creates missing parent directories after selecting the component. The same
applies to MCP's `out` argument. An existing output directory is never reused.

### Retry a failed build

If the command cannot open the source or BTF file, or cannot find a required
bundle member or compiler executable, check the path and read permissions.
Correct the input and retry with the same `--out`.
The build resolves those inputs before scanning the catalog or creating
the directory. For a missing BTF file over MCP, read
`structuredContent.log` and resend `component_build` with the corrected
`btf` and the same `out`.

In MCP requests, pass each path as a string. Omit `btf` or `catalog` to
use the bundle default for a build. A null value or an array of paths
returns JSON-RPC error `-32602` before the build starts. For multiple
compiler flags, use a string array such as `{"cflag":["-g","-DVALUE=2"]}`.

For selection by entry point, omit `--component` (MCP `component`).
An empty ID produces a build error before the catalog scan. Supply a
catalog ID or omit the option and retry with the same output directory.

If compilation has started, the directory stays in place for diagnosis.
Use a fresh `--out` after fixing the source. A saved `component.json`
records the selection even if compilation failed. It does not establish
that a usable `version.o` was produced.

## Repeat an edit against the same base

The first build saves the selected catalog row in `component.json`. For a
second edit, point `--catalog` at that build directory. This reads just the
saved row and avoids scanning the image catalog again.

```sh
ebpfos --bundle "$BUNDLE" list --catalog change.component
ebpfos --bundle "$BUNDLE" component build change.c:kernel_function \
  --catalog change.component --out next.component
```

Use the same base and BTF. Select from the full catalog again if the base
or component membership changes. The command compiles the edited source
and packages a fresh object without rebuilding the kernel or reading the
previous object. The same `catalog` argument works over MCP.

## Build against the running kernel

When the guest boots a different kernel from the one in the release,
select its BTF explicitly. Run these commands inside the guest with
a matching catalog and library in the current directory.

```sh
ebpfos component build change.c:kernel_function --catalog catalog.json \
  --btf /sys/kernel/btf/vmlinux --out next.component
ebpfos publish next.component --scope pid --pid PID --policy safe \
  --library ./libcomponent.so
```

Replace `PID` with a test process. For another edit to the same component
use `--catalog next.component`, the same BTF and a new output directory.
MCP accepts the BTF path as `btf` on `component_build`. Omitting it uses
the bundle's BTF.

## Publish and observe

In the matching guest, choose a scope with the [publication guide](scopes-and-rollback.md).
Run your test both inside and outside the selection. Read the load output
and the entry logs in `verifier/<id>/` under the component directory.
Use the `id` returned by `publish`. If loading fails, the CLI prints the
attempt's log directory on stderr and MCP reports it in `structuredContent.log`.
An early failure can leave that directory empty. Publishing the same build
again or rolling it back leaves earlier logs in place. Check behavior independently of
whether the load was accepted or the link was installed.

If the guest already ships the matching library, omit `--library`.
Use the publication ID from the first command for the final step.

```sh
ebpfos publish next.component --scope pid --pid PID --policy safe
ebpfos list
ebpfos rollback PUBLICATION_ID
```

You can find lower-level compiler and runtime contracts in the
[componentizer guide](../tools/componentizer/README.md) and
[component interface](../runtime/link/component_version.md).
