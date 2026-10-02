// SPDX-License-Identifier: MIT
/* Load generated components on the guest's stock verifier, without routing. */
#include <errno.h>
#include <linux/bpf.h>
#include <stdio.h>
#include <unistd.h>

#include "ebpfos-elf.h"

struct admission_case {
    const char *name;
    const char *path;
    struct ebpfos_kfunc_relocation *effects;
    size_t effect_count;
};

#include "admission-manifest.h"

static char verifier_log[256 * 1024];

int main(void)
{
    size_t passed = 0;

    setvbuf(stdout, NULL, _IONBF, 0);
    for (size_t i = 0; i < sizeof(cases) / sizeof(cases[0]); i++) {
        struct ebpfos_verifier_diagnostic diagnostic = {
            .log = verifier_log, .log_capacity = sizeof(verifier_log),
        };
        struct ebpfos_program_load_opts options = {
            .prog_type = BPF_PROG_TYPE_SYSCALL,
            .prog_flags = BPF_F_SLEEPABLE | EBPFOS_BPF_F_COMPONENT,
            .map_fd = -1, .diagnostic = &diagnostic,
            .kfuncs = cases[i].effects, .kfunc_count = cases[i].effect_count,
        };
        int fd = ebpfos_load_program(cases[i].path,
                                     "syscall/ebpfos_component_call", &options);

        if (fd < 0) {
            size_t captured = diagnostic.log_size < sizeof(verifier_log) ?
                diagnostic.log_size : sizeof(verifier_log) - 1;
            printf("M3_BATCH_LOAD_FAIL name=%s errno=%d verifier_errno=%d truncated=%u\n",
                   cases[i].name, errno, diagnostic.load_errno,
                   diagnostic.capture_truncated);
            fwrite(verifier_log, 1, captured, stdout);
            continue;
        }
        printf("M3_BATCH_LOAD_PASS name=%s fd=%d\n", cases[i].name, fd);
        close(fd);
        passed++;
    }
    printf("M3_BATCH_LOAD_SUMMARY passed=%zu total=%zu\n", passed,
           sizeof(cases) / sizeof(cases[0]));
    return passed == sizeof(cases) / sizeof(cases[0]) ? 0 : 1;
}
