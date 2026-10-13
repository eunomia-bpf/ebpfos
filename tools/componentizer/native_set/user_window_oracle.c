// SPDX-License-Identifier: GPL-2.0-only
// Diagnostic adapter only: the three complete Linux bodies remain original.
#include <linux/fs.h>
#include <linux/miscdevice.h>
#include <linux/module.h>
#include <linux/uaccess.h>
#include <asm/msr.h>
#include <asm/cpuid/api.h>
#include "user_window_api.h"

static long user_window_ioctl(struct file *file, unsigned int cmd, unsigned long arg)
{
	struct user_window_ioctl data;
	const void __user *source;
	long count;

	(void)file;
	if (cmd != USER_WINDOW_IOCTL)
		return -ENOTTY;
	if (copy_from_user(&data, (void __user *)arg, sizeof(data)))
		return -EFAULT;
	count = data.request.count;
	if (count > USER_WINDOW_BYTES ||
	    (count < 0 && data.request.operation <= USER_WINDOW_ZERO && data.request.operation != USER_WINDOW_LENGTH))
		return -EINVAL;
	source = (const void __user *)data.request.address;
	data.observation.guard_before = USER_WINDOW_GUARD;
	data.observation.guard_after = USER_WINDOW_GUARD;
	memset(data.observation.destination, 0xa5, USER_WINDOW_BYTES);
	switch (data.request.operation) {
	case USER_WINDOW_COPY:
		data.observation.returned = strncpy_from_user((char *)data.observation.destination, source, count);
		break;
	case USER_WINDOW_LENGTH:
		data.observation.returned = strnlen_user(source, count);
		break;
	case USER_WINDOW_ZERO:
		data.observation.returned = check_zeroed_user(source, count);
		break;
	case USER_WINDOW_READ_1:
		data.observation.returned = get_user(*((u8 *)data.observation.destination), (const u8 __user *)source);
		break;
	case USER_WINDOW_READ_2:
		data.observation.returned = get_user(*((u16 *)data.observation.destination), (const u16 __user *)source);
		break;
	case USER_WINDOW_READ_4:
		data.observation.returned = get_user(*((u32 *)data.observation.destination), (const u32 __user *)source);
		break;
	case USER_WINDOW_READ_8:
		data.observation.returned = get_user(*((u64 *)data.observation.destination), (const u64 __user *)source);
		break;
	case USER_WINDOW_BLOCK_TO:
		if (count < 0) return -EINVAL;
		for (unsigned byte = 0; byte < USER_WINDOW_BYTES; byte++)
			data.observation.destination[byte] = (u8)(count + byte * 17);
		data.observation.returned = copy_to_user((void __user *)source, data.observation.destination, count);
		break;
	case USER_WINDOW_BLOCK_FROM:
		if (count < 0) return -EINVAL;
		data.observation.returned = copy_from_user(data.observation.destination, source, count);
		break;
	case USER_WINDOW_MSR:
	{
		u32 index = (u32)data.request.address;
#ifdef USER_WINDOW_MSR_FAULT_WRITES
		__wrmsrq(0xdeadbeefU, 0);
		__wrmsrq(0xdeadbeefU, 0x1234567887654321ULL);
		__wrmsrq(0xdeadbeefU, ~0ULL);
		(void)__rdmsr(0xdeadbeefU);
#endif
		u64 value = __rdmsr(index);
		data.observation.returned = (long)(index == 0xc0000082U ? value >> 32 : value);
		break;
	}
	case USER_WINDOW_CPUID:
	{
		u32 eax = (u32)data.request.address, ebx = 0;
		u32 ecx = (u32)count, edx = 0;
		native_cpuid(&eax, &ebx, &ecx, &edx);
		((u32 *)data.observation.destination)[0] = eax;
		((u32 *)data.observation.destination)[1] = ebx;
		((u32 *)data.observation.destination)[2] = ecx;
		((u32 *)data.observation.destination)[3] = edx;
		data.observation.returned = 0;
		break;
	}
	default:
		return -EINVAL;
	}
	return copy_to_user((void __user *)arg, &data, sizeof(data)) ? -EFAULT : 0;
}

static const struct file_operations user_window_ops = {
	.owner = THIS_MODULE,
	.unlocked_ioctl = user_window_ioctl,
};
static struct miscdevice user_window_device = {
	.minor = MISC_DYNAMIC_MINOR,
	.name = "sc_user_window",
	.fops = &user_window_ops,
	.mode = 0600,
};
static int __init user_window_start(void) { return misc_register(&user_window_device); }
static void __exit user_window_stop(void) { misc_deregister(&user_window_device); }
module_init(user_window_start);
module_exit(user_window_stop);
MODULE_LICENSE("GPL");
