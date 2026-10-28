// SPDX-License-Identifier: GPL-2.0-only
#include <linux/bpf.h>
#include <linux/module.h>
#include <linux/miscdevice.h>
#include <linux/uaccess.h>
#include "stack_types.h"
/* Separate native bodies make an unchanged/fallback entry observable. */
noinline __used word compiled7(word a,word b,word c,word d,word e,word f,word g) { return 0; }
noinline __used word compiled10(word a,word b,word c,word d,word e,word f,word g,word h,word i,word j) { return 0; }
noinline __used word compiled_byval(struct abi_wide value,word input) { return 0; }
noinline __used word compiled_rollback(word a,word b,word c,word d,word e,struct abi_pair value,word z) { return 0; }
noinline __used struct abi_wide compiled_sret(word input) { return (struct abi_wide){}; }
noinline __used word compiled_pairarg(struct abi_pair value,word input) { return 0; }
noinline __used struct abi_packed compiled_packed(word input) { return (struct abi_packed){}; }
EXPORT_SYMBOL_GPL(compiled_pairarg);
EXPORT_SYMBOL_GPL(compiled_packed);
EXPORT_SYMBOL_GPL(compiled7);
EXPORT_SYMBOL_GPL(compiled10);
EXPORT_SYMBOL_GPL(compiled_byval);
EXPORT_SYMBOL_GPL(compiled_rollback);
EXPORT_SYMBOL_GPL(compiled_sret);
static unsigned long volatile native_targets[] = {
 (unsigned long)compiled7,(unsigned long)compiled10,(unsigned long)compiled_byval,
 (unsigned long)compiled_rollback,(unsigned long)compiled_sret,
 (unsigned long)compiled_pairarg,(unsigned long)compiled_packed
};
static long stack_ioctl(struct file *file, unsigned int command, unsigned long address)
{
 struct stack_request request;
 struct bpf_prog *program;
 unsigned long entry;
 word x;
 long error = -EINVAL;
 command -= STACK_REQUEST_BASE;
 bool native_target = command & 0x100U;
 command &= ~0x100U;
 if (command >= 7 || copy_from_user(&request, (void __user *)address, sizeof(request))) return -EINVAL;
 program = bpf_prog_get_type(request.fd, native_target ? BPF_PROG_TYPE_TRACING : BPF_PROG_TYPE_SYSCALL);
 if (IS_ERR(program)) return PTR_ERR(program);
 if (!program->aux->func || program->aux->func_cnt != 2 || !program->aux->func[1]->jited ||
     (!program->aux->trusted_kernel && !program->aux->func_info_aux[1].verified)) goto out;
 entry = native_target ? READ_ONCE(native_targets[command]) : (unsigned long)program->aux->func[1]->bpf_func;
 request.tier = program->aux->trusted_kernel ? 1 : 0;
 x = request.input;
 switch (command) {
 case 0: {
  word (*fn)(word,word,word,word,word,word,word) = (void *)entry;
  request.result = fn(x,x+1,x+2,x+3,x+4,x+5,x+6);
  break;
 }
 case 1: {
  word (*fn)(word,word,word,word,word,word,word,word,word,word) = (void *)entry;
  request.result = fn(x,x+1,x+2,x+3,x+4,x+5,x+6,x+7,x+8,x+9);
  break;
 }
 case 2: {
  word (*fn)(struct abi_wide,word) = (void *)entry;
  struct abi_wide value = {x,x+1,x+2};
  request.result = fn(value,x+3);
  break;
 }
 case 3: {
  word (*fn)(word,word,word,word,word,struct abi_pair,word) = (void *)entry;
  struct abi_pair value = {x+5,x+6};
  request.result = fn(x,x+1,x+2,x+3,x+4,value,x+7);
  break;
 }
 case 4: {
  struct abi_wide (*fn)(word) = (void *)entry;
  struct abi_wide value = fn(x);
  request.result = value.a;request.result2 = value.b;request.result3 = value.c;
  break;
 }
 case 5: {
  word (*fn)(struct abi_pair,word) = (void *)entry;
  struct abi_pair value={x,x+1};
  request.result=fn(value,x+2);
  break;
 }
 case 6: {
  struct abi_packed (*fn)(word) = (void *)entry;
  struct abi_packed value=fn(x);
  request.result=value.tag;request.result2=value.value;
  break;
 }
 }
 error = copy_to_user((void __user *)address, &request, sizeof(request)) ? -EFAULT : 0;
out:
 bpf_prog_put(program);return error;
}
static const struct file_operations stack_fops = {.owner=THIS_MODULE,.unlocked_ioctl=stack_ioctl};
static struct miscdevice stack_device = {.minor=MISC_DYNAMIC_MINOR,.name="p_native_stack",.fops=&stack_fops};
static int __init stack_init(void) { return misc_register(&stack_device); }
static void __exit stack_exit(void) { misc_deregister(&stack_device); }
module_init(stack_init);
module_exit(stack_exit);
MODULE_LICENSE("GPL");
MODULE_DESCRIPTION("P native stack ABI execution fixture");
