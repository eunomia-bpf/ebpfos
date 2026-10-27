# Sourced by tools/compiler.py; arguments and $0 retain the original recipe.
compiler_command() {
# Compatibility entry point; the shared effects tool owns the implementation.
set -eu
. "$(dirname -- "$0")/../effects/build.sh"
compiler_command "$@"
}
