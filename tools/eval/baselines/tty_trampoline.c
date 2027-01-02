// SPDX-License-Identifier: GPL-2.0-only OR MIT
/* Comparison fixture: ftrace IP redirection to the unchanged configured C. */
#include <linux/module.h>
#include <linux/ftrace.h>
#define tty_termios_baud_rate wk_tramp_tty_termios_baud_rate
#define tty_termios_input_baud_rate wk_tramp_tty_termios_input_baud_rate
#define tty_termios_encode_baud_rate wk_tramp_tty_termios_encode_baud_rate
#define tty_encode_baud_rate wk_tramp_tty_encode_baud_rate
#include "fixed-source.c"
static void notrace redirect(unsigned long ip, unsigned long parent_ip,
                            struct ftrace_ops *ops, struct ftrace_regs *regs)
{
    ftrace_regs_set_instruction_pointer(regs,
        (unsigned long)wk_tramp_tty_termios_encode_baud_rate);
}
static struct ftrace_ops hook = {
    .func = redirect,
    .flags = FTRACE_OPS_FL_SAVE_REGS | FTRACE_OPS_FL_IPMODIFY |
             FTRACE_OPS_FL_RECURSION,
};
static int __init baseline_init(void)
{
    int ret = ftrace_set_filter(&hook, "tty_termios_encode_baud_rate",
                               sizeof("tty_termios_encode_baud_rate") - 1, 0);
    if (ret) return ret;
    ret = register_ftrace_function(&hook);
    if (ret) ftrace_free_filter(&hook);
    return ret;
}
static void __exit baseline_exit(void)
{
    unregister_ftrace_function(&hook);
    ftrace_free_filter(&hook);
}
module_init(baseline_init);
module_exit(baseline_exit);
MODULE_LICENSE("GPL");
