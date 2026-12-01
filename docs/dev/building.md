# Build from source

You need an x86-64 Linux host. For guest execution, you also need a working
`/dev/kvm`. The development image installs the compiler, linker, QEMU, static
BusyBox and build dependencies from the repository's Dockerfile.

## Use the development container

From your eBPFOS checkout:

```sh
docker build -t ebpfos-dev -f .devcontainer/Dockerfile .
docker run --rm -it --device=/dev/kvm \
  --mount type=bind,src="$PWD",dst=/src --workdir /src ebpfos-dev bash
```

Inside the container, install the Python development dependencies:

```sh
python3 -m venv .venv
. .venv/bin/activate
python3 -m pip install -e .
python3 -m pip install -r requirements-test.txt
ebpfos --help
```

You keep the source and outputs in your mounted checkout. Exiting the
container removes the container, while those files remain.

## Build an image

Initialize the pinned kernel before building:

```sh
git submodule update --init --depth 1 kernel
```

The [AOT build guide](../../tools/aot/README.md) describes the shared Make entry
point, persistent build tree, configuration selection and image outputs.
The [tool guide](../../tools/README.md) describes the build scheduler and its commands.
Use those entry points rather than copying compiler stages into a new build path.

## Change a component or run tests

For compiler work, read the [componentizer guide](../../tools/componentizer/README.md).
For loading and publication, read the [runtime interface](../../runtime/link/component_version.md).
Use the [testing guide](../testing.md) to select a focused host or KVM test.
Tests that require retained evaluation data need the corresponding study
files in addition to a sparse code checkout.
