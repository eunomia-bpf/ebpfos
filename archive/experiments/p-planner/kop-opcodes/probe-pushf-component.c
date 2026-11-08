// SPDX-License-Identifier: GPL-2.0-only
/* Check component admission and emission of the unchanged flags descriptor. */
#define _GNU_SOURCE
#include <bpf/bpf.h>
#include <bpf/btf.h>
#include <errno.h>
#include <linux/bpf.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/syscall.h>
#include <unistd.h>

#define COMPONENT (1U << 10)
#define I(C,D,S,O,V) ((struct bpf_insn){.code=(C), .dst_reg=(D), .src_reg=(S), .off=(O), .imm=(V)})
#define CALL(V,S) I(BPF_JMP|BPF_CALL,0,S,0,V)
#define EXIT I(BPF_JMP|BPF_EXIT,0,0,0,0)

static char logbuf[1 << 20];
static int command(enum bpf_cmd cmd, union bpf_attr *attr)
{
    return syscall(__NR_bpf, cmd, attr, sizeof(*attr));
}

static int load(const char *name, enum bpf_prog_type type, uint32_t flags,
                int attach, int operation, int proof, int descriptor)
{
    struct bpf_insn code[24];
    unsigned n = 0;
    union bpf_attr attr = {};
    if (descriptor) {
        /* Canonical KOperation sidecar, not post-codegen rewriting. */
        code[n++] = I(BPF_ALU64|BPF_MOV|BPF_K,operation&15,3,
                      (operation>>4)&65535,operation>>20);
        code[n++] = CALL(operation,4);
    } else {
        code[n++] = CALL(proof,BPF_PSEUDO_KFUNC_CALL);
    }
    code[n++] = I(BPF_ALU64|BPF_MOV|BPF_K,0,0,0,0);
    code[n++] = EXIT;
    attr.prog_type = type;
    attr.prog_flags = flags;
    attr.expected_attach_type = type == BPF_PROG_TYPE_TRACING ? BPF_TRACE_FENTRY : 0;
    attr.attach_btf_id = type == BPF_PROG_TYPE_TRACING ? attach : 0;
    attr.insns = (uintptr_t)code;
    attr.insn_cnt = n;
    attr.license = (uintptr_t)"GPL";
    memset(logbuf,0,sizeof(logbuf));
    attr.log_buf = (uintptr_t)logbuf;
    attr.log_size = sizeof(logbuf);
    attr.log_level = 2;
    errno = 0;
    int fd = command(BPF_PROG_LOAD,&attr);
    printf("CASE %s fd=%d errno=%d\nVERIFIER_BEGIN\n%s\nVERIFIER_END\n",name,fd,errno,logbuf);
    return fd;
}

static int check_jit(int fd)
{
    struct bpf_prog_info info = {};
    uint32_t len = sizeof(info);
    if (bpf_obj_get_info_by_fd(fd,&info,&len) || !info.jited_prog_len) return 1;
    unsigned size = info.jited_prog_len;
    unsigned char *jit = calloc(size,1);
    if (!jit) return 1;
    info = (struct bpf_prog_info){.jited_prog_len=size,.jited_prog_insns=(uintptr_t)jit};
    len = sizeof(info);
    if (bpf_obj_get_info_by_fd(fd,&info,&len)) { free(jit); return 1; }
    unsigned hits = 0;
    for (unsigned i=0;i+1<info.jited_prog_len;i++)
        hits += jit[i]==0x9c && jit[i+1]==0x58;
    free(jit);
    printf("PUSHF64_JIT_HITS=%u\n",hits);
    if (hits != 1) return 1;
    return 0;
}

int main(int argc, char **argv)
{
    int candidate = argc == 2 && !strcmp(argv[1],"candidate");
    struct btf *btf = btf__load_vmlinux_btf();
    if (libbpf_get_error(btf)) return 1;
    int op = btf__find_by_name_kind(btf,"bpf_ebpfos_kop_pushf64",BTF_KIND_FUNC);
    int proof = btf__find_by_name_kind(btf,"bpf_ebpfos_x86_pushf64",BTF_KIND_FUNC);
    int attach = btf__find_by_name_kind(btf,"vfs_fsync",BTF_KIND_FUNC);
    if (op<=0 || proof<=0 || attach<=0) return 1;
    printf("BTF_IDS operation=%d proof=%d attach=%d\n",op,proof,attach);
    const struct {const char *name; enum bpf_prog_type type; uint32_t flags;
                  int descriptor, allowed;} cases[] = {
        {"raw_component",BPF_PROG_TYPE_RAW_TRACEPOINT,COMPONENT,1,candidate},
        {"tracing_component",BPF_PROG_TYPE_TRACING,COMPONENT,1,candidate},
        {"raw_proof_component",BPF_PROG_TYPE_RAW_TRACEPOINT,COMPONENT,0,candidate},
        {"raw_unmarked",BPF_PROG_TYPE_RAW_TRACEPOINT,0,1,0},
        {"tracing_unmarked",BPF_PROG_TYPE_TRACING,0,1,0},
        {"raw_proof_unmarked",BPF_PROG_TYPE_RAW_TRACEPOINT,0,0,0},
        {"raw_sleepable",BPF_PROG_TYPE_RAW_TRACEPOINT,COMPONENT|BPF_F_SLEEPABLE,1,0},
        /* The existing syscall registration remains available. */
        {"syscall_reference",BPF_PROG_TYPE_SYSCALL,BPF_F_SLEEPABLE,1,1},
    };
    int failed = 0;
    for (unsigned i=0;i<sizeof(cases)/sizeof(cases[0]);i++) {
        int fd=load(cases[i].name,cases[i].type,cases[i].flags,attach,op,proof,cases[i].descriptor);
        failed |= (fd>=0)!=cases[i].allowed;
        if (fd>=0 && cases[i].descriptor) failed |= check_jit(fd);
        if (fd>=0) close(fd);
    }
    btf__free(btf);
    printf("PUSHF64_COMPONENT_RESULT=%s\n",failed?"FAIL":"PASS");
    return failed;
}
