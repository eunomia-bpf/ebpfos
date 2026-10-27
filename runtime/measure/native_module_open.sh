#!/bin/sh
# Match logical initial generations to one archived fixture provider.
set -eu
logical=${RT_NATIVE_GENERATION:?}
case "$logical" in
 0) ;;
 1|2)
  RT_NATIVE_GENERATION=${RT_NATIVE_INITIAL_PROVIDER_GENERATION:?}
  export RT_NATIVE_GENERATION
  ;;
 *) exit 2 ;;
esac
printf 'logical-generation,%s\n' "$logical"
exec /scale-workload
