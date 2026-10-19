/* Ordinary process ABI traffic; timestamps are discarded, never measured.
 * A toggling process and an enabled reader share one CPU across live switches.
 * PR_GET_TSC checks task state; the RDTSC fault checks the actual CPU state.
 */
#define _GNU_SOURCE
#include <errno.h>
#include <fcntl.h>
#include <setjmp.h>
#include <signal.h>
#include <stdint.h>
#include <stdio.h>
#include <sys/prctl.h>
#include <sys/syscall.h>
#include <sys/wait.h>
#include <unistd.h>
#include <ucontext.h>

static sigjmp_buf fault_return;
static volatile sig_atomic_t armed;
extern const char rt_tsc_probe_instruction[];

static void fault(int number, siginfo_t *information, void *state)
{
    (void)information;
    ucontext_t *context = state;
    if (number == SIGSEGV && armed &&
        (uintptr_t)context->uc_mcontext.gregs[REG_RIP] ==
            (uintptr_t)rt_tsc_probe_instruction)
        siglongjmp(fault_return, 1);
    _exit(120);
}

__attribute__((noinline, noclone)) static int probe(int expect_fault)
{
    armed = 1;
    if (!sigsetjmp(fault_return, 1)) {
        __asm__ volatile(".globl rt_tsc_probe_instruction\n"
                         "rt_tsc_probe_instruction: rdtsc" ::: "eax", "edx");
        armed = 0;
        return !expect_fault;
    }
    armed = 0;
    return expect_fault;
}

static int mode_is(int expected)
{
    int mode = 0;
    return !prctl(PR_GET_TSC, &mode) && mode == expected;
}

static unsigned phase(void)
{
    unsigned result = 0;
    FILE *input = fopen("/output/command-replies.jsonl", "r");
    if (input) {
        int c;
        while ((c = fgetc(input)) != EOF)
            result += c == '\n';
        fclose(input);
    }
    return result;
}

static int stopped(void)
{
    return !access("/tmp/rt-background-stop", F_OK);
}

static void stop(void)
{
    int fd = open("/tmp/rt-background-stop", O_WRONLY | O_CREAT, 0600);
    if (fd >= 0)
        close(fd);
}

int main(void)
{
    struct sigaction action = {.sa_sigaction = fault, .sa_flags = SA_SIGINFO};
    sigemptyset(&action.sa_mask);
    if (sigaction(SIGSEGV, &action, NULL) || prctl(PR_SET_TSC, PR_TSC_ENABLE))
        return 1;
    pid_t reader = fork();
    if (reader < 0)
        return 2;
    FILE *output = fopen(reader ? "/output/background-checks.csv" :
                                  "/output/tsc-reader-checks.csv", "w");
    if (!output) {
        stop();
        return 3;
    }
    setvbuf(output, NULL, _IOLBF, 0);
    fputs("iteration,completed_commands,correct\n", output);
    unsigned long iteration = 0;
    int failed = 0;
    while (!stopped()) {
        int correct;
        if (reader) {
            correct = !prctl(PR_SET_TSC, PR_TSC_SIGSEGV) && mode_is(PR_TSC_SIGSEGV);
            syscall(SYS_sched_yield);
            correct = probe(1) && correct;
            correct = !prctl(PR_SET_TSC, PR_TSC_ENABLE) && correct;
            correct = mode_is(PR_TSC_ENABLE) && probe(0) && correct;
        } else {
            syscall(SYS_sched_yield);
            correct = mode_is(PR_TSC_ENABLE) && probe(0);
        }
        fprintf(output, "%lu,%u,%d\n", iteration++, phase(), correct);
        if (!correct) {
            failed = 1;
            stop();
            break;
        }
        if (reader) {
            int status;
            pid_t exited = waitpid(reader, &status, WNOHANG);
            if (exited == reader || (exited < 0 && errno != EINTR)) {
                failed = exited < 0 || !stopped() ||
                    !WIFEXITED(status) || WEXITSTATUS(status);
                reader = 0;
                stop();
                break;
            }
        }
    }
    prctl(PR_SET_TSC, PR_TSC_ENABLE);
    fclose(output);
    if (reader) {
        int status;
        pid_t waited;
        do {
            waited = waitpid(reader, &status, 0);
        } while (waited < 0 && errno == EINTR);
        failed |= waited != reader || !WIFEXITED(status) || WEXITSTATUS(status);
    }
    return failed;
}
