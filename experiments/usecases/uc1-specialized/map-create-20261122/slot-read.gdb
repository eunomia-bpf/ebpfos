set pagination off
set confirm off
start
set $parse = (void *(*)(const char *, void *)) btf__parse_elf
set $find = (int (*)(void *, const char *, unsigned int)) btf__find_by_name_kind
set $slot = (int (*)(void *, unsigned int, const char *, unsigned int *, unsigned int *)) rt_btf_method_slot
set $allocate = (void *(*)(unsigned long)) malloc
set $offset = (unsigned int *) $allocate(4)
set $prototype = (unsigned int *) $allocate(4)
set $native = $parse("/workspaces/store/trees/edit-loop-native/inputs/native.vmlinux", 0)
set $variable = $find($native, "shmem_file_operations", 14)
set $result = $slot($native, $variable, "splice_read", $offset, $prototype)
printf "Native variable=%d slot_result=%d offset=%u prototype=%u\n", $variable, $result, *$offset, *$prototype
set $aot = $parse("/workspaces/store/trees/edit-loop-native/inputs/aot.vmlinux", 0)
set $variable = $find($aot, "shmem_file_operations", 14)
set $result = $slot($aot, $variable, "splice_read", $offset, $prototype)
printf "AOT variable=%d slot_result=%d offset=%u prototype=%u\n", $variable, $result, *$offset, *$prototype
quit
