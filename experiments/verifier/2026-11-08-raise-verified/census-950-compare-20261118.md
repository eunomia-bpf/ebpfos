# Census comparison over 17 shared batches

before: `/workspaces/store/trees/edit-loop-native/raw/verified-census-20261117T200619Z`
after: `/workspaces/store/trees/edit-loop-native/raw/verified-census-20261118T040227Z`
loads compared: 31693

## Status

| status | before | after | delta |
|---|---:|---:|---:|
| budget_exceeded | 621 | 593 | -28 |
| incomplete | 1,523 | 1,628 | +105 |
| load_infrastructure | 0 | 20 | +20 |
| rejected | 9,086 | 8,083 | -1,003 |
| verified | 20,463 | 21,369 | +906 |

## Transitions

| before | after | loads |
|---|---|---:|
| verified | verified | 20,370 |
| rejected | rejected | 7,993 |
| incomplete | incomplete | 1,264 |
| rejected | verified | 912 |
| budget_exceeded | budget_exceeded | 494 |
| rejected | incomplete | 153 |
| budget_exceeded | incomplete | 125 |
| incomplete | rejected | 89 |
| incomplete | verified | 86 |
| verified | incomplete | 86 |
| incomplete | budget_exceeded | 84 |
| rejected | load_infrastructure | 15 |

## Refusal families, largest first

verified: 21,369 of 31,693 (67.4%)

| family | before | after | delta |
|---|---:|---:|---:|
| `R<n> invalid mem access 'scalar'` | 1,516 | 1,435 | -81 |
| `R<n> is ptr_<t> invalid negative access: off=<n>` | 812 | 569 | -243 |
| `R<n> invalid mem access 'untrusted_<t>'` | 560 | 608 | +48 |
| `same insn cannot be used with different pointers (<t>)` | 478 | 545 | +67 |
| `R<n> invalid mem access 'ptr_<t>'` | 799 | 185 | -614 |
| `program of this type cannot use helper bpf_unspec#0` | 436 | 440 | +4 |
| `invalid func unknown#<n>` | 236 | 242 | +6 |
| `invalid access to memory, mem_<t>=1 off=1 size=1` | 217 | 220 | +3 |
| `R<n> is ptr_<t> invalid variable offset: off=<n>, var_off=(0x<n>; 0x<n>)` | 172 | 185 | +13 |
| `program must be sleepable to call sleepable kfunc _copy_from_user` | 165 | 166 | +1 |
| `invalid access to memory, mem_<t>=<n> off=<n> size=8` | 163 | 163 | +0 |
| `R<n> invalid mem access 'mem_<t>'` | 161 | 161 | +0 |
| `R<n> is ptr_<t> invalid variable offset: off=0, var_off=(0x<n>; 0x<n>)` | 158 | 163 | +5 |
| `R<n> is ptr_<t> invalid negative access: off=-8` | 170 | 96 | -74 |
| `R<n> invalid mem access 'trusted_<t>'` | 132 | 131 | -1 |
| `R<n> <n>-bit pointer arithmetic prohibited` | 124 | 127 | +3 |
| `R<n> unbounded memory access, make sure to bounds check any such access` | 109 | 112 | +3 |
| `value <n> makes rdonly_mem pointer be out of bounds` | 101 | 98 | -3 |
| `invalid access to memory, mem_<t>=8 off=8 size=8` | 97 | 97 | +0 |
| `value <n> makes trusted_ptr_ pointer be out of bounds` | 94 | 96 | +2 |
| `math between mem_<t> pointer and register with unbounded min value is not allowed` | 87 | 85 | -2 |
| `invalid access to memory, mem_<t>=<n> off=<n> size=4` | 78 | 79 | +1 |
| `R<n> must be referenced or trusted` | 76 | 78 | +2 |
| `R<n> max value is outside of the allowed memory range` | 74 | 76 | +2 |
| `value <n> makes mem pointer be out of bounds` | 68 | 70 | +2 |
| `math between trusted_ptr_ pointer and register with unbounded min value is not allowed` | 64 | 64 | +0 |
| `verifier bug: invalid PTR_TO_BTF_ID register for type match` | 116 | 0 | -116 |
| `recursive call from __nla_validate_parse() to __nla_validate_parse()` | 57 | 58 | +1 |
| `invalid access to memory, mem_<t>=1 off=0 size=8` | 56 | 56 | +0 |
| `R<n> type=scalar expected=percpu_ptr_, percpu_rcu_ptr_, percpu_trusted_ptr_, percpu_<t>, percpu_rcu_ptr_or_null_, percpu_trusted_ptr_or_null_, percpu_untrusted_ptr_or_null_, percpu_untrusted_mem, rdonly_<t>` | 46 | 54 | +8 |
| `math between trusted_ptr_ pointer and <n> is not allowed` | 46 | 46 | +0 |
| `math between mem pointer and register with unbounded min value is not allowed` | 45 | 46 | +1 |
| `sleepable global function do_getname() called in non-sleepable prog` | 43 | 43 | +0 |
| `value <n> makes mem_<t> pointer be out of bounds` | 37 | 38 | +1 |
| `math between percpu_ptr_ pointer and register with unbounded min value is not allowed` | 36 | 35 | -1 |
| `Helper has invalid btf_id in R<n>` | 68 | 0 | -68 |
| `invalid access to memory, mem_<t>=<n> off=<n> size=1` | 32 | 35 | +3 |
| `value <n> makes ptr_ pointer be out of bounds` | 32 | 33 | +1 |
| `value <n> makes percpu_ptr_ pointer be out of bounds` | 30 | 32 | +2 |
| `R<n> is ptr_<t> invalid variable offset: off=8, var_off=(0x<n>; 0x<n>)` | 28 | 28 | +0 |
| `access beyond struct list_head at off <n> size 4` | 25 | 29 | +4 |
| `R<n> pointer += pointer prohibited` | 26 | 25 | -1 |
| `R<n> type=scalar expected=fp` | 23 | 25 | +2 |
| `R<n> invalid mem access 'untrusted_btf_func_or_null'` | 23 | 23 | +0 |
| `misaligned access off (0x<n>; 0x<n>)+0 size 4` | 22 | 22 | +0 |
| `invalid read from stack R<n> off=0 size=1` | 21 | 22 | +1 |
| `R<n> min value is negative, either use unsigned index or do a if (index >=0) check.` | 21 | 21 | +0 |
| `invalid access to memory, mem_<t>=1 off=<n> size=8` | 21 | 21 | +0 |
| `value <n> makes trusted_<t> pointer be out of bounds` | 19 | 20 | +1 |
| `value <n> makes rdonly_<t> pointer be out of bounds` | 19 | 19 | +0 |
| `invalid size of register spill` | 18 | 18 | +0 |
| `R<n> pointer arithmetic with >>= operator prohibited` | 17 | 17 | +0 |
| `arg#0 has unsupported set of tags` | 17 | 17 | +0 |
| `R<n> bitwise operator |= on pointer prohibited` | 16 | 16 | +0 |
| `misaligned access off (0x<n>; 0x<n>)+0 size 8` | 16 | 16 | +0 |
| `access beyond struct kref at off 0 size 8` | 15 | 15 | +0 |
| `infinite loop detected at insn <n>` | 17 | 13 | -4 |
| `invalid access to map value, value_size=7 off=7 size=1` | 14 | 14 | +0 |
| `invalid access to memory, mem_<t>=4 off=4 size=4` | 14 | 14 | +0 |
| `recursive call from btf_field_ranges() to btf_field_ranges()` | 15 | 12 | -3 |
| `invalid access to memory, mem_<t>=1 off=0 size=2` | 13 | 14 | +1 |
| `R<n> invalid mem access 'untrusted_btf_func'` | 11 | 16 | +5 |
| `access beyond struct refcount_struct at off 0 size 8` | 13 | 13 | +0 |
| `R<n> pointer |= pointer prohibited` | 13 | 13 | +0 |
| `invalid access to memory, mem_<t>=8 off=<n> size=8` | 13 | 13 | +0 |
| `arg#0 expected pointer to stack or const struct bpf_dynptr` | 13 | 13 | +0 |
| `cannot access ptr member name with moff 0 in struct aa_policy with off 0 size 4` | 13 | 12 | -1 |
| `invalid access to memory, mem_<t>=1 off=4 size=1` | 12 | 12 | +0 |
| `math between percpu_<t> pointer and register with unbounded min value is not allowed` | 12 | 12 | +0 |
| `R<n> is ptr_ invalid variable offset: off=0, var_off=(0x<n>; 0x<n>)` | 12 | 12 | +0 |
| `math between trusted_<t> pointer and <n> is not allowed` | 12 | 12 | +0 |
| `invalid access to memory, mem_<t>=<n> off=<n> size=2` | 12 | 12 | +0 |
| `access beyond struct (<t>) at off 0 size 8` | 11 | 12 | +1 |
| `R<n> is ptr_<t> invalid negative access: off=-4` | 13 | 9 | -4 |
| `cannot access ptr member next with moff 0 in struct list_head with off 0 size 4` | 10 | 11 | +1 |
| `program must be sleepable to call sleepable kfunc strncpy_from_user` | 10 | 10 | +0 |
| `R<n> pointer arithmetic with <<= operator prohibited` | 9 | 9 | +0 |
| `program must be sleepable to call sleepable kfunc check_zeroed_user` | 9 | 9 | +0 |
| `math between rdonly_mem pointer and register with unbounded min value is not allowed` | 9 | 9 | +0 |
| `recursive call from native_pointer_word() to native_pointer_word()` | 8 | 8 | +0 |
| `sleepable global function __htab_map_lookup_and_delete_batch() called in non-sleepable prog` | 8 | 8 | +0 |
| `invalid read from stack R<n> off=0 size=8` | 8 | 8 | +0 |
| `value <n> makes fp pointer be out of bounds` | 8 | 8 | +0 |
| `recursive call from replace() to resize()` | 8 | 8 | +0 |
| `arg#1 reference type('UNKNOWN (<t>)') candidate matching error: <n>` | 8 | 8 | +0 |
| `invalid access to memory, mem_<t>=2 off=2 size=1` | 7 | 7 | +0 |
| `access beyond struct spinlock at off 0 size 8` | 7 | 7 | +0 |
| `invalid access to memory, mem_<t>=1 off=<n> size=4` | 7 | 7 | +0 |
| `invalid access to memory, mem_<t>=9 off=9 size=1` | 7 | 7 | +0 |
| `math between mem_<t> pointer and <n> is not allowed` | 7 | 7 | +0 |
| `math between trusted_<t> pointer and register with unbounded min value is not allowed` | 7 | 7 | +0 |
| `invalid access to memory, mem_<t>=1 off=6 size=1` | 7 | 7 | +0 |
| `access beyond struct sock at off <n> size 8` | 7 | 7 | +0 |
| `invalid access to memory, mem_<t>=1 off=2 size=1` | 7 | 7 | +0 |
| `R<n> !read_ok` | 8 | 5 | -3 |
| `math between ptr_<t> pointer and register with unbounded min value is not allowed` | 6 | 6 | +0 |
| `R<n> pointer arithmetic on btf_func_or_null prohibited` | 6 | 6 | +0 |
| `invalid access to memory, mem_<t>=4 off=4 size=1` | 6 | 6 | +0 |
| `invalid access to memory, mem_<t>=1 off=8 size=8` | 6 | 6 | +0 |
| `R<n> invalid mem access 'rdonly_<t>'` | 6 | 6 | +0 |
| `invalid access to memory, mem_<t>=1 off=7 size=4` | 6 | 6 | +0 |
| `kernel function folio_mark_dirty args#0 expected pointer to STRUCT folio but R<n> has a pointer to STRUCT list_head` | 5 | 6 | +1 |
| `cannot access ptr member queuedata with moff 0 in struct request_queue with off 0 size 4` | 5 | 6 | +1 |
| `access beyond struct list_head at off <n> size 8` | 5 | 6 | +1 |
| `R<n> is ptr_<t> invalid variable offset: off=4, var_off=(0x<n>; 0x<n>)` | 5 | 5 | +0 |
| `value <n> makes percpu_<t> pointer be out of bounds` | 5 | 5 | +0 |
| `R<n> must be a rcu pointer` | 5 | 5 | +0 |
| `math between rdonly_mem pointer and <n> is not allowed` | 5 | 5 | +0 |
| `R<n> pointer ^= pointer prohibited` | 5 | 5 | +0 |
| `invalid access to memory, mem_<t>=8 off=<n> size=4` | 5 | 5 | +0 |
| `R<n> bitwise operator &= on pointer prohibited` | 5 | 5 | +0 |
| `invalid write to stack R<n> off=0 size=1` | 4 | 6 | +2 |
| `dereference of modified percpu_<t> ptr R<n> off=8 disallowed` | 0 | 10 | +10 |
| `R<n> is not a scalar` | 4 | 4 | +0 |
| `sleepable global function path_listxattrat() called in non-sleepable prog` | 4 | 4 | +0 |
| `R<n> pointer arithmetic on btf_func prohibited` | 4 | 4 | +0 |
| `invalid access to memory, mem_<t>=1 off=0 size=<n>` | 4 | 4 | +0 |
| `dereference of modified percpu_ptr_ ptr R<n> off=8 disallowed` | 4 | 4 | +0 |
| `sleepable global function path_removexattrat() called in non-sleepable prog` | 4 | 4 | +0 |
| `math between percpu_mem_or_null pointer and register with unbounded min value is not allowed` | 4 | 4 | +0 |
| `access beyond struct inode at off <n> size 8` | 4 | 4 | +0 |
| `access beyond struct sock at off <n> size 4` | 3 | 5 | +2 |
| `sleepable global function ethtool_rxnfc_copy_struct() called in non-sleepable prog` | 4 | 4 | +0 |
| `invalid access to memory, mem_<t>=1 off=6 size=4` | 4 | 4 | +0 |
| `invalid access to memory, mem_<t>=1 off=4 size=2` | 4 | 4 | +0 |
| `sleepable global function do_faccessat() called in non-sleepable prog` | 4 | 3 | -1 |
| `R<n> pointer &= pointer prohibited` | 4 | 3 | -1 |
| `cannot spill pointers to stack into stack frame of the caller` | 3 | 4 | +1 |
| `invalid access to memory, mem_<t>=3 off=3 size=1` | 3 | 3 | +0 |
| `invalid access to memory, mem_<t>=8 off=8 size=4` | 3 | 3 | +0 |
| `arg#0 expected pointer to map value or allocated object` | 3 | 3 | +0 |
| `access beyond struct bpf_map at off <n> size 4` | 3 | 3 | +0 |
| `sleepable global function path_setxattrat() called in non-sleepable prog` | 3 | 3 | +0 |
| `recursive call from __btf_scalar_region() to __btf_scalar_region()` | 3 | 3 | +0 |
| `program must be sleepable to call sleepable kfunc strnlen_user` | 3 | 3 | +0 |
| `access beyond struct page at off <n> size 4` | 3 | 3 | +0 |
| `sleepable global function do_fchmodat() called in non-sleepable prog` | 3 | 3 | +0 |
| `invalid access to memory, mem_<t>=8 off=8 size=1` | 3 | 3 | +0 |
| `invalid access to memory, mem_<t>=1 off=-1 size=1` | 3 | 3 | +0 |
| `access beyond struct hlist_node at off <n> size 4` | 3 | 3 | +0 |
| `access beyond struct tty_port at off <n> size 4` | 3 | 3 | +0 |
| `cannot return stack pointer to the caller` | 3 | 3 | +0 |
| `invalid read from stack off <n>+0 size 2` | 3 | 3 | +0 |
| `invalid access to memory, mem_<t>=6 off=6 size=1` | 3 | 3 | +0 |
| `arg#0 pointer type STRUCT xregs_state must point to scalar, or struct with scalar` | 3 | 3 | +0 |
| `program must be sleepable to call sleepable kfunc css_rstat_flush` | 3 | 3 | +0 |
| `recursive call from __skb_datagram_iter() to __skb_datagram_iter()` | 3 | 3 | +0 |
| `sleepable global function bpf_test_init() called in non-sleepable prog` | 3 | 3 | +0 |
| `cannot access ptr member dev with moff 0 in struct (<t>) with off 0 size 4` | 3 | 3 | +0 |
| `math between percpu_mem pointer and register with unbounded min value is not allowed` | 3 | 3 | +0 |
| `recursive call from free_ext_idx() to free_ext_idx()` | 3 | 3 | +0 |
| `sleepable global function path_getxattrat() called in non-sleepable prog` | 3 | 2 | -1 |
| `invalid access to memory, mem_<t>=1 off=0 size=4` | 2 | 3 | +1 |
| `arg#1 pointer type STRUCT msi_msg must point to scalar, or struct with scalar` | 2 | 2 | +0 |
| `arg#0 reference type('STRUCT console') is ambiguous` | 2 | 2 | +0 |
| `recursive call from operations_fields() to operations_fields()` | 2 | 2 | +0 |
| `sleepable global function futex2_setup_timeout() called in non-sleepable prog` | 2 | 2 | +0 |
| `arg#1 has pointer tag, but is not a pointer type` | 2 | 2 | +0 |
| `invalid access to memory, mem_<t>=9 off=<n> size=8` | 2 | 2 | +0 |
| `R<n> must be a known constant` | 2 | 2 | +0 |
| `variable percpu_<t> access var_off=(0x<n>; 0x<n>) disallowed` | 2 | 2 | +0 |
| `sleepable global function do_sys_openat2() called in non-sleepable prog` | 2 | 2 | +0 |
| `sleepable global function do_sys_poll() called in non-sleepable prog` | 2 | 2 | +0 |
| `sleepable global function copy_mnt_id_req() called in non-sleepable prog` | 2 | 2 | +0 |
| `access beyond struct fwnode_handle at off <n> size 8` | 2 | 2 | +0 |
| `kernel function save_fpregs_to_fpstate args#0 expected pointer to STRUCT fpu but R<n> has a pointer to STRUCT task_struct` | 2 | 2 | +0 |
| `sleepable global function __copy_siginfo_from_user() called in non-sleepable prog` | 2 | 2 | +0 |
| `recursive call from cell_layout.12741() to cell_layout.12741()` | 2 | 2 | +0 |
| `sleepable global function do_readlinkat() called in non-sleepable prog` | 2 | 2 | +0 |
| `access beyond struct timer_list at off <n> size 4` | 2 | 2 | +0 |
| `recursive call from cell_layout() to cell_layout()` | 2 | 2 | +0 |
| `dereference of modified mem_<t> ptr R<n> off=1 disallowed` | 2 | 2 | +0 |
| `recursive call from __btf_same_scalar_layout() to __btf_same_scalar_layout()` | 2 | 2 | +0 |
| `access beyond struct kobject at off <n> size 8` | 2 | 2 | +0 |
| `arg#0 pointer type STRUCT fpstate must point to scalar, or struct with scalar` | 2 | 2 | +0 |
| `cannot access ptr member module with moff 0 in struct (<t>) with off 0 size 4` | 2 | 2 | +0 |
| `recursive call from bpf_core_match_member() to bpf_core_match_member()` | 2 | 2 | +0 |
| `access beyond struct raw_spinlock at off 0 size 8` | 2 | 2 | +0 |
| `R<n> is ptr_<t> invalid negative access: off=-1` | 2 | 2 | +0 |
| `cannot access ptr member i_pipe with moff 0 in struct (<t>) with off 0 size 4` | 2 | 2 | +0 |
| `recursive call from eventfs_set_attrs() to eventfs_set_attrs()` | 2 | 2 | +0 |
| `sleepable global function vfs_open_tree() called in non-sleepable prog` | 2 | 2 | +0 |
| `R<n> unbounded memory access, use 'var &= const' or 'if (var < const)'` | 2 | 2 | +0 |
| `value <n> makes ptr_<t> pointer be out of bounds` | 2 | 2 | +0 |
| `arg#0 has pointer tag, but is not a pointer type` | 2 | 2 | +0 |
| `access beyond the end of member state (mend:4) in struct module with off 0 size 8` | 2 | 2 | +0 |
| `sleepable global function do_seccomp() called in non-sleepable prog` | 2 | 2 | +0 |
| `sleepable global function do_sched_setscheduler() called in non-sleepable prog` | 2 | 2 | +0 |
| `invalid write to stack R<n> off=0 size=4` | 2 | 2 | +0 |
| `sleepable global function __get_old_timespec32() called in non-sleepable prog` | 2 | 2 | +0 |
| `mem_<t> pointer offset <n> is not allowed` | 2 | 2 | +0 |
| `math between ptr_<t> pointer and <n> is not allowed` | 2 | 2 | +0 |
| `R<n> tried to subtract pointer from scalar` | 2 | 2 | +0 |
| `sleepable global function do_futimesat() called in non-sleepable prog` | 2 | 2 | +0 |
| `sleepable global function kfifo_copy_from_user() called in non-sleepable prog` | 2 | 2 | +0 |
| `access beyond struct work_struct at off <n> size 8` | 2 | 2 | +0 |
| `variable percpu_ptr_ access var_off=(0x<n>; 0x<n>) disallowed` | 2 | 2 | +0 |
| `sleepable global function simple_attr_write_xsigned() called in non-sleepable prog` | 2 | 2 | +0 |
| `sleepable global function copy_uabi_to_xstate() called in non-sleepable prog` | 2 | 2 | +0 |
| `R<n> min value is negative, either use unsigned or 'var &= const'` | 2 | 2 | +0 |
| `invalid access to memory, mem_<t>=7 off=7 size=1` | 2 | 2 | +0 |
| `sleepable global function policy_update() called in non-sleepable prog` | 2 | 2 | +0 |
| `sleepable global function copy_msghdr_from_user() called in non-sleepable prog` | 2 | 2 | +0 |
| `sleepable global function aa_simple_write_to_buffer() called in non-sleepable prog` | 2 | 2 | +0 |
| `sleepable global function ethtool_rxnfc_copy_from_user() called in non-sleepable prog` | 2 | 2 | +0 |
| `access beyond struct hlist_bl_node at off <n> size 4` | 2 | 2 | +0 |
| `sleepable global function ethtool_get_any_eeprom() called in non-sleepable prog` | 2 | 2 | +0 |
| `recursive call from __skb_splice_bits() to __skb_splice_bits()` | 2 | 2 | +0 |
| `R<n> is ptr_<t> invalid variable offset: off=-1, var_off=(0x<n>; 0x<n>)` | 2 | 2 | +0 |
| `invalid access to memory, mem_<t>=1 off=3 size=4` | 2 | 2 | +0 |
| `invalid access to memory, mem_<t>=1 off=9 size=4` | 2 | 2 | +0 |
| `recursive call from parse_probe_arg() to parse_probe_arg()` | 2 | 1 | -1 |
| `cannot access ptr member head with moff 0 in struct tty_bufhead with off 0 size 4` | 2 | 1 | -1 |
| `sleepable global function mem_<t>() called in non-sleepable prog` | 1 | 2 | +1 |
| `invalid access to memory, mem_<t>=1 off=<n> size=1` | 1 | 2 | +1 |
| `misaligned access off 0+<n> size 4` | 1 | 2 | +1 |
| `cannot access ptr member node with moff 0 in struct srcu_usage with off 0 size 4` | 1 | 2 | +1 |
| `sleepable global function bpf_raw_tp_link_attach() called in non-sleepable prog` | 1 | 2 | +1 |
| `cannot access ptr member next with moff 0 in struct (<t>) with off 0 size 4` | 2 | 1 | -1 |
| `cannot access ptr member next with moff 0 in struct hlist_node with off 0 size 4` | 1 | 2 | +1 |
| `cannot access ptr member subsys with moff 0 in struct css_set with off 0 size 4` | 1 | 2 | +1 |
| `access beyond struct device at off <n> size 8` | 0 | 3 | +3 |
| `recursive call from acpi_expose_nondev_subnodes() to acpi_expose_nondev_subnodes()` | 1 | 1 | +0 |
| `recursive call from emit_bpf_dispatcher() to emit_bpf_dispatcher()` | 1 | 1 | +0 |
| `sleepable global function copy_clone_args_from_user() called in non-sleepable prog` | 1 | 1 | +0 |
| `invalid access to memory, mem_<t>=4 off=8 size=4` | 1 | 1 | +0 |
| `Global function bpf_trace_run12() with <n> > 5 args. Buggy compiler.` | 1 | 1 | +0 |
| `arg#3 has pointer tag, but is not a pointer type` | 1 | 1 | +0 |
| `program must be sleepable to call sleepable kfunc bpf_iter_kmem_cache_next` | 1 | 1 | +0 |
| `sleepable global function __sys_bpf() called in non-sleepable prog` | 2 | 0 | -2 |
| `recursive call from bpf_native_classes() to bpf_native_classes()` | 1 | 1 | +0 |
| `program must be sleepable to call sleepable kfunc bpf_iter_kmem_cache_destroy` | 1 | 1 | +0 |
| `sleepable global function file_ioctl() called in non-sleepable prog` | 1 | 1 | +0 |
| `cannot access ptr member host with moff 0 in struct address_space with off 0 size 4` | 1 | 1 | +0 |
| `recursive call from pci_bus_distribute_available_resources() to pci_bus_distribute_available_resources()` | 1 | 1 | +0 |
| `invalid read from stack R<n> off=<n> size=8` | 1 | 1 | +0 |
| `invalid access to memory, mem_<t>=1 off=5 size=1` | 1 | 1 | +0 |
| `invalid access to memory, mem_<t>=2 off=5 size=1` | 1 | 1 | +0 |
| `recursive call from __release_child_resources() to __release_child_resources()` | 1 | 1 | +0 |
| `sleepable global function perf_copy_attr() called in non-sleepable prog` | 1 | 1 | +0 |
| `recursive call from __pci_bus_unlock() to __pci_bus_unlock()` | 1 | 1 | +0 |
| `recursive call from pci_bus_dump_resources() to pci_bus_dump_resources()` | 1 | 1 | +0 |
| `recursive call from acpi_tie_nondev_subnodes() to acpi_tie_nondev_subnodes()` | 1 | 1 | +0 |
| `invalid access to memory, mem_<t>=1 off=3 size=1` | 1 | 1 | +0 |
| `invalid access to memory, mem_<t>=5 off=5 size=1` | 1 | 1 | +0 |
| `recursive call from pcibios_allocate_rom_resources() to pcibios_allocate_rom_resources()` | 1 | 1 | +0 |
| `arg#0 pointer type STRUCT irq_data must point to scalar, or struct with scalar` | 1 | 1 | +0 |
| `recursive call from skb_copy_bits() to skb_copy_bits()` | 1 | 1 | +0 |
| `R<n> cannot write into rdonly_<t>` | 1 | 1 | +0 |
| `recursive call from __pci_walk_bus_reverse() to __pci_walk_bus_reverse()` | 1 | 1 | +0 |
| `recursive call from __pci_bus_lock() to __pci_bus_lock()` | 1 | 1 | +0 |
| `recursive call from acpi_untie_nondev_subnodes() to acpi_untie_nondev_subnodes()` | 1 | 1 | +0 |
| `recursive call from __fw_devlink_link_to_suppliers() to __fw_devlink_link_to_suppliers()` | 1 | 1 | +0 |
| `R<n> is ptr_<t> invalid variable offset: off=7, var_off=(0x<n>; 0x<n>)` | 1 | 1 | +0 |
| `access beyond struct perf_event at off <n> size 8` | 1 | 1 | +0 |
| `recursive call from __free_slab() to kfree()` | 1 | 1 | +0 |
| `rdonly_mem pointer offset <n> is not allowed` | 1 | 1 | +0 |
| `recursive call from __pci_walk_bus() to __pci_walk_bus()` | 1 | 1 | +0 |
| `recursive call from pci_bridge_d3_update() to pci_bridge_d3_update()` | 1 | 1 | +0 |
| `recursive call from pci_bus_allocate_resources() to pci_bus_allocate_resources()` | 1 | 1 | +0 |
| `recursive call from acpi_ex_do_debug_object() to acpi_ex_do_debug_object()` | 1 | 1 | +0 |
| `recursive call from acpi_ut_copy_eobject_to_iobject() to acpi_ut_copy_eobject_to_iobject()` | 1 | 1 | +0 |
| `recursive call from put_ctx() to put_ctx()` | 1 | 1 | +0 |
| `access beyond struct sigqueue at off <n> size 4` | 1 | 1 | +0 |
| `invalid access to memory, mem_<t>=<n> off=-8 size=4` | 1 | 1 | +0 |
| `invalid read from stack R<n> off=0 size=4` | 1 | 1 | +0 |
| `mem pointer offset <n> is not allowed` | 1 | 1 | +0 |
| `recursive call from pci_bus_allocate_dev_resources() to pci_bus_allocate_dev_resources()` | 1 | 1 | +0 |
| `recursive call from pci_vc_do_save_buffer() to pci_vc_do_save_buffer()` | 1 | 1 | +0 |
| `recursive call from acpi_destroy_nondev_subnodes() to acpi_destroy_nondev_subnodes()` | 1 | 1 | +0 |
| `recursive call from __fw_devlink_relax_cycles() to __fw_devlink_relax_cycles()` | 1 | 1 | +0 |
| `recursive call from pcibios_allocate_bus_resources() to pcibios_allocate_bus_resources()` | 1 | 1 | +0 |
| `access beyond struct irq_work at off <n> size 4` | 1 | 1 | +0 |
| `recursive call from btf_find_field_one() to btf_find_struct_field()` | 1 | 1 | +0 |
| `recursive call from entry_free() to entry_free()` | 1 | 1 | +0 |
| `access beyond struct device at off <n> size 4` | 1 | 1 | +0 |
| `recursive call from pcibios_allocate_resources() to pcibios_allocate_resources()` | 1 | 1 | +0 |
| `invalid access to memory, mem_<t>=8 off=8 size=2` | 1 | 1 | +0 |
| `recursive call from __irq_domain_activate_irq() to __irq_domain_activate_irq()` | 1 | 1 | +0 |
| `recursive call from clobber_stack_argument() to clobber_stack_argument()` | 1 | 1 | +0 |
| `sleepable global function ioctl_preallocate() called in non-sleepable prog` | 1 | 1 | +0 |
| `recursive call from kernfs_put() to kernfs_put()` | 1 | 1 | +0 |
| `recursive call from pci_bus_add_devices() to pci_bus_add_devices()` | 1 | 1 | +0 |
| `recursive call from device_is_dependent() to device_is_dependent()` | 1 | 1 | +0 |
| `recursive call from do_clear_cpu_cap() to do_clear_cpu_cap()` | 1 | 1 | +0 |
| `recursive call from __bpf_core_types_match() to __bpf_core_types_match()` | 1 | 1 | +0 |
| `sleepable global function copy_strings() called in non-sleepable prog` | 1 | 1 | +0 |
| `arg#0 pointer type STRUCT ns_common must point to scalar, or struct with scalar` | 1 | 1 | +0 |
| `recursive call from set_pcie_cxl() to set_pcie_cxl()` | 1 | 1 | +0 |
| `recursive call from pci_enable_bridge() to pci_enable_bridge()` | 1 | 1 | +0 |
| `arg#1 reference type('STRUCT irq_info') is ambiguous` | 1 | 1 | +0 |
| `invalid read from stack R<n> off=8 size=4` | 1 | 1 | +0 |
| `math between percpu_mem pointer and <n> is not allowed` | 1 | 1 | +0 |
| `Global function next_tgid() return value not void or scalar. Only those are supported.` | 1 | 1 | +0 |
| `arg#1 reference type('STRUCT console') is ambiguous` | 1 | 1 | +0 |
| `recursive call from pci_stop_bus_device() to pci_stop_bus_device()` | 1 | 1 | +0 |
| `recursive call from pci_bus_release_bridge_resources() to pci_bus_release_bridge_resources()` | 1 | 1 | +0 |
| `access beyond the end of member id (mend:4) in struct cacheinfo with off 0 size 8` | 1 | 1 | +0 |
| `cannot access ptr member next with moff 0 in struct callback_head with off 0 size 4` | 1 | 1 | +0 |
| `invalid access to memory, mem_<t>=8 off=1 size=8` | 1 | 1 | +0 |
| `invalid access to memory, mem_<t>=4 off=<n> size=8` | 1 | 1 | +0 |
| `recursive call from pci_bus_max_busnr() to pci_bus_max_busnr()` | 1 | 1 | +0 |
| `recursive call from __pci_bus_assign_resources() to __pci_bus_assign_resources()` | 1 | 1 | +0 |
| `recursive call from __fw_devlink_pickup_dangling_consumers() to __fw_devlink_pickup_dangling_consumers()` | 1 | 1 | +0 |
| `recursive call from __sprint_symbol() to vsnprintf()` | 1 | 1 | +0 |
| `invalid read from stack R<n> off=<n> size=<n>` | 1 | 1 | +0 |
| `sleepable global function do_semtimedop() called in non-sleepable prog` | 1 | 1 | +0 |
| `recursive call from btf_find_by_name_kind() to btf_find_by_name_kind()` | 1 | 1 | +0 |
| `access beyond struct bpf_map at off <n> size 8` | 1 | 1 | +0 |
| `recursive call from nested_table_free() to nested_table_free()` | 1 | 1 | +0 |
| `recursive call from genradix_free_recurse() to genradix_free_recurse()` | 1 | 1 | +0 |
| `recursive call from pci_remove_bus_device() to pci_remove_bus_device()` | 1 | 1 | +0 |
| `recursive call from pci_bus_resettable() to pci_bus_resettable()` | 1 | 1 | +0 |
| `recursive call from pci_do_find_bus() to pci_do_find_bus()` | 1 | 1 | +0 |
| `recursive call from acpi_hide_nondev_subnodes() to acpi_hide_nondev_subnodes()` | 1 | 1 | +0 |
| `invalid variable-offset write to stack R<n> var_off=(0x<n>; 0x<n>) off=0 size=8` | 1 | 1 | +0 |
| `recursive call from device_reorder_to_tail() to device_reorder_to_tail()` | 1 | 1 | +0 |
| `recursive call from fwnode_graph_get_next_endpoint() to fwnode_graph_get_next_endpoint()` | 1 | 1 | +0 |
| `Global function format_decode() return value not void or scalar. Only those are supported.` | 1 | 1 | +0 |
| `R<n> pointer arithmetic on trusted_btf_func_or_null prohibited` | 1 | 1 | +0 |
| `dereference of modified percpu_ptr_ ptr R<n> off=<n> disallowed` | 1 | 1 | +0 |
| `invalid access to memory, mem_<t>=4 off=8 size=8` | 1 | 1 | +0 |
| `recursive call from ring_buffer_wake_waiters() to ring_buffer_wake_waiters()` | 1 | 1 | +0 |
| `recursive call from __btf_type_is_scalar_struct() to __btf_type_is_scalar_struct()` | 1 | 1 | +0 |
| `invalid access to memory, mem_<t>=<n> off=0 size=<n>` | 1 | 1 | +0 |
| `recursive call from __bpf_core_types_are_compat() to __bpf_core_types_are_compat()` | 1 | 1 | +0 |
| `invalid variable-offset write to stack R<n> var_off=(0x<n>; 0x<n>) off=0 size=2` | 1 | 1 | +0 |
| `recursive call from __pci_bus_trylock() to __pci_bus_trylock()` | 1 | 1 | +0 |
| `invalid access to memory, mem_<t>=8 off=4 size=8` | 1 | 1 | +0 |
| `recursive call from __change_page_attr_set_clr() to __change_page_attr_set_clr()` | 1 | 1 | +0 |
| `invalid read from stack R<n> off=8 size=1` | 1 | 1 | +0 |
| `recursive call from btf_native_scalar_storage() to btf_native_scalar_storage()` | 1 | 1 | +0 |
| `recursive call from btf_integer_return_mask() to btf_integer_return_mask()` | 1 | 1 | +0 |
| `invalid access to memory, mem_<t>=2 off=3 size=1` | 1 | 1 | +0 |
| `cannot access ptr member root with moff 0 in struct anon_vma with off 0 size 4` | 1 | 1 | +0 |
| `recursive call from pci_bus_save_and_disable_locked() to pci_bus_save_and_disable_locked()` | 1 | 1 | +0 |
| `recursive call from pci_bus_get_depth() to pci_bus_get_depth()` | 1 | 1 | +0 |
| `recursive call from fw_devlink_purge_absent_suppliers() to fw_devlink_purge_absent_suppliers()` | 1 | 1 | +0 |
| `invalid access to memory, mem_<t>=8 off=-8 size=8` | 1 | 1 | +0 |
| `invalid read from stack R<n> off=<n> size=2` | 1 | 1 | +0 |
| `invalid access to memory, mem_<t>=1 off=8 size=4` | 1 | 1 | +0 |
| `trusted_ptr_ pointer offset <n> is not allowed` | 1 | 1 | +0 |
| `arg#2 has pointer tag, but is not a pointer type` | 1 | 1 | +0 |
| `recursive call from eventfs_remove_rec() to eventfs_remove_rec()` | 1 | 1 | +0 |
| `recursive call from pci_bus_restore_locked() to pci_bus_restore_locked()` | 1 | 1 | +0 |
| `recursive call from pci_root_bus_distribute_available_resources() to pci_root_bus_distribute_available_resources()` | 1 | 1 | +0 |
| `recursive call from fw_devlink_parse_fwtree() to fw_devlink_parse_fwtree()` | 1 | 1 | +0 |
| `recursive call from ext4_free_branches() to ext4_free_branches()` | 1 | 1 | +0 |
| `cannot access ptr member t_journal with moff 0 in struct transaction_s with off 0 size 4` | 1 | 1 | +0 |
| `R<n> invalid mem access 'btf_func'` | 1 | 1 | +0 |
| `recursive call from ovl_workdir_cleanup() to ovl_workdir_cleanup()` | 1 | 1 | +0 |
| `recursive call from skb_store_bits() to skb_store_bits()` | 1 | 1 | +0 |
| `arg#0 pointer type STRUCT prog_test_ref_kfunc must point to scalar, or struct with scalar` | 1 | 1 | +0 |
| `arg#0 reference type('UNKNOWN (<t>)') candidate matching error: <n>` | 1 | 1 | +0 |
| `access beyond struct sk_buff at off <n> size 4` | 1 | 1 | +0 |
| `recursive call from find_css_set() to find_css_set()` | 1 | 1 | +0 |
| `cannot access ptr member ops with moff 0 in struct fsnotify_group with off 0 size 4` | 1 | 1 | +0 |
| `invalid access to memory, mem_<t>=2 off=4 size=4` | 1 | 1 | +0 |
| `recursive call from __aafs_profile_rmdir() to __aafs_profile_rmdir()` | 1 | 1 | +0 |
| `recursive call from ___pskb_trim() to ___pskb_trim()` | 1 | 1 | +0 |
| `recursive call from put_css_set_locked() to put_css_set_locked()` | 1 | 1 | +0 |
| `access beyond struct cgroup_subsys_state at off <n> size 8` | 1 | 1 | +0 |
| `recursive call from __netdev_update_features() to __netdev_update_features()` | 1 | 1 | +0 |
| `invalid access to memory, mem_<t>=<n> off=-2 size=1` | 1 | 1 | +0 |
| `R<n> is ptr_<t> invalid variable offset: off=2, var_off=(0x<n>; 0x<n>)` | 1 | 1 | +0 |
| `cannot access ptr member prev with moff 8 in struct list_head with off 8 size 4` | 1 | 1 | +0 |
| `access beyond struct percpu_ref at off <n> size 4` | 1 | 1 | +0 |
| `recursive call from __aa_labelset_update_subtree() to __aa_labelset_update_subtree()` | 1 | 1 | +0 |
| `invalid access to map value, value_size=1 off=1 size=1` | 1 | 1 | +0 |
| `cannot access ptr member dev with moff 0 in struct in_device with off 0 size 4` | 1 | 1 | +0 |
| `recursive call from resize() to replace()` | 1 | 1 | +0 |
| `R<n> is ptr_ invalid negative access: off=-8` | 1 | 1 | +0 |
| `recursive call from __aafs_profile_mkdir() to __aafs_profile_mkdir()` | 1 | 1 | +0 |
| `recursive call from __skb_to_sgvec() to __skb_to_sgvec()` | 1 | 1 | +0 |
| `Global function rtnl_fill_ifinfo() with <n> > 5 args. Buggy compiler.` | 1 | 1 | +0 |
| `recursive call from update_children() to update_children()` | 1 | 1 | +0 |
| `R<n> is ptr_<t> invalid variable offset: off=1, var_off=(0x<n>; 0x<n>)` | 1 | 1 | +0 |
| `recursive call from skb_copy_and_csum_bits() to skb_copy_and_csum_bits()` | 1 | 1 | +0 |
| `recursive call from skb_dump() to skb_dump()` | 1 | 1 | +0 |
| `recursive call from skb_copy_datagram_from_iter() to skb_copy_datagram_from_iter()` | 1 | 1 | +0 |
| `invalid access to memory, mem_<t>=4 off=8 size=1` | 1 | 1 | +0 |
| `invalid write to stack R<n> off=7 size=1` | 1 | 1 | +0 |
| `recursive call from unix_release_sock() to unix_release_sock()` | 1 | 1 | +0 |
| `cannot access ptr member cgroup with moff 0 in struct cgroup_subsys_state with off 0 size 4` | 1 | 1 | +0 |
| `R<n> invalid mem access 'percpu_untrusted_ptr_or_null_'` | 1 | 1 | +0 |
| `recursive call from __aafs_ns_rmdir() to __aafs_ns_rmdir()` | 1 | 1 | +0 |
| `recursive call from __pskb_pull_tail() to __pskb_pull_tail()` | 1 | 1 | +0 |
| `recursive call from skb_checksum() to skb_checksum()` | 1 | 1 | +0 |
| `recursive call from netif_get_port_parent_id() to netif_get_port_parent_id()` | 1 | 1 | +0 |
| `invalid access to memory, mem_<t>=2 off=<n> size=8` | 1 | 1 | +0 |
| `arg#0 pointer type STRUCT folio must point to scalar, or struct with scalar` | 1 | 1 | +0 |
| `recursive call from __aafs_ns_mkdir() to __aafs_ns_mkdir()` | 1 | 1 | +0 |
| `recursive call from entry_create_dir() to entry_create_dir()` | 1 | 1 | +0 |
| `recursive call from entry_remove_dir() to entry_remove_dir()` | 1 | 1 | +0 |
| `invalid access to memory, mem_<t>=4 off=4 size=2` | 1 | 1 | +0 |
| `recursive call from pskb_carve() to pskb_carve()` | 1 | 1 | +0 |
| `recursive call from __seccomp_filter() to __seccomp_filter()` | 1 | 1 | +0 |
| `access beyond struct cgroup_subsys_state at off <n> size 4` | 1 | 1 | +0 |
| `recursive call from __replace_profile() to __replace_profile()` | 1 | 1 | +0 |
| `R<n> is ptr_<t> invalid negative access: off=-3` | 2 | 0 | -2 |
| `invalid variable-offset read from stack R<n> var_off=(0x<n>; 0x<n>) off=0 size=8` | 1 | 1 | +0 |
| `cannot access ptr member net with moff 0 in struct (<t>) with off 0 size 4` | 1 | 1 | +0 |
| `invalid access to memory, mem_<t>=<n> off=-8 size=8` | 1 | 1 | +0 |
| `invalid access to memory, mem_<t>=6 off=-8 size=8` | 1 | 1 | +0 |
| `recursive call from ep_loop_check_proc() to ep_loop_check_proc()` | 1 | 1 | +0 |
| `recursive call from ep_get_upwards_depth_proc() to ep_get_upwards_depth_proc()` | 1 | 1 | +0 |
| `recursive call from drop_sysctl_table() to drop_sysctl_table()` | 1 | 1 | +0 |
| `recursive call from reverse_path_check_proc() to reverse_path_check_proc()` | 1 | 1 | +0 |
| `recursive call from xlate_dir() to xlate_dir()` | 1 | 1 | +0 |
| `recursive call from sysctl_print_dir() to sysctl_print_dir()` | 1 | 1 | +0 |
| `invalid access to memory, mem_<t>=1 off=5 size=8` | 1 | 1 | +0 |
| `recursive call from insert_header() to insert_header()` | 1 | 1 | +0 |
| `access beyond struct callback_head at off <n> size 8` | 1 | 1 | +0 |
| `cannot access ptr member pprev with moff 8 in struct hlist_node with off 8 size 4` | 1 | 1 | +0 |
| `R<n> is ptr_<t> invalid negative access: off=-6` | 1 | 0 | -1 |
| `R<n> is ptr_<t> invalid negative access: off=-2` | 1 | 0 | -1 |
| `sleepable global function wants_mount_setattr() called in non-sleepable prog` | 1 | 0 | -1 |
| `invalid write to stack R<n> off=0 size=8` | 1 | 0 | -1 |
| `R<n> is ptr_<t> invalid negative access: off=-7` | 0 | 1 | +1 |
| `access beyond struct uart_port at off <n> size 4` | 0 | 1 | +1 |
| `recursive call from __pci_bus_size_bridges() to __pci_bus_size_bridges()` | 0 | 1 | +1 |
| `dereference of modified percpu_<t> ptr R<n> off=1 disallowed` | 0 | 1 | +1 |
| `R<n> invalid mem access 'btf_func_or_null'` | 0 | 1 | +1 |
| `recursive call from netif_disable_lro() to netif_disable_lro()` | 0 | 1 | +1 |
