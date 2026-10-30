"""Load, run and reject real BPF programs in the selected kernel."""
from pathlib import Path
import subprocess

import pytest

from tools.kvm_guest import run_test as run


@pytest.mark.guest
def test_kernel_bpf(request, tmp_path):
    root = Path(__file__).resolve().parents[2]
    source = tmp_path / 'probe.c'
    source.write_text(r'''
#include <errno.h>
#include <linux/bpf.h>
#include <stdio.h>
#include <string.h>
#include <sys/syscall.h>
#include <unistd.h>
static char log_buffer[65536];
int main(void) {
    struct bpf_insn code[] = {
        {.code = BPF_ALU64 | BPF_MOV | BPF_K, .dst_reg = BPF_REG_0, .imm = 42},
        {.code = BPF_JMP | BPF_EXIT},
    };
    union bpf_attr attr = {.prog_type = BPF_PROG_TYPE_SYSCALL, .prog_flags = BPF_F_SLEEPABLE,
        .insn_cnt = 2, .insns = (unsigned long)code, .license = (unsigned long)"GPL",
        .log_buf = (unsigned long)log_buffer, .log_size = sizeof(log_buffer), .log_level = 1};
    int fd = syscall(__NR_bpf, BPF_PROG_LOAD, &attr, sizeof(attr));
    if (fd < 0) { printf("load errno=%d\n%s\n", errno, log_buffer); return 1; }
    memset(&attr, 0, sizeof(attr));
    attr.test.prog_fd = fd;
    if (syscall(__NR_bpf, BPF_PROG_TEST_RUN, &attr, sizeof(attr)) || attr.test.retval != 42) return 2;
    close(fd);
    /* Reading an uninitialized register must fail verification. */
    code[0] = (struct bpf_insn){.code = BPF_ALU64 | BPF_MOV | BPF_X,
                              .dst_reg = BPF_REG_0, .src_reg = BPF_REG_2};
    memset(&attr, 0, sizeof(attr));
    attr.prog_type = BPF_PROG_TYPE_SYSCALL; attr.prog_flags = BPF_F_SLEEPABLE; attr.insn_cnt = 2;
    attr.insns = (unsigned long)code; attr.license = (unsigned long)"GPL";
    attr.log_buf = (unsigned long)log_buffer; attr.log_size = sizeof(log_buffer); attr.log_level = 1;
    if (syscall(__NR_bpf, BPF_PROG_LOAD, &attr, sizeof(attr)) >= 0 ||
        !strstr(log_buffer, "R2 !read_ok")) { puts(log_buffer); return 3; }
    puts("KERNEL_BPF_PASS accepted=1 executed=1 rejected=1 retval=42");
    return 0;
}
''')
    binary = tmp_path / 'probe'
    subprocess.run(['cc', '-static', '-O2', '-Wall', '-Wextra', '-Werror',
                    '-D__EXPORTED_HEADERS__',
                    '-I' + str(root / 'kernel/include/uapi'), str(source),
                    '-o', str(binary)], check=True, capture_output=True)
    assert 'KERNEL_BPF_PASS' in run(request, tmp_path, {'probe': binary}, '/bin/probe')
