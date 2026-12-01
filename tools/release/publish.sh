#!/bin/sh
# Upload the release bundle as the asset ebpfos-x86_64.tar.gz of a GitHub
# release. Run it once, after the repository is public:
#   tools/release/publish.sh <tag> [bundle]
# The asset name is the one `ebpfos fetch` and the README download at
# https://github.com/eunomia-bpf/ebpfos/releases/latest/download/ebpfos-x86_64.tar.gz use.
set -eu
tag=${1:?usage: publish.sh <tag> [bundle]}
bundle=${2:-/workspaces/store/releases/ebpfos-x86_64.tar.gz}
[ "$(basename "$bundle")" = ebpfos-x86_64.tar.gz ] || { echo "bundle file must be named ebpfos-x86_64.tar.gz" >&2; exit 1; }
[ -f "$bundle" ] || { echo "missing bundle $bundle" >&2; exit 1; }
exec gh release create "$tag" "$bundle" --repo eunomia-bpf/ebpfos --title "$tag" \
  --notes "The release bundle ebpfos-x86_64.tar.gz is attached."
