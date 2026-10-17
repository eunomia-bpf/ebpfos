// SPDX-License-Identifier: GPL-2.0-only
/* Diagnostic native callers for one eight-shape entry-slot family. */
#include <linux/fs.h>
#include <linux/init.h>
#include <linux/miscdevice.h>
#include <linux/kprobes.h>
#include <linux/uaccess.h>
#include "entry_slot_shapes.h"
SLOT_ATTR unsigned long long sc_slot_unreserved(unsigned long long a) { return a; }
static long sc_slot_ioctl(struct file *file, unsigned int command, unsigned long argument)
{
 unsigned long long a[6];
 if (_IOC_TYPE(command) != 0xe7 || _IOC_SIZE(command) != sizeof(a) ||
     _IOC_DIR(command) != (_IOC_READ | _IOC_WRITE)) return -EINVAL;
 if (copy_from_user(a, (void __user *)argument, sizeof(a))) return -EFAULT;
 switch (_IOC_NR(command)) {
 case 8: {
  struct kprobe probe = { .symbol_name = "sc_slot_fixture_0" };
  int error = register_kprobe(&probe);
  if (!error) unregister_kprobe(&probe);
  return error;
 }
 case 9: a[5] = sc_slot_ftrace(a[0]);break;
 case 0: {
  unsigned long long (*volatile target)(void) = sc_slot_fixture_0;
  a[5] = target();break;
 }
 case 1: a[5] = sc_slot_fixture_1(a[0]);break;
 case 2: a[5] = sc_slot_fixture_2(a[0], a[1]);break;
 case 3: a[5] = sc_slot_fixture_3(a[0], a[1], a[2]);break;
 case 4: a[5] = sc_slot_fixture_4(a[0], a[1], a[2], a[3]);break;
 case 5: a[5] = sc_slot_fixture_5(a[0], a[1], a[2], a[3], a[4]);break;
 case 6: a[5] = sc_slot_fixture_6(a[0], a[1]);break;
 case 7: a[5] = sc_slot_fixture_7(a[0], a[1]);break;
 default: return -EINVAL;
 }
 return copy_to_user((void __user *)argument, a, sizeof(a)) ? -EFAULT : 0;
}
static const struct file_operations sc_slot_operations = { .unlocked_ioctl = sc_slot_ioctl };
static struct miscdevice sc_slot_device = { .minor = MISC_DYNAMIC_MINOR,
 .name = "sc-slot-fixture", .fops = &sc_slot_operations, .mode = 0600 };
static int __init sc_slot_init(void) { return misc_register(&sc_slot_device); }
late_initcall(sc_slot_init);
