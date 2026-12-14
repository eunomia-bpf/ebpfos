# Writing a component

You need the catalog, type information, compiler tools, and runtime library
for the kernel you intend to run. Start with the [developer setup](dev/building.md)
when a matching prebuilt bundle is unavailable.

## Choose an entry point

Inspect your catalog with the committed interface:

```sh
ebpfos list --catalog catalog.json
```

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
If a name matches several components, use the catalog component ID with
`--component`. Use `--bundle` before the subcommand when selecting a
non-default matching bundle.

The output directory holds the selected component description, intermediate
compiler output, and `version.o`. Building a component does not publish it.
Use a new output directory for another build.

## Publish and observe

In the matching guest, choose a scope with the [publication guide](scopes-and-rollback.md).
Run your test both inside and outside the selection. Read the load output
and the entry logs in `verifier/<id>/` under the component directory.
Use the `id` returned by `publish`. Publishing the same build again or
rolling it back leaves these logs in place. Check behavior independently of
whether the load was accepted or the link was installed.

You can find lower-level compiler and runtime contracts in the
[componentizer guide](../tools/componentizer/README.md) and
[component interface](../runtime/link/component_version.md).
