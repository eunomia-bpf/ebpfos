/* SPDX-License-Identifier: GPL-2.0-only */
/* Included after the common rule-controller helpers. */
#include <sys/prctl.h>

struct l6_client { int request[2], reply[2];pid_t pid; };
static void context_client(int request, int reply)
{
 int work = -1;
 char command;
 while (read(request, &command, 1) == 1) {
  long answer;
  if (command == 'X') {if (work >= 0) close(work);_exit(0);}
  if (command == 'A') {
   work = open("/dev/l6-rules", O_RDWR);
   if (work < 0) _exit(8);
   answer = ioctl(work, L6_STEP, 0);
   if (ioctl(work, L6_PREPARE, 0)) _exit(9);
  } else if (command == 'D') {
   answer = ioctl(work, L6_ASYNC, 0);close(work);work = -1;
  } else answer = syscall(SYS_getpgid, 0);
  if (write(reply, &answer, sizeof(answer)) != (ssize_t)sizeof(answer)) _exit(10);
 }
 _exit(11);
}
static long context_query(struct l6_client *client, char command)
{
 long answer;
 check("context_send", write(client->request[1], &command, 1), 1);
 check("context_reply", read(client->reply[0], &answer, sizeof(answer)), sizeof(answer));
 return answer;
}
static void context_stop(struct l6_client *client)
{
 char command = 'X';int status;
 check("context_stop", write(client->request[1], &command, 1), 1);
 check("context_wait", waitpid(client->pid, &status, 0), client->pid);
 check("context_child_exit", status, 0);
 close(client->request[1]);close(client->reply[0]);
}
static void context_tree(struct l6_client *root, struct l6_client *middle, struct l6_client *grandchild)
{
 check("context_subreaper", prctl(PR_SET_CHILD_SUBREAPER, 1), 0);
 check("context_root_pipe", pipe(root->request), 0);check("context_root_reply", pipe(root->reply), 0);
 check("context_middle_pipe", pipe(middle->request), 0);check("context_middle_reply", pipe(middle->reply), 0);
 check("context_grand_pipe", pipe(grandchild->request), 0);check("context_grand_reply", pipe(grandchild->reply), 0);
 root->pid = fork();check("context_root_fork", root->pid >= 0, 1);
 if (!root->pid) {
  close(root->request[1]);close(root->reply[0]);
  pid_t child = fork();
  if (child < 0) _exit(12);
  if (!child) {
   close(root->request[0]);close(root->reply[1]);close(middle->request[1]);close(middle->reply[0]);
   pid_t leaf = fork();if (leaf < 0) _exit(14);
   if (!leaf) {
    close(middle->request[0]);close(middle->reply[1]);close(grandchild->request[1]);close(grandchild->reply[0]);
    context_client(grandchild->request[0], grandchild->reply[1]);
   }
   close(grandchild->request[0]);close(grandchild->request[1]);close(grandchild->reply[0]);close(grandchild->reply[1]);
   if (write(middle->reply[1], &leaf, sizeof(leaf)) != (ssize_t)sizeof(leaf)) _exit(15);
   context_client(middle->request[0], middle->reply[1]);
  }
  close(middle->request[0]);close(middle->request[1]);close(middle->reply[0]);close(middle->reply[1]);
  close(grandchild->request[0]);close(grandchild->request[1]);close(grandchild->reply[0]);close(grandchild->reply[1]);
  if (write(root->reply[1], &child, sizeof(child)) != (ssize_t)sizeof(child)) _exit(13);
  context_client(root->request[0], root->reply[1]);
 }
 close(root->request[0]);close(root->reply[1]);close(middle->request[0]);close(middle->reply[1]);close(grandchild->request[0]);close(grandchild->reply[1]);
 check("context_middle_pid", read(root->reply[0], &middle->pid, sizeof(middle->pid)), sizeof(middle->pid));
 check("context_grand_pid", read(middle->reply[0], &grandchild->pid, sizeof(grandchild->pid)), sizeof(grandchild->pid));
}
static int context_rule(struct btf *base, const char *name, uint64_t root, const char *log_name)
{
 int id = btf__find_by_name_kind(base, name, BTF_KIND_FUNC);
 char log[65536] = {};
 check("context_query_function", id > 0, 1);
 struct bpf_insn insns[] = {
  INS(BPF_LD|BPF_IMM|BPF_DW,2,0,0,(uint32_t)root),INS(0,0,0,0,root >> 32),
  INS(BPF_JMP|BPF_CALL,0,BPF_PSEUDO_KFUNC_CALL,0,id),INS(BPF_JMP|BPF_EXIT,0,0,0,0)};
 int fd = rt_kernel_rule_load(insns, 4, log, sizeof(log), "context_rule");
 FILE *output = fopen(log_name, "w");if (output) {fputs(log, output);fclose(output);}
 check("context_query_verified", fd >= 0, 1);return fd;
}
static void context_checks(struct btf *base, struct btf *types, int btf,
 const struct bpf_kernel_rule_version *operations, uint32_t syscall_id)
{
 struct l6_client root, middle, grandchild;
 long native = syscall(SYS_getpgid, 0);
 context_tree(&root, &middle, &grandchild);
 int program = context_rule(base, "bpf_kernel_rule_task_under", root.pid,
                            "/output/process-query-verifier.log");
 int body = rt_native_program_load(btf, btf__find_by_name_kind(types, "l6_task_canary", BTF_KIND_FUNC), "ctx_syscall");
 check("context_syscall_body", body >= 0, 1);
 struct bpf_kernel_rule_function target = {.btf_id = syscall_id, .prog_fd = body};
 struct bpf_kernel_rule_version version = *operations;
 version.function_count = 1;version.function_flags = BPF_KERNEL_RULE_SCOPED_FUNCTIONS;
 version.function_btf_ids = (uintptr_t)&target;
 int link = rt_kernel_rule_link(program, &version, 1, 0);
 check("context_subtree_rule", link >= 0, 1);
 check("context_subtree_peer", syscall(SYS_getpgid, 0), native);
 check("context_subtree_root", context_query(&root, 'Q'), 100001);
 check("context_subtree_middle", context_query(&middle, 'Q'), 100001);
 check("context_subtree_grandchild", context_query(&grandchild, 'Q'), 100001);
 check("context_subtree_prepare", context_query(&root, 'A'), 117);
 check("context_subtree_remove", bpf_link_detach(link), 0);close(link);
 check("context_subtree_async", context_query(&root, 'D'), 110);
 check("context_subtree_rollback", context_query(&grandchild, 'Q'), native);
 link = rt_kernel_rule_link(program, &version, 1, 0);check("context_subtree_recreate", link >= 0, 1);
 check("context_subtree_cached", context_query(&grandchild, 'Q'), 100001);
 uint64_t epoch = link_info(link).kernel_rule.epoch;
 context_stop(&root);
 check("context_subtree_reparent", context_query(&grandchild, 'Q'), native);
 check("context_reparent_keeps_rule", link_info(link).kernel_rule.epoch, epoch);
 check("context_subtree_detach", bpf_link_detach(link), 0);close(link);close(program);
 context_stop(&middle);context_stop(&grandchild);check("context_subreaper_restore", prctl(PR_SET_CHILD_SUBREAPER, 0), 0);

 check("context_cgroup_child", mkdir("/sys/fs/cgroup/canary/sub", 0755), 0);
 struct stat group;check("context_cgroup_root", stat("/sys/fs/cgroup/canary", &group), 0);
 int cgroup = open("/sys/fs/cgroup/canary", O_RDONLY|O_DIRECTORY);
 check("context_cgroup_fd", cgroup >= 0, 1);
 char cgroup_log[65536] = {};
 link = rt_cgroup_rule_create(cgroup, &version, 1, cgroup_log, sizeof(cgroup_log));
 FILE *cgroup_output = fopen("/output/cgroup-query-verifier.log", "w");
 if (cgroup_output) {fputs(cgroup_log, cgroup_output);fclose(cgroup_output);}
 close(cgroup);check("context_cgroup_rule", link >= 0, 1);
 check("context_cgroup_peer", syscall(SYS_getpgid, 0), native);
 int orphan = object();check("context_cgroup_orphan_native", ioctl(orphan, L6_ORPHAN, 0), 10);close(orphan);
 char pid[32];snprintf(pid, sizeof(pid), "%d", getpid());
 write_text("/sys/fs/cgroup/canary/sub/cgroup.procs", pid);
 check("context_cgroup_descendant", syscall(SYS_getpgid, 0), 100001);
 int work = object();check("context_cgroup_object", ioctl(work, L6_STEP, 0), 117);
 check("context_cgroup_prepare", ioctl(work, L6_PREPARE, 0), 0);
 write_text("/sys/fs/cgroup/cgroup.procs", pid);
 check("context_cgroup_leave", syscall(SYS_getpgid, 0), native);
 check("context_cgroup_remove", bpf_link_detach(link), 0);close(link);
 check("context_cgroup_async", ioctl(work, L6_ASYNC, 0), 110);
 check("context_cgroup_boundary", ioctl(work, L6_QUIESCENT, 0), 0);
 check("context_cgroup_rollback", ioctl(work, L6_STEP, 0), 17);close(work);
 check("context_cgroup_cleanup", rmdir("/sys/fs/cgroup/canary/sub"), 0);

 int query = btf__find_by_name_kind(base, "bpf_kernel_rule_task_under", BTF_KIND_FUNC);
 struct bpf_insn fake[] = {INS(BPF_ALU64|BPF_MOV|BPF_X,1,10,0,0),
  INS(BPF_ALU64|BPF_ADD|BPF_K,1,0,0,-64),INS(BPF_ALU64|BPF_MOV|BPF_K,2,0,0,1),
  INS(BPF_JMP|BPF_CALL,0,BPF_PSEUDO_KFUNC_CALL,0,query),INS(BPF_JMP|BPF_EXIT,0,0,0,0)};
 char log[65536] = {};
 check("context_fake_pointer_refused", rt_kernel_rule_load(fake, 5, log, sizeof(log), "fake_context"), -1);
 FILE *output = fopen("/output/context-query-rejected.log", "w");if (output) {fputs(log, output);fclose(output);}
 close(body);
}
