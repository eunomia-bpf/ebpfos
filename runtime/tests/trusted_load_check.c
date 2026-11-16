// SPDX-License-Identifier: GPL-2.0-only
#define _GNU_SOURCE
#include <bpf/bpf.h>
#include <bpf/btf.h>
#include <bpf/libbpf.h>
#include <linux/bpf.h>
#include <linux/btf.h>
#include <sys/syscall.h>
#include <sys/wait.h>
#include <unistd.h>
#include <fcntl.h>
#include <errno.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

#define I(C, D, S, O, V) { .code=(C), .dst_reg=(D), .src_reg=(S), .off=(O), .imm=(V) }
#define COMPONENT (BPF_F_SLEEPABLE | BPF_F_EBPFOS_COMPONENT)
static FILE *checks;
static int held[8], held_count;

static void check(const char *name, int passed)
{
 fprintf(checks, "%s,%d\n", name, !!passed);fflush(checks);
 if (!passed) {fprintf(stderr,"%s: errno=%d (%s)\n",name,errno,strerror(errno));exit(1);}
}

static int load_options(const char *name, const struct bpf_insn *insns, size_t count,
                        struct bpf_prog_load_opts *options)
{
 char log[65536] = {};
 options->log_level=2;options->log_buf=log;options->log_size=sizeof(log);
 int fd=bpf_prog_load(BPF_PROG_TYPE_SYSCALL,name,"GPL",insns,count,options);
 int saved_errno=errno;
 char path[128];snprintf(path,sizeof(path),"/output/%s.log",name);
 FILE *out=fopen(path,"w");if(out){fputs(log,out);fclose(out);}
 errno=saved_errno;return fd;
}

static int load(const char *name, const struct bpf_insn *insns, size_t count,
                unsigned flags, const uint32_t *frames, unsigned nframes)
{
 struct bpf_prog_load_opts options = {
  .sz=sizeof(options), .prog_flags=flags,
  .trusted_stack_sizes=frames, .trusted_stack_size_cnt=nframes,
 };
 return load_options(name,insns,count,&options);
}

/* The same known branch, unvisited arm and no-op are submitted three times.
 * Ordinary BPF keeps its normal optimizer, which drops the no-op. A compiled
 * definition - the component flag, which the image sets on every definition it
 * carries - keeps its own instructions whether or not the compiler's
 * native-frame tag is present: verifier facts never rewrite a compiled kernel
 * definition (docs/design/changes.md, 2026-11-14). There are no
 * native-sequence markers or privileged instructions here.
 */
static void check_instruction_preservation(void)
{
 const struct bpf_insn code[]={
  I(BPF_ALU64|BPF_MOV|BPF_K,0,0,0,1),
  I(BPF_JMP|BPF_JEQ|BPF_K,0,0,1,1),
  I(BPF_ALU64|BPF_MOV|BPF_K,0,0,0,2),
  I(BPF_JMP|BPF_JA,0,0,0,0),
  I(BPF_JMP|BPF_EXIT,0,0,0,0)};
 /* The three arms differ only in the component flag and the frame tag, so a
  * difference between their readbacks is those two facts' own. */
 static const struct {const char *name, *load, *kept;unsigned flags, frame, preserved;} arms[]={
  {"ordinary_opt","ordinary_branch_load","ordinary_optimizer_retained",BPF_F_SLEEPABLE,0,0},
  {"compiled_component","compiled_component_load","compiled_component_instructions_preserved",COMPONENT,0,1},
  {"frame_kept","native_frame_load","native_frame_instructions_preserved",COMPONENT,1,1},
 };

 for(unsigned arm=0;arm<sizeof(arms)/sizeof(arms[0]);arm++) {
  const char *name=arms[arm].name;
  struct btf *types=btf__new_empty();
  check("preservation_btf",types && !libbpf_get_error(types));
  int integer=btf__add_int(types,"int",4,BTF_INT_SIGNED);
  check("preservation_integer",integer>0);
  int proto=btf__add_func_proto(types,integer);
  check("preservation_prototype",proto>0);
  int function=btf__add_func(types,name,BTF_FUNC_GLOBAL,proto);
  check("preservation_function",function>0);
  if(arms[arm].frame)check("preservation_frame_tag",
    btf__add_decl_tag(types,"bpf:stack-args:0:0:0:8",function,-1)>0);
  check("preservation_btf_load",!btf__load_into_kernel(types));
  struct bpf_func_info fn={.type_id=function};
  struct bpf_prog_load_opts options={.sz=sizeof(options),.prog_flags=arms[arm].flags,
    .prog_btf_fd=btf__fd(types),.func_info=&fn,.func_info_cnt=1,
    .func_info_rec_size=sizeof(fn)};
  int fd=load_options(name,code,sizeof(code)/sizeof(code[0]),&options);
  check(arms[arm].load,fd>=0);
  struct bpf_prog_info info={};uint32_t bytes=sizeof(info);
  check("preservation_program_info",!bpf_prog_get_info_by_fd(fd,&info,&bytes));
  check("preservation_verified",info.tier==BPF_PROG_TIER_VERIFIED && info.verified_insns>0);
  uint32_t length=info.xlated_prog_len;
  struct bpf_insn translated[sizeof(code)/sizeof(code[0])];
  check("preservation_readback_size",length>0 && length<=sizeof(translated));
  memset(&info,0,sizeof(info));bytes=sizeof(info);
  info.xlated_prog_len=sizeof(translated);info.xlated_prog_insns=(uintptr_t)translated;
  check("preservation_readback",!bpf_prog_get_info_by_fd(fd,&info,&bytes));
  printf("instruction-preservation %s submitted=%zu translated=%u\n",
    name,sizeof(code),info.xlated_prog_len);
  if(arms[arm].preserved)check(arms[arm].kept,
    info.xlated_prog_len==sizeof(code) && !memcmp(translated,code,sizeof(code)));
  else check(arms[arm].kept,info.xlated_prog_len<sizeof(code));
  close(fd);btf__free(types);
 }
 /* A proof-only call contract must not escape to an ordinary helper. The
  * native-frame arm makes R12 a valid register, then the helper kills it.
  */
 struct bpf_insn helper_code[]={
  I(BPF_ALU64|BPF_MOV|BPF_K,12,0,0,7),
  I(BPF_JMP|BPF_CALL,0,0,0,BPF_FUNC_get_prandom_u32),
  I(BPF_ALU64|BPF_MOV|BPF_X,0,12,0,0),
  I(BPF_JMP|BPF_EXIT,0,0,0,0)};
 struct btf *types=btf__new_empty();
 check("ordinary_helper_btf",types && !libbpf_get_error(types));
 int integer=btf__add_int(types,"int",4,BTF_INT_SIGNED);
 int proto=btf__add_func_proto(types,integer);
 int function=btf__add_func(types,"ordinary_helper",BTF_FUNC_GLOBAL,proto);
 check("ordinary_helper_frame_tag",function>0 &&
   btf__add_decl_tag(types,"bpf:stack-args:0:0:0:8",function,-1)>0);
 check("ordinary_helper_btf_load",!btf__load_into_kernel(types));
 struct bpf_func_info fn={.type_id=function};
 struct bpf_prog_load_opts options={.sz=sizeof(options),.prog_flags=COMPONENT,
   .prog_btf_fd=btf__fd(types),.func_info=&fn,.func_info_cnt=1,
   .func_info_rec_size=sizeof(fn)};
 int fd=load_options("ordinary_helper",helper_code,
   sizeof(helper_code)/sizeof(helper_code[0]),&options);
 check("ordinary_helper_still_clobbers",fd<0 && errno==EACCES);
 FILE *log=fopen("/output/ordinary_helper.log","r");char diagnostic[65536]={};
 if(log){fread(diagnostic,1,sizeof(diagnostic)-1,log);fclose(log);}
 check("ordinary_helper_R12_diagnostic",strstr(diagnostic,"R12 !read_ok")!=NULL);
 /* An ordinary Native call takes the same prototype branch as a temporary
  * proof service, but has no descriptor mask. It must still clobber ARG6. */
 struct btf *vmlinux=btf__load_vmlinux_btf();
 check("ordinary_native_btf",vmlinux && !libbpf_get_error(vmlinux));
 int native_id=btf__find_by_name_kind(vmlinux,"native_sched_clock",BTF_KIND_FUNC);
 check("ordinary_native_function",native_id>0);
 helper_code[1].src_reg=BPF_PSEUDO_KFUNC_CALL;
 helper_code[1].imm=native_id;
 fd=load_options("ordinary_native",helper_code,
   sizeof(helper_code)/sizeof(helper_code[0]),&options);
 check("ordinary_native_still_clobbers",fd<0 && errno==EACCES);
 log=fopen("/output/ordinary_native.log","r");memset(diagnostic,0,sizeof(diagnostic));
 if(log){fread(diagnostic,1,sizeof(diagnostic)-1,log);fclose(log);}
 check("ordinary_native_R12_diagnostic",strstr(diagnostic,"R12 !read_ok")!=NULL);
 check("ordinary_native_prototype_path",strstr(diagnostic,"relies on verifier option C")!=NULL);
 btf__free(vmlinux);
 btf__free(types);
}

static void inspect(int fd, unsigned tier)
{
 struct bpf_prog_info info={};uint32_t size=sizeof(info);
 check("program_info",!bpf_prog_get_info_by_fd(fd,&info,&size));
 check("program_tier",info.tier==tier);
 if(tier!=BPF_PROG_TIER_NATIVE)check("jit_prepared",info.jited_prog_len>0);
 if(tier==BPF_PROG_TIER_TRUSTED)check("no_safety_proof",info.verified_insns==0);
 if(tier==BPF_PROG_TIER_VERIFIED)check("ordinary_proof",info.verified_insns>0);
 held[held_count++]=fd;
}

static void run(int fd, uint64_t input, unsigned expected)
{
 struct bpf_test_run_opts options={.sz=sizeof(options),.ctx_in=&input,.ctx_size_in=sizeof(input)};
 check("execute",!bpf_prog_test_run_opts(fd,&options));
 check("return_value",options.retval==expected);
}

int main(int argc, char **argv)
{
 checks=fopen("/output/trusted-load.csv","w");if(!checks)return 1;
 fputs("check,passed\n",checks);
 if(argc==2 && !strcmp(argv[1],"--instruction-preservation-only")) {
  check_instruction_preservation();fclose(checks);return 0;
 }
 const uint32_t zero[]={0}, two[]={0,0}, stack[]={8};
 struct bpf_insn constant[]={I(BPF_ALU64|BPF_MOV|BPF_K,0,0,0,42),I(BPF_JMP|BPF_EXIT,0,0,0,0)};
 int fd=load("w1_verified",constant,2,COMPONENT,NULL,0);
 check("verified_load",fd>=0);inspect(fd,BPF_PROG_TIER_VERIFIED);run(fd,0,42);
 fd=load("w1_trusted",constant,2,COMPONENT|BPF_F_TRUSTED_KERNEL,zero,1);
 check("trusted_load",fd>=0);inspect(fd,BPF_PROG_TIER_TRUSTED);run(fd,0,42);

 // Native C recursion needs call fixups, but no termination/stack proof.
 struct bpf_insn recursive[]={
  I(BPF_LDX|BPF_DW|BPF_MEM,1,1,0,0),
  I(BPF_JMP|BPF_CALL,0,BPF_PSEUDO_CALL,0,1),
  I(BPF_JMP|BPF_EXIT,0,0,0,0),
  I(BPF_ALU64|BPF_MOV|BPF_K,0,0,0,0),
  I(BPF_JMP|BPF_JEQ|BPF_K,1,0,3,0),
  I(BPF_ALU64|BPF_SUB|BPF_K,1,0,0,1),
  I(BPF_JMP|BPF_CALL,0,BPF_PSEUDO_CALL,0,-4),
  I(BPF_ALU64|BPF_ADD|BPF_K,0,0,0,1),
  I(BPF_JMP|BPF_EXIT,0,0,0,0)};
 fd=load("w4_recursive_v",recursive,9,COMPONENT,NULL,0);
 check("ordinary_recursion_rejected",fd<0);
 fd=load("w4_recursive_t",recursive,9,COMPONENT|BPF_F_TRUSTED_KERNEL,two,2);
 check("trusted_recursion_fixup",fd>=0);inspect(fd,BPF_PROG_TIER_TRUSTED);
 run(fd,0,0);run(fd,13,13);

 if(argc==2 && !strcmp(argv[1],"--recursion-only")) {
  check("bpftool_inspection",system("/bpftool -j prog show > /output/tiers.json")==0);
  for(int i=0;i<held_count;i++)close(held[i]);
  fclose(checks);return 0;
 }

 // The ordinary verifier cannot establish this input's loop-work bound.
 // Trusted execution uses deliberately small, valid inputs, as native code.
 struct bpf_insn loop[]={
  I(BPF_LDX|BPF_DW|BPF_MEM,2,1,0,0),I(BPF_ALU64|BPF_MOV|BPF_K,0,0,0,0),
  I(BPF_JMP|BPF_JEQ|BPF_K,2,0,3,0),I(BPF_ALU64|BPF_ADD|BPF_X,0,2,0,0),
  I(BPF_ALU64|BPF_SUB|BPF_K,2,0,0,1),I(BPF_JMP|BPF_JNE|BPF_K,2,0,-3,0),
  I(BPF_JMP|BPF_EXIT,0,0,0,0)};
 fd=load("w1_unproved",loop,7,COMPONENT,NULL,0);
 check("ordinary_rejection",fd<0);
 fd=load("w1_loop",loop,7,COMPONENT|BPF_F_TRUSTED_KERNEL,zero,1);
 check("trusted_loop_load",fd>=0);inspect(fd,BPF_PROG_TIER_TRUSTED);
 run(fd,5,15);run(fd,17,153);

 struct bpf_insn calls[]={I(BPF_JMP|BPF_CALL,0,BPF_PSEUDO_CALL,0,1),
  I(BPF_JMP|BPF_EXIT,0,0,0,0),I(BPF_ALU64|BPF_MOV|BPF_K,0,0,0,7),
  I(BPF_JMP|BPF_EXIT,0,0,0,0)};
 fd=load("w1_subprog",calls,4,COMPONENT|BPF_F_TRUSTED_KERNEL,two,2);
 check("subprogram_fixup",fd>=0);inspect(fd,BPF_PROG_TIER_TRUSTED);run(fd,0,7);

 int map=bpf_map_create(BPF_MAP_TYPE_ARRAY,"w1_values",4,8,1,NULL);
 check("map_create",map>=0);uint32_t key=0;uint64_t value=73;
 check("map_update",!bpf_map_update_elem(map,&key,&value,BPF_ANY));
 struct bpf_insn lookup[]={
  I(BPF_LD|BPF_DW|BPF_IMM,1,BPF_PSEUDO_MAP_FD,0,0),I(0,0,0,0,0),
  I(BPF_ALU64|BPF_MOV|BPF_X,2,10,0,0),I(BPF_ALU64|BPF_ADD|BPF_K,2,0,0,-8),
  I(BPF_ST|BPF_DW|BPF_MEM,10,0,-8,0),I(BPF_JMP|BPF_CALL,0,0,0,BPF_FUNC_map_lookup_elem),
  I(BPF_JMP|BPF_JEQ|BPF_K,0,0,1,0),I(BPF_LDX|BPF_DW|BPF_MEM,0,0,0,0),
  I(BPF_JMP|BPF_EXIT,0,0,0,0)};
 lookup[0].imm=map;
 fd=load("w1_map",lookup,9,COMPONENT|BPF_F_TRUSTED_KERNEL,stack,1);
 check("map_and_helper_fixup",fd>=0);inspect(fd,BPF_PROG_TIER_TRUSTED);run(fd,0,73);
 close(map);

 check("missing_frame_metadata",load("w1_missing",constant,2,COMPONENT|BPF_F_TRUSTED_KERNEL,NULL,0)<0);
 check("wrong_frame_count",load("w1_bad_frames",calls,4,COMPONENT|BPF_F_TRUSTED_KERNEL,zero,1)<0);
 check("verified_frames_refused",load("w1_bad_flags",constant,2,COMPONENT,zero,1)<0);
 check("delegation_refused",load("w1_bad_token",constant,2,COMPONENT|BPF_F_TRUSTED_KERNEL|BPF_F_TOKEN_FD,zero,1)<0);
 pid_t child=fork();check("privilege_child",child>=0);
 if(!child){if(setuid(65534))_exit(2);int result=load("w1_unpriv",constant,2,COMPONENT|BPF_F_TRUSTED_KERNEL,zero,1);_exit(result<0&&errno==EPERM?0:3);}
 int status;check("privilege_wait",waitpid(child,&status,0)==child);
 check("admin_required",WIFEXITED(status)&&WEXITSTATUS(status)==0);

 struct btf *base=btf__load_vmlinux_btf();check("native_base_btf",base&&!libbpf_get_error(base));
 struct btf *btf=btf__parse_split("/sys/kernel/btf/trusted_load_fixture",base);check("native_btf",btf&&!libbpf_get_error(btf));
 int target=btf__find_by_name_kind(btf,"trusted_native_version",BTF_KIND_FUNC);check("native_function",target>0);
 uint32_t id=0;int btf_fd=-1;
 while(!bpf_btf_get_next_id(id,&id)){
  int candidate=bpf_btf_get_fd_by_id(id);char name[128]={};
  struct bpf_btf_info info={.name=(uintptr_t)name,.name_len=sizeof(name)};uint32_t size=sizeof(info);
  if(candidate<0)continue;
  if(!bpf_btf_get_info_by_fd(candidate,&info,&size)&&!strcmp(name,"trusted_load_fixture")){btf_fd=candidate;break;}
  close(candidate);
 }
 check("native_module_btf",btf_fd>=0);
 union bpf_attr native={.prog_type=BPF_PROG_TYPE_NATIVE,.expected_attach_type=BPF_TRACE_ENTRY,.attach_btf_id=target,.attach_btf_obj_fd=btf_fd};
 strcpy(native.prog_name,"w1_native");
 fd=syscall(__NR_bpf,BPF_PROG_LOAD,&native,sizeof(native));
 check("native_load",fd>=0);inspect(fd,BPF_PROG_TIER_NATIVE);close(btf_fd);btf__free(btf);btf__free(base);
 check("bpftool_inspection",system("/bpftool -j prog show > /output/tiers.json")==0);
 for(int i=0;i<held_count;i++)close(held[i]);
 fclose(checks);return 0;
}
