// SPDX-License-Identifier: GPL-2.0-only OR MIT
#include <linux/bpf.h>
#include <linux/btf.h>
#include <linux/btf_ids.h>
#include <linux/module.h>
#include <linux/miscdevice.h>
#include <linux/uaccess.h>
#include "types.h"
__bpf_kfunc_start_defs();
__bpf_kfunc word p_abi_sum6(word a, word b, word c, word d, word e, word f)
{
 return a*7 + b*11 + c*13 + d*17 + e*19 + f*23;
}
__bpf_kfunc struct abi_pair p_abi_pair(word input) { return abi_pair_expected(input); }
static word one(word input) { return input*13; }
static struct abi_padded padded(word input)
{
 struct abi_padded result = { input*31 ^ 0x47d9a206bf351c8eUL };
 return result;
}
static const struct p_abi_ops operations = { p_abi_sum6, p_abi_pair, one, padded };
__bpf_kfunc const struct p_abi_ops *p_abi_operations(void) { return &operations; }
__bpf_kfunc_end_defs();
BTF_KFUNCS_START(p_abi_ids)
BTF_ID_FLAGS(func, p_abi_sum6)
BTF_ID_FLAGS(func, p_abi_pair)
BTF_ID_FLAGS(func, p_abi_operations)
BTF_KFUNCS_END(p_abi_ids)
static const struct btf_kfunc_id_set p_abi_set = { .owner = THIS_MODULE, .set = &p_abi_ids };
/* Test the independently verified member through a real native C call.
 * This fixture does not install a link or provide a product call boundary.
 */
static long abi_ioctl(struct file *file, unsigned int command, unsigned long address)
{
 struct abi_request request;
 struct bpf_prog *program;
 unsigned int i;
 long error = -EINVAL;
 if (command != ABI_REQUEST || copy_from_user(&request, (void __user *)address, sizeof(request)))
  return -EINVAL;
 program = bpf_prog_get_type(request.fd, BPF_PROG_TYPE_SYSCALL);
 if (IS_ERR(program)) return PTR_ERR(program);
 if (!program->aux->btf || !program->aux->func_info || !program->aux->func_info_aux ||
     program->aux->func_cnt != 2)
  goto out;
 for (i = 1; i < program->aux->func_cnt && i < program->aux->func_info_cnt; i++) {
  const struct btf_type *fn = btf_type_by_id(program->aux->btf, program->aux->func_info[i].type_id);
  word x = request.input;
  six_fn entry;
  const struct btf_type *proto;
  if (!fn || !btf_type_is_func(fn) || btf_func_linkage(fn) != BTF_FUNC_GLOBAL) continue;
  proto = btf_type_by_id(program->aux->btf, fn->type);
  if (!proto || !btf_type_is_func_proto(proto) || (btf_type_vlen(proto) != 6 && btf_type_vlen(proto) != 1)) continue;
  if (!program->aux->func_info_aux[i].verified || !program->aux->func[i]->jited ||
      program->aux->func[i]->aux->priv_stack_ptr) goto out;
  if (btf_type_vlen(proto) == 6) {
   entry = (six_fn)(unsigned long)program->aux->func[i]->bpf_func;
   request.result = entry(x, x+1, x^0x55, x*3, x>>3, x^0x8a645c3e72b10d9fUL);
  } else {
   pair_fn pair_entry = (pair_fn)(unsigned long)program->aux->func[i]->bpf_func;
   struct abi_pair result = pair_entry(x);
   request.result = result.lo;
   request.result2 = result.hi;
  }
  error = copy_to_user((void __user *)address, &request, sizeof(request)) ? -EFAULT : 0;
  break;
 }
out:
 bpf_prog_put(program);
 return error;
}
static const struct file_operations abi_fops = { .owner = THIS_MODULE, .unlocked_ioctl = abi_ioctl };
static struct miscdevice abi_device = { .minor = MISC_DYNAMIC_MINOR, .name = "p_native_abi", .fops = &abi_fops };
static int __init abi_init(void)
{
 int error = register_btf_kfunc_id_set(BPF_PROG_TYPE_SYSCALL, &p_abi_set);
 return error ?: misc_register(&abi_device);
}
static void __exit abi_exit(void) { misc_deregister(&abi_device); }
module_init(abi_init);
module_exit(abi_exit);
MODULE_LICENSE("GPL");
MODULE_DESCRIPTION("P native ABI differential test fixture");
