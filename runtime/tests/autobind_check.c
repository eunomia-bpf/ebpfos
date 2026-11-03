// SPDX-License-Identifier: GPL-2.0-only
#define _GNU_SOURCE
#include <bpf/bpf.h>
#include <bpf/btf.h>
#include <bpf/libbpf.h>
#include <errno.h>
#include <fcntl.h>
#include <sched.h>
#include <stddef.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/ioctl.h>
#include <sys/mount.h>
#include <sys/socket.h>
#include <sys/stat.h>
#include <sys/wait.h>
#include <unistd.h>
#include "../link/entry_bpf.h"
#include "../link/kernel_rule.h"
#include "../link/btf_slots.h"
#include "autobind_fixture.h"
#include "workqueue_trace.h"
static FILE *checks;
static int console = -1;
static int native_only;
static int mapping_only;
static int data_only;
static void require(const char *name, long actual, long wanted)
{
 fprintf(checks, "%s,%d\n", name, actual == wanted);fflush(checks);
 if (console >= 0) dprintf(console, "L9 %s: %ld/%ld\n", name, actual, wanted);
 if (actual != wanted) {fprintf(stderr, "%s: got %ld, wanted %ld, errno %d\n", name, actual, wanted, errno);exit(2);}
}
static void send_byte(int fd, char c) { require("pipe_send", write(fd, &c, 1), 1); }
static char get_byte(int fd) { char c;require("pipe_receive", read(fd, &c, 1), 1);return c; }
static void put_text(const char *path, const char *text)
{
 int fd = open(path, O_WRONLY);require("open_control", fd >= 0, 1);
 require("write_control", write(fd, text, strlen(text)), strlen(text));close(fd);
}
static struct l9_status status(int device, int file, int socket)
{
 struct l9_status state = {.file_fd = file, .socket_fd = socket};
 require("inspect", ioctl(device, L9_STATUS, &state), 0);return state;
}
static void container_context(int selected)
{
 require("container_namespaces",unshare(CLONE_NEWNS|CLONE_NEWUTS|CLONE_NEWNET),0);
 require("private_mounts",mount(NULL,"/",NULL,MS_REC|MS_PRIVATE,NULL),0);
 require("container_name",sethostname(selected?"l9-b":"l9-a",4),0);
}
static int method_address(uint64_t address, const char *function, int compiled)
{
 FILE *symbols=fopen("/proc/kallsyms","r");require("seek_symbols",!!symbols,1);
 char name[256],kind;unsigned long long value;int found=0;
 size_t ending=strlen(function);
 while(fscanf(symbols,"%llx %c %255s%*[^\n]\n",&value,&kind,name)==3) {
  size_t length=strlen(name);
  if(value==address && (compiled ? !strncmp(name,"bpf_prog_",9)&&length>ending&&
    name[length-ending-1]=='_'&&!strcmp(name+length-ending,function) : !strcmp(name,function))) {found=1;break;}
 }
 fclose(symbols);return found;
}
static void source_work(int device,int compiled)
{
 if(!getenv("L9_SOURCE_WORK"))return;
 require("work_trace_begin",rt_workqueue_trace_begin(put_text),0);
 require("source_work_on_cpu",ioctl(device,L9_WORK_ON_CPU,0),24);
 static unsigned phase;
 char path[128];snprintf(path,sizeof(path),"/output/work-%d-%u.trace",getpid(),phase++);
 require(compiled?"work_jit_callback":"work_native_callback",
  rt_workqueue_trace_end(put_text,path,"work_for_cpu_fn",compiled),1);
}
static void seek_file(int device,int file,int socket,int compiled,const struct l9_status *original)
{
 struct l9_status state=status(device,file,socket);struct stat attributes;
 require("seek_stat",fstat(file,&attributes),0);
 int directory=S_ISDIR(attributes.st_mode);
 require("seek_same_file",state.file==original->file,1);
 require("seek_same_inode",state.inode==original->inode,1);
 require("seek_same_table",state.file_table==original->file_table,1);
 require("seek_native_text_shared",state.file_seek_native_text_shared,1);
 require(directory?(compiled?"directory_jit_callable":"directory_native_callable"):
  (compiled?"seek_jit_callable":"seek_native_callable"),method_address(state.file_seek_method,
  directory?"ext4_dir_llseek":"ext4_llseek",compiled),1);
 if(directory) {
  require("directory_seek_set",lseek(file,0,SEEK_SET),0);
  require("directory_seek_current",lseek(file,0,SEEK_CUR),0);
 } else {
  require("seek_set",lseek(file,31,SEEK_SET),31);
  require("seek_current",lseek(file,19,SEEK_CUR),50);
  require("seek_end",lseek(file,-13,SEEK_END),attributes.st_size-13);
  require("seek_data",lseek(file,0,SEEK_DATA),0);
  require("seek_hole",lseek(file,0,SEEK_HOLE),attributes.st_size);
 }
 errno=0;off_t invalid=lseek(file,-1,SEEK_SET);int error=errno;
 require("seek_negative",invalid,-1);require("seek_negative_errno",error,EINVAL);
}
static void dispatch_methods(int device,int file,int socket,int receiver,int compiled,const struct l9_status *original)
{
 if(!getenv("L9_SOURCE_DISPATCH"))return;
 struct l9_status state=status(device,file,socket);
 require("dispatch_same_sock",state.sock==original->sock,1);
 require("dispatch_same_socket_table",state.socket_table==original->socket_table,1);
 require("dispatch_same_class",state.class_address==original->class_address,1);
 require("socket_native_text_shared",state.socket_native_text_shared,1);
 require("class_native_text_shared",state.class_native_text_shared,1);
 require(compiled?"socket_jit_callable":"socket_native_callable",
  method_address(state.socket_send_method,"unix_stream_sendmsg",compiled),1);
 require(compiled?"class_jit_callable":"class_native_callable",
  method_address(state.class_yield_method,"yield_task_fair",compiled),1);
 const char text[]="per-view unix stream";char received[sizeof(text)];
 struct iovec vector={.iov_base=(void *)text,.iov_len=sizeof(text)};
 struct msghdr message={.msg_iov=&vector,.msg_iovlen=1};
 require("source_sendmsg",sendmsg(socket,&message,0),sizeof(text));
 require("source_receive",recv(receiver,received,sizeof(received),MSG_WAITALL),sizeof(text));
 require("source_socket_contents",!memcmp(text,received,sizeof(text)),1);
 require("source_sched_yield",sched_yield(),0);
 source_work(device,compiled);
}
static void source_seek(int device,int file,int directory,int socket,int receiver,int compiled,int peer_mode)
{
 struct l9_status original=status(device,file,socket);
 struct l9_status original_directory={};
 if(directory>=0)original_directory=status(device,directory,socket);
 container_context(compiled);
 seek_file(device,file,socket,compiled,&original);
 if(directory>=0)seek_file(device,directory,socket,compiled,&original_directory);
 dispatch_methods(device,file,socket,receiver,compiled,&original);
 if(peer_mode) {
  unsigned long long previous[4];
  const char *text=getenv("L9_SOURCE_PREVIOUS_METHODS");
  require("peer_previous_methods",text&&sscanf(text,"%llx,%llx,%llx,%llx",
   &previous[0],&previous[1],&previous[2],&previous[3])==4,1);
  struct l9_status selected=status(device,file,socket),dir=status(device,directory,socket);
  const uint64_t methods[]={selected.file_seek_method,dir.file_seek_method,
   selected.socket_send_method,selected.class_yield_method};
  for(unsigned i=0;i<sizeof(methods)/sizeof(methods[0]);++i) {
   require("independent_source_body",methods[i]!=previous[i],1);
   printf("source_body,%u,%llx,%llx\n",i,previous[i],(unsigned long long)methods[i]);
  }
 }
 if(compiled&&!peer_mode) {
  int scopes=getenv("L9_SOURCE_SCOPES")!=NULL;
  for(int phase=0;phase<(scopes?2:1);++phase) {
  fflush(checks);pid_t peer=fork();require("seek_peer_fork",peer>=0,1);
  if(!peer) {
   char pid[32];snprintf(pid,sizeof(pid),"%d",getpid());put_text("/sys/fs/cgroup/peer/cgroup.procs",pid);
   if(scopes&&!phase) {
    char previous[128],dev[32],input[32],dir[32],sock[32],receive[32];
    snprintf(previous,sizeof(previous),"%llx,%llx,%llx,%llx",
     (unsigned long long)original.file_seek_method,(unsigned long long)original_directory.file_seek_method,
     (unsigned long long)original.socket_send_method,(unsigned long long)original.class_yield_method);
    require("peer_method_context",setenv("L9_SOURCE_PREVIOUS_METHODS",previous,1),0);
    snprintf(dev,sizeof(dev),"%d",device);snprintf(input,sizeof(input),"%d",file);
    snprintf(dir,sizeof(dir),"%d",directory);snprintf(sock,sizeof(sock),"%d",socket);
    snprintf(receive,sizeof(receive),"%d",receiver);
    execl("/image-link","/image-link","--result","/output/peer-image.json","--cgroup",
     "/sys/fs/cgroup/peer","/image/image.tsv","--","/controller","--source-peer",
     dev,input,dir,sock,receive,NULL);
    _exit(127);
   }
   container_context(0);
   seek_file(device,file,socket,0,&original);
   if(directory>=0)seek_file(device,directory,socket,0,&original_directory);
   dispatch_methods(device,file,socket,receiver,0,&original);
   fclose(checks);_exit(0);
  }
  int result;require("seek_peer_wait",waitpid(peer,&result,0),peer);require("seek_peer_result",result,0);
  if(scopes) {
   seek_file(device,file,socket,1,&original);
   if(directory>=0)seek_file(device,directory,socket,1,&original_directory);
   dispatch_methods(device,file,socket,receiver,1,&original);
   require("first_scope_survives_peer",status(device,file,socket).file_seek_method==original.file_seek_method,1);
  }
  }
 }
}
static void exercise(int device, int file, int socket)
{
 char bytes[8192];struct stat stat;
 require("evict_clean_pages", posix_fadvise(file, 0, 0, POSIX_FADV_DONTNEED), 0);
 require("disable_readahead", posix_fadvise(file, 0, 0, POSIX_FADV_RANDOM), 0);
 require("read_ext4", pread(file, bytes, sizeof(bytes), 0), sizeof(bytes));
 for (size_t i = 0; i < sizeof(bytes); ++i)
  if (bytes[i] != (char)('a' + i % 23)) require("ext4_contents", 0, 1);
 require("ext4_contents", 1, 1);
 require("flush_ext4", fsync(file), 0);
 require("inode_getattr", fstat(file, &stat), 0);require("inode_size", stat.st_size, sizeof(bytes));
 require("scheduler_yield", sched_yield(), 0);
 struct l9_status input = {.file_fd = file, .socket_fd = socket};
 require("shared_sock_method", ioctl(device, L9_SOCKET_METHOD, &input), 0);
}
static unsigned resolve(struct btf *btf, unsigned id)
{
 const struct btf_type *t;
 while ((t = btf__type_by_id(btf, id)) && (btf_is_mod(t) || btf_is_typedef(t) || btf_is_type_tag(t))) id = t->type;
 return id;
}
static int module_btf(void)
{
 uint32_t id = 0;
 while (!bpf_btf_get_next_id(id, &id)) {
  int fd = bpf_btf_get_fd_by_id(id);if (fd < 0) continue;
  char name[128] = {};
  struct bpf_btf_info info = {.name = (uintptr_t)name, .name_len = sizeof(name)};
  uint32_t bytes = sizeof(info);
  if (!bpf_btf_get_info_by_fd(fd, &info, &bytes) && !strcmp(name, "autobind_fixture")) return fd;
  close(fd);
 }
 return -1;
}
static unsigned table_variable(struct btf *btf, uint64_t address)
{
 FILE *symbols = fopen("/proc/kallsyms", "r");require("symbols", !!symbols, 1);
 char line[512], name[256], kind;unsigned long long value;
 unsigned id = 0;
 while (fgets(line, sizeof(line), symbols))
  if (sscanf(line, "%llx %c %255s", &value, &kind, name) == 3 && value == address) {
   int candidate = btf__find_by_name_kind(btf, name, BTF_KIND_VAR);
   if (candidate > 0) {id = candidate;break;}
  }
 fclose(symbols);require("actual_table_variable", id > 0, 1);return id;
}
static int version_map(struct btf *source, int source_fd, unsigned variable,
 struct btf *module, int module_fd, const char **fields, const char **bodies, unsigned count)
{
 const struct btf_type *var = btf__type_by_id(source, variable);
 unsigned type = resolve(source, var->type);
 long long size = btf__resolve_size(source, type);require("table_storage", size > 0, 1);
 int map = rt_operations_map_create(source_fd, type, variable, size, "l9_methods");
 require("create_operations", map >= 0, 1);
 void *bytes = calloc(1, size);require("allocate_value", !!bytes, 1);
 int *programs = calloc(count, sizeof(*programs));require("allocate_programs", !!programs, 1);
 for (unsigned j = 0; j < count; ++j) {
  int function = btf__find_by_name_kind(module, bodies[j], BTF_KIND_FUNC);
  require("source_version_function", function > 0, 1);
  int program = rt_native_program_load(module_fd, function, "l9_native");
  require("load_native_version", program >= 0, 1);
  programs[j] = program;
  unsigned at;
  require("changed_field", rt_btf_method_slot(source, type, fields[j], &at, NULL), 0);
  uint64_t value = program;
  memcpy((char *)bytes + at, &value, sizeof(value));
 }
 uint32_t key = 0;
 require("populate_operations", bpf_map_update_elem(map, &key, bytes, BPF_ANY), 0);
 // The map retained all programs. Release exactly the fds supplied above.
 for (unsigned i = 0; i < count; ++i) close(programs[i]);
 free(programs);free(bytes);return map;
}
#define INS(C,D,S,O,I) ((struct bpf_insn){.code=(C),.dst_reg=(D),.src_reg=(S),.off=(O),.imm=(I)})
struct l9_rules { int links[2]; };
static struct l9_rules install(uint64_t group, const struct l9_status *state)
{
 struct btf *kernel = btf__parse("/sys/kernel/btf/vmlinux", NULL);
 require("kernel_btf", libbpf_get_error(kernel), 0);
 struct btf *module = btf__parse_split("/sys/kernel/btf/autobind_fixture", kernel);
 require("module_btf", libbpf_get_error(module), 0);
 int fd = module_btf();require("module_btf_fd", fd >= 0, 1);
 const uint64_t tables[] = {state->file_table, state->inode_table, state->page_table, state->proto_table, state->class_address, state->socket_table};
 const char *fields[] = {"read_iter", "getattr", "read_folio", "close", "yield_task", "sendmsg"};
 const char *bodies[] = {"l9_file_read", "l9_inode_getattr", "l9_page_read", "l9_proto_close", "l9_class_yield", "l9_socket_send"};
 int maps[7];unsigned map_count = 0;
 for (unsigned i = 0; i < L9_WORK; ++i) {
  if (i == L9_PROTO) continue;
  const char *page_fields[] = {"read_folio", "readahead"};
  const char *page_bodies[] = {"l9_page_read", "l9_page_readahead"};
  maps[map_count++] = version_map(kernel, 0, table_variable(kernel, tables[i]), module, fd,
   i == L9_PAGES ? page_fields : &fields[i], i == L9_PAGES ? page_bodies : &bodies[i], i == L9_PAGES ? 2 : 1);
 }
 struct l9_rules rules = {{-1,-1}};
 if (!data_only) {
 const char *callbacks[] = {"[1].pending.work[1]", "[0].completion.timer"};
 const char *versions[] = {"l9_selected_work", "l9_selected_timer"};
 int variable = btf__find_by_name_kind(module, "l9_callbacks", BTF_KIND_VAR);
 require("callback_source_variable", variable > 0, 1);
 maps[map_count++] = version_map(module, fd, variable, module, fd, callbacks, versions, 2);
 const char *direct_slot[] = {""}, *direct_body[] = {"l9_selected_timer"};
 variable = btf__find_by_name_kind(module, "l9_callback", BTF_KIND_VAR);
 require("callback_pointer_variable", variable > 0, 1);
 maps[map_count++] = version_map(module, fd, variable, module, fd, direct_slot, direct_body, 1);
 }
 if (getenv("L9_STORAGE_ONLY")) goto prepared;
 int entry_program = -1;uint32_t entry_id = 0;
 if (!data_only) {
 int native_id = btf__find_by_name_kind(kernel, "unix_close", BTF_KIND_FUNC);
 int body_id = btf__find_by_name_kind(module, "l9_proto_close", BTF_KIND_FUNC);
 require("real_function_entry", native_id > 0 && body_id > 0, 1);
 entry_program = rt_native_program_load(fd, body_id, "l9_entry");
 require("entry_version", entry_program >= 0, 1);
 entry_id = native_id;
 }
 struct bpf_insn code[] = {
  INS(BPF_LDX|BPF_MEM|BPF_DW,2,1,offsetof(struct bpf_kernel_rule_ctx,cgroup),0),
  INS(BPF_LD|BPF_DW|BPF_IMM,3,0,0,(uint32_t)group), INS(0,0,0,0,group >> 32),
  INS(BPF_ALU64|BPF_MOV|BPF_K,0,0,0,0), INS(BPF_JMP|BPF_JNE|BPF_X,2,3,1,0),
  INS(BPF_ALU64|BPF_MOV|BPF_K,0,0,0,1), INS(BPF_JMP|BPF_EXIT,0,0,0,0),
 };
 char log[65536] = {};
 int policy = rt_kernel_rule_load(code, sizeof(code)/sizeof(code[0]), log, sizeof(log), "l9_cgroup");
 if (policy < 0) fprintf(stderr, "%s\n", log);
 require("verified_rule", policy >= 0, 1);
 struct bpf_kernel_rule_function entry_target = {.btf_id = entry_id, .prog_fd = entry_program};
 struct bpf_kernel_rule_version version = {.operations_count = 1, .operations_fds = (uintptr_t)maps,
  .function_count = data_only ? 0 : 1, .function_flags = BPF_KERNEL_RULE_SCOPED_FUNCTIONS,
  .function_btf_ids = (uintptr_t)&entry_target};
 rules.links[0] = rt_kernel_rule_link(policy, &version, 1, 0);require("publish_rule", rules.links[0] >= 0, 1);
 version.operations_count = map_count - 1;version.operations_fds = (uintptr_t)(maps + 1);
 version.function_count = 0;
 rules.links[1] = rt_kernel_rule_link(policy, &version, 1, 0);require("publish_composed_rule", rules.links[1] >= 0, 1);
 if (entry_program >= 0) close(entry_program);
 close(policy);
prepared:
 for (unsigned i = 0; i < map_count; ++i) close(maps[i]);
 close(fd);btf__free(module);btf__free(kernel);return rules;
}
static void child(int selected, int device, int file, int socket, int up, int down)
{
 int active = selected && !native_only;
 char path[128];snprintf(path, sizeof(path), "/output/container-%d.csv", selected);
 checks = fopen(path, "w");if (!checks) _exit(2);fputs("check,passed\n", checks);
 snprintf(path, sizeof(path), "/sys/fs/cgroup/%s/cgroup.procs", selected ? "canary" : "peer");
 char pid[32];snprintf(pid, sizeof(pid), "%d", getpid());put_text(path, pid);
 container_context(selected);
 send_byte(up, 'b');require("start_operation", get_byte(down), 't');
 struct l9_status before = status(device, file, socket);
 exercise(device, file, socket);
 require("socket_write", write(socket, "l9", 2), 2);
 char echo[2];require("socket_read", read(socket, echo, 2), 2);require("socket_bytes", !memcmp(echo, "l9", 2), 1);
 struct l9_status after = status(device, file, socket);
 const char *method_checks[] = {"selected_file", "selected_inode", "selected_pagecache", "selected_proto", "selected_scheduler", "selected_socket_send"};
 for (unsigned i = 0; i < L9_WORK; ++i) require(method_checks[i], after.seen[i] > before.seen[i], active && (!data_only || i != L9_PROTO));
 struct l9_async work = {.container = selected};
 if (!mapping_only) require("queue_work", ioctl(device, L9_QUEUE, &work), 0);
 require("share_object_state", write(up, &after, sizeof(after)), sizeof(after));
 require("rollback_command", get_byte(down), 'r');
 if (!mapping_only) {
  require("retained_work", ioctl(device, L9_WAIT, &work), 0);
  require("work_origin", work.work_result, active ? 124 : 24);
  require("timer_origin", work.timer_result, active ? 124 : 24);
 }
 before = status(device, file, socket);exercise(device, file, socket);
 require("rollback_socket_write", write(socket, "l9", 2), 2);
 require("rollback_socket_read", read(socket, echo, 2), 2);require("rollback_socket_bytes", !memcmp(echo, "l9", 2), 1);
 after = status(device, file, socket);
 for (unsigned i = 0; i < L9_WORK; ++i) require("rollback_method", after.seen[i] == before.seen[i], 1);
 fclose(checks);_exit(0);
}
int main(int argc,char **argv)
{
 console = open("/dev/console", O_WRONLY);
 native_only = getenv("L9_NATIVE_ONLY") != NULL;
 data_only = getenv("L9_DATA_ONLY") != NULL;
 mapping_only = data_only || getenv("L9_MAPPING_ONLY") != NULL;
 int peer_mode=argc>=5&&!strcmp(argv[1],"--source-peer");
 checks = fopen(peer_mode?"/output/peer-selected.csv":
  argc>=5&&!strcmp(argv[1],"--source-seek")?"/output/seek-selected.csv":"/output/checks.csv", "w");
 if (!checks) return 2;fputs("check,passed\n", checks);
 if((argc>=5&&argc<=7)&&(!strcmp(argv[1],"--source-seek")||peer_mode)) {
  source_seek(atoi(argv[2]),atoi(argv[3]),argc>=6?atoi(argv[4]):-1,
   atoi(argv[argc>=6?5:4]),argc==7?atoi(argv[6]):-1,1,peer_mode);fclose(checks);return 0;
 }
 require("cgroup_mount", mount("cgroup2", "/sys/fs/cgroup", "cgroup2", 0, NULL), 0);
 require("canary_group", mkdir("/sys/fs/cgroup/canary", 0755), 0);
 require("peer_group", mkdir("/sys/fs/cgroup/peer", 0755), 0);
 int device = open("/dev/l9-autobind", O_RDWR), file = open("/lower/data/shared", O_RDONLY);
 require("device", device >= 0, 1);require("shared_file", file >= 0, 1);
 int pair[2];require("real_unix_socket", socketpair(AF_UNIX, SOCK_STREAM, 0, pair), 0);
 struct l9_status original = status(device, file, pair[0]);
 if(getenv("L9_SOURCE_SEEK")) {
  int directory=getenv("L9_SOURCE_DIRECTORY")?open("/lower/data",O_RDONLY|O_DIRECTORY):-1;
  if(getenv("L9_SOURCE_DIRECTORY"))require("seek_directory",directory>=0,1);
  struct l9_status original_directory={};
  if(directory>=0) {original_directory=status(device,directory,pair[0]);seek_file(device,directory,pair[0],0,&original_directory);}
  seek_file(device,file,pair[0],0,&original);
  dispatch_methods(device,file,pair[0],pair[1],0,&original);
  fflush(checks);pid_t owner=fork();require("seek_owner",owner>=0,1);
  if(!owner) {
   char dev[32],input[32],dir[32],sock[32],receiver[32];snprintf(dev,sizeof(dev),"%d",device);
   snprintf(input,sizeof(input),"%d",file);snprintf(sock,sizeof(sock),"%d",pair[0]);
   snprintf(dir,sizeof(dir),"%d",directory);
   snprintf(receiver,sizeof(receiver),"%d",pair[1]);
   execl("/image-link","/image-link","--result","/output/seek-image.json","--cgroup",
    "/sys/fs/cgroup/canary","/image/image.tsv","--","/controller","--source-seek",dev,input,dir,sock,receiver,NULL);
   _exit(127);
  }
  int result;require("seek_owner_wait",waitpid(owner,&result,0),owner);require("seek_owner_result",result,0);
  char pid[32];snprintf(pid,sizeof(pid),"%d",getpid());put_text("/sys/fs/cgroup/canary/cgroup.procs",pid);
  seek_file(device,file,pair[0],0,&original);
  dispatch_methods(device,file,pair[0],pair[1],0,&original);
  if(directory>=0) {seek_file(device,directory,pair[0],0,&original_directory);close(directory);}
  close(pair[0]);close(pair[1]);close(file);close(device);fclose(checks);return 0;
 }
 struct stat group;require("canary_identity", stat("/sys/fs/cgroup/canary", &group), 0);
 struct l9_rules rules = {{-1,-1}};
 if (!native_only) rules = install(group.st_ino, &original);
 if (getenv("L9_STORAGE_ONLY")) {
  /* Only prepare and release storage contracts in this control. The same
   * native workloads follow without publishing a selection rule. */
  native_only = 1;
 }
 int up[2][2], down[2][2];pid_t children[2];
 for (int i = 0; i < 2; ++i) {
  require("pipe_up", pipe(up[i]), 0);require("pipe_down", pipe(down[i]), 0);
  children[i] = fork();require("container_fork", children[i] >= 0, 1);
  if (!children[i]) {
   for (unsigned j = 0; j < 2; ++j) close(rules.links[j]);
   close(up[i][0]);close(down[i][1]);close(pair[1]);
   child(i, device, file, pair[0], up[i][1], down[i][0]);
  }
  close(up[i][1]);close(down[i][0]);
  require("container_ready", get_byte(up[i][0]), 'b');
 }
 close(pair[0]);
 struct l9_status observed[2];
 for (int i = 1; i >= 0; --i) {
  send_byte(down[i][1], 't');char text[2];
  require("socket_request", read(pair[1], text, 2), 2);require("socket_echo", write(pair[1], text, 2), 2);
  require("container_objects", read(up[i][0], &observed[i], sizeof(observed[i])), sizeof(observed[i]));
 }
 require("same_file", observed[0].file == observed[1].file, 1);
 require("same_inode", observed[0].inode == observed[1].inode, 1);
 require("same_sock", observed[0].sock == observed[1].sock, 1);
 require("same_scheduler_class", observed[0].class_address == observed[1].class_address, 1);
 require("stable_file_table", observed[0].file_table == observed[1].file_table, 1);
 require("stable_inode_table", observed[0].inode_table == observed[1].inode_table, 1);
 require("stable_page_table", observed[0].page_table == observed[1].page_table, 1);
 require("stable_proto_table", observed[0].proto_table == observed[1].proto_table, 1);
 require("stable_socket_table", observed[0].socket_table == observed[1].socket_table, 1);
 for (unsigned i = 0; i < 2; ++i) close(rules.links[i]);
 require("release_after_removal", ioctl(device, L9_RELEASE), 0);
 for (int i = 0; i < 2; ++i) send_byte(down[i][1], 'r');
 for (int i = 0; i < 2; ++i) {
  char text[2];require("rollback_request", read(pair[1], text, 2), 2);
  require("rollback_echo", write(pair[1], text, 2), 2);
 }
 for (int i = 0; i < 2; ++i) {int result;require("wait_container", waitpid(children[i], &result, 0), children[i]);require("container_result", result, 0);}
 close(pair[1]);close(file);close(device);fclose(checks);return 0;
}
