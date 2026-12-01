# Check 3244 (memcached): both programs accepted

Job 3244 (producer 3241) ran the normal guest check after inet_accept reached rc_ready (kernel fault in 3224/3225/3227 gone). Return code 0; verdicts in verifications.json.gz.

inet_accept verified, verification time 189561 usec stack depth 64+40 processed 203744 insns (limit 32000000) max_states_per_insn 6 total_states 2723 peak_states 897 mark_read 0 

tcp_close verified, verification time 14755 usec stack depth 8 processed 55 insns (limit 32000000) max_states_per_insn 0 total_states 5 peak_states 5 mark_read 0 

The kernel fault of the previous round is explained by an unseen map-helper call in rc_ready; with the callback body reachable from inet_accept the same programs load and pass bpf_do_misc_fixups. Raw run: T/raw/verifyfast-20261201/reach-memcached-check.
