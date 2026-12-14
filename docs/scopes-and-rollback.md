# Scopes and rollback

You publish inside a running, matching eBPFOS kernel, as root. Prepare the
component first using [writing a component](writing-a-component.md).
The commands below use `change.component` as your built output directory.

## Select a cgroup

In a control shell, create the group:

```sh
mkdir -p /sys/fs/cgroup/demo
ebpfos publish change.component --scope cgroup --cgroup /sys/fs/cgroup/demo
ebpfos list
```

Publication prints JSON with an `id` and the selected scope. Listing queries
the installed kernel link. Keep the control shell outside the group.

In a second shell in the same guest:

```sh
echo $$ > /sys/fs/cgroup/demo/cgroup.procs
```

Run your component's test command from this shell, and run the same command
from the control shell. The selected shell uses the published version;
the outside shell keeps the original selection. Do not start a second VM
to make this comparison: you need two processes on one kernel.

## Other scopes

- `--scope global` selects the whole machine.
- `--scope pid --pid PID` selects the specified process through the runtime's process interface.
- `--scope object` requires an object-aware component and its corresponding runtime setup; it is not an arbitrary object-ID option.

You can inspect the accepted options with `ebpfos publish --help`.
For process-tree inheritance and object contracts, use the
[runtime reference](../runtime/link/context_contract.md).

## Roll back

Pass the ID printed by publication:

```sh
ebpfos rollback PUBLICATION_ID
```

Replace `PUBLICATION_ID` with that ID. With no ID, `ebpfos rollback` selects
the most recent publication in its state directory. It prints `rolled_back`
and the removed publication ID.

For MCP, save the publication's `rollback` object and pass it unchanged as the
arguments to `rollback`. You can reuse it in a new session with the same state
directory. If a reply is lost, check `ebpfos list --publication PUBLICATION_ID`
before retrying. If the ID is gone, a retry reports `no matching publication`
and leaves newer publications attached.

Run the same test again after rollback. New calls should select the original
implementation. Your cgroup membership remains unchanged; application writes
and other state are not undone. Detachment does not prove immediate code
or memory reclamation.
