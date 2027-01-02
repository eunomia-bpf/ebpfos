// SPDX-License-Identifier: GPL-2.0-only OR MIT
#include <linux/module.h>
#include <linux/bpf.h>
#include <linux/filter.h>
#include <linux/miscdevice.h>
#include <linux/slab.h>
#include <linux/uaccess.h>
#include "fixtures/memory_move.h"

struct memory_move_request {
	u32 fd, kind;
	u64 source, destination, length, match;
};
static long check(struct file *file, unsigned int command, unsigned long argument)
{
	struct memory_move_request request;
	struct memory_move_input *native, *compiled;
	struct bpf_prog *program;
	unsigned long expected, actual, length;
	unsigned int i;
	if (copy_from_user(&request, (void __user *)argument, sizeof(request)))
		return -EFAULT;
	length = request.kind == 0 || request.kind == 3 ? 1025 :
		 request.kind == 1 ? 4096 : request.length;
	if (request.source > 64 || request.destination > 64 || length > 4096)
		return -EINVAL;
	program = bpf_prog_get_type(request.fd, BPF_PROG_TYPE_RAW_TRACEPOINT);
	if (IS_ERR(program)) return PTR_ERR(program);
	native = kmalloc(sizeof(*native), GFP_KERNEL);
	compiled = kmalloc(sizeof(*compiled), GFP_KERNEL);
	if (!native || !compiled) {
		kfree(native); kfree(compiled); bpf_prog_put(program);
		return -ENOMEM;
	}
	memset(native, 0xa5, sizeof(*native));
	native->source = request.source;
	native->destination = request.destination;
	native->length = request.length;
	native->kind = request.kind;
	for (i = 0; i < sizeof(native->bytes); i++) native->bytes[i] = i * 53 + 17;
	for (i = 0; i < sizeof(native->volatile_source.bytes); i++) {
		native->volatile_source.bytes[i] = i * 53 + request.source;
		native->volatile_destination.bytes[i] = i * 37 + request.destination;
	}
	memcpy(compiled, native, sizeof(*native));
	expected = memory_move_case(native);
	migrate_disable();
	actual = bpf_prog_run(program, compiled);
	migrate_enable();
	request.match = expected == actual && !memcmp(native, compiled, sizeof(*native));
	kfree(native); kfree(compiled); bpf_prog_put(program);
	return copy_to_user((void __user *)argument, &request, sizeof(request)) ? -EFAULT : 0;
}
static const struct file_operations operations = {.owner=THIS_MODULE, .unlocked_ioctl=check};
static struct miscdevice device = {.minor=MISC_DYNAMIC_MINOR, .name="memory_move", .fops=&operations};
static int __init start(void) { return misc_register(&device); }
static void __exit stop(void) { misc_deregister(&device); }
module_init(start);
module_exit(stop);
MODULE_LICENSE("GPL");
