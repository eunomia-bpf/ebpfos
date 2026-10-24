/* SPDX-License-Identifier: GPL-2.0-only */
/* Experiment fixture: Linux's livepatch sample interface around the selected
 * upstream TTY source. The function body is not reimplemented here. */
#include <linux/module.h>
#include <linux/livepatch.h>
#ifdef WK_BEFORE
#define tty_termios_baud_rate wk_before_tty_termios_baud_rate
#define tty_termios_input_baud_rate wk_before_tty_termios_input_baud_rate
#define tty_termios_encode_baud_rate wk_before_tty_termios_encode_baud_rate
#define tty_encode_baud_rate wk_before_tty_encode_baud_rate
#include "before-source.c"
#else
#define tty_termios_baud_rate wk_fixed_tty_termios_baud_rate
#define tty_termios_input_baud_rate wk_fixed_tty_termios_input_baud_rate
#define tty_termios_encode_baud_rate wk_fixed_tty_termios_encode_baud_rate
#define tty_encode_baud_rate wk_fixed_tty_encode_baud_rate
#include "fixed-source.c"
#endif
static struct klp_func wk_funcs[] = {
    {.old_name = "tty_termios_encode_baud_rate", .new_func = tty_termios_encode_baud_rate}, {}
};
static struct klp_object wk_objects[] = {{.funcs = wk_funcs}, {}};
static struct klp_patch wk_patch = {.mod = THIS_MODULE, .objs = wk_objects, .replace = true};
static int wk_init(void) { return klp_enable_patch(&wk_patch); }
static void wk_exit(void) {}
module_init(wk_init);
module_exit(wk_exit);
MODULE_LICENSE("GPL");
MODULE_INFO(livepatch, "Y");
