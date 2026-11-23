#!/bin/sh
# Keep the existing image-link's programs alive until the controller releases it.
set -eu
ready=$1
release=$2
printf 'ready\n' > "$ready"
IFS= read -r token < "$release"
printf 'released %s\n' "$token"
