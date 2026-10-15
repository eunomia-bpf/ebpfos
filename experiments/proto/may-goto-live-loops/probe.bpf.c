// SPDX-License-Identifier: GPL-2.0-only
#include <linux/bpf.h>
#include <bpf/bpf_helpers.h>
typedef unsigned long long U64;
struct Counters { U64 calls,errors,exhausted,reads,edges,max_edges,last_expected,last_actual; };
struct State { U64 reads,edges,exhausted,faults; };
struct { __uint(type,BPF_MAP_TYPE_PERCPU_ARRAY); __uint(max_entries,4); __type(key,unsigned); __type(value,struct Counters); } counters SEC(".maps");
unsigned enabled,shadow;
__attribute__((noinline)) U64 read_byte(U64 address,struct State *state) { unsigned char byte=0;if(!state)return 0; state->reads++; if(bpf_probe_read_kernel(&byte,1,(void *)address))state->faults++; return byte; }
extern U64 source_0(U64,U64,U64,struct State*);
extern U64 source_1(U64,U64,U64,struct State*);
extern U64 source_2(U64,U64,U64,struct State*);
extern U64 source_3(U64,U64,U64,struct State*);

struct Key{U64 thread;unsigned site,padding;};
struct Args{U64 a,b,c;};
struct {__uint(type,BPF_MAP_TYPE_HASH);__uint(max_entries,8192);__type(key,struct Key);__type(value,struct Args);} arguments SEC(".maps");
#define ENTRY(ID,NAME,NARGS,EXPECTED) \
SEC("kprobe/" #NAME) int entry_##NAME(U64 *regs){if(!enabled)return 0;struct Key key={bpf_get_current_pid_tgid(),ID,0};struct Args args={regs[14],regs[13],regs[12]};bpf_map_update_elem(&arguments,&key,&args,BPF_ANY);return 0;} \
SEC("kretprobe/" #NAME) int exit_##NAME(U64 *regs){ \
 if(!enabled)return 0;struct Key pair={bpf_get_current_pid_tgid(),ID,0};struct Args *saved=bpf_map_lookup_elem(&arguments,&pair);if(!saved)return 0;struct Args args=*saved;bpf_map_delete_elem(&arguments,&pair); \
 unsigned key=ID;struct Counters *out=bpf_map_lookup_elem(&counters,&key);if(!out)return 0; \
 out->calls++; if(!shadow)return 0; struct State state={}; U64 actual=source_##ID(args.a,args.b,NARGS==3?args.c:0,&state);U64 expected=(EXPECTED); \
 out->reads+=state.reads;out->edges+=state.edges;out->exhausted+=state.exhausted;if(state.edges>out->max_edges)out->max_edges=state.edges; \
 if(state.exhausted || state.faults || actual!=expected){out->errors++;out->last_expected=expected;out->last_actual=actual;}return 0; }
ENTRY(0,strnlen,2,regs[10])
ENTRY(1,strcmp,2,(unsigned)regs[10])
ENTRY(2,strncmp,3,(unsigned)regs[10])
ENTRY(3,strlen,1,regs[10])
char LICENSE[] SEC("license")="GPL";
