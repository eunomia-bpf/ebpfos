// SPDX-License-Identifier: GPL-2.0-only
// Structured host diagnostic: two different C ABIs with identical BTF layout.
#include <bpf/btf.h>
#include <bpf/libbpf.h>
#include "llvm/IR/Module.h"
#include "llvm/IRReader/IRReader.h"
#include "llvm/Support/JSON.h"
#include "llvm/Support/SourceMgr.h"
#include "llvm/Support/raw_ostream.h"
using namespace llvm;

static const btf_type *strip(const btf *types, unsigned id) {
  auto *type = btf__type_by_id(types, id);
  while (type && btf_is_mod(type)) type = btf__type_by_id(types, type->type);
  return type;
}
static bool sameLayout(const btf *types, unsigned a, unsigned b, unsigned depth = 0) {
  auto *left = strip(types, a), *right = strip(types, b);
  if (!left || !right || depth > 32 || btf_kind(left) != btf_kind(right)) return false;
  if (btf_is_int(left))
    return left->size == right->size && btf_int_encoding(left) == btf_int_encoding(right) &&
           btf_int_offset(left) == btf_int_offset(right) && btf_int_bits(left) == btf_int_bits(right);
  if (btf_is_array(left)) {
    auto *x = btf_array(left), *y = btf_array(right);
    return x->nelems == y->nelems && sameLayout(types, x->type, y->type, depth + 1);
  }
  if (!btf_is_struct(left) || left->size != right->size || btf_vlen(left) != btf_vlen(right)) return false;
  for (unsigned i = 0; i < btf_vlen(left); ++i)
    if (btf_member_bit_offset(left, i) != btf_member_bit_offset(right, i) ||
        btf_member_bitfield_size(left, i) != btf_member_bitfield_size(right, i) ||
        !sameLayout(types, btf_members(left)[i].type, btf_members(right)[i].type, depth + 1)) return false;
  return true;
}
static unsigned argument(const btf *types, const char *name, unsigned index = 1) {
  int id = btf__find_by_name_kind(types, name, BTF_KIND_FUNC);
  if (id < 1) return 0;
  auto *prototype = btf__type_by_id(types, btf__type_by_id(types, id)->type);
  return prototype && btf_is_func_proto(prototype) && btf_vlen(prototype) > index ?
         btf_params(prototype)[index].type : 0;
}
static unsigned result(const btf *types, const char *name) {
  int id = btf__find_by_name_kind(types, name, BTF_KIND_FUNC);
  if (id < 1) return 0;
  auto *prototype = btf__type_by_id(types, btf__type_by_id(types, id)->type);
  return prototype && btf_is_func_proto(prototype) ? prototype->type : 0;
}
int main(int argc, char **argv) {
  if (argc != 3) return 1;
  LLVMContext context;
  SMDiagnostic diagnostic;
  auto module = parseIRFile(argv[1], diagnostic, context);
  auto *types = btf__parse(argv[2], nullptr);
  if (!module || libbpf_get_error(types)) return 2;
  bool identical = sameLayout(types, argument(types, "s_bf_natural"), argument(types, "s_bf_packed"));
  bool identicalResult = sameLayout(types, result(types, "s_bf_return_natural"), result(types, "s_bf_return_packed"));
  json::Object rows;
  for (auto &function : *module) {
    if (!function.getName().starts_with("s_bf_") || function.isDeclaration()) continue;
    bool memory = false;
    uint64_t stackAlignment = 0;
    for (auto &arg : function.args()) {
      memory |= arg.hasByValAttr() || arg.hasStructRetAttr();
      if (arg.hasByValAttr()) stackAlignment = std::max(stackAlignment,
          function.getParamAlign(arg.getArgNo()).valueOrOne().value());
    }
    rows[function.getName()] = json::Object{{"llvm_arguments", function.arg_size()}, {"native_memory", memory},
                                         {"native_byval_alignment", stackAlignment}};
  }
  auto *natural = module->getFunction("s_bf_natural"), *packed = module->getFunction("s_bf_packed");
  bool distinct = natural && packed && natural->getArg(1)->hasByValAttr() &&
                  !packed->getArg(1)->hasByValAttr();
  auto *naturalResult = module->getFunction("s_bf_return_natural"), *packedResult = module->getFunction("s_bf_return_packed");
  bool distinctResult = naturalResult && packedResult && naturalResult->getArg(0)->hasStructRetAttr() &&
                        !packedResult->getArg(0)->hasStructRetAttr();
  bool identicalAligned = sameLayout(types, argument(types, "s_bf_bytes_natural"),
                                    argument(types, "s_bf_bytes_overaligned"));
  bool identicalAlignedResult = sameLayout(types, result(types, "s_bf_bytes_return_natural"),
                                          result(types, "s_bf_bytes_return_overaligned"));
  auto *aligned = module->getFunction("s_bf_bytes_overaligned"), *bytes = module->getFunction("s_bf_bytes_natural");
  auto *alignedResult = module->getFunction("s_bf_bytes_return_overaligned"),
       *bytesResult = module->getFunction("s_bf_bytes_return_natural");
  bool distinctAligned = aligned && bytes && aligned->getArg(1)->hasByValAttr() && !bytes->getArg(1)->hasByValAttr();
  bool distinctAlignedResult = alignedResult && bytesResult && alignedResult->getArg(0)->hasStructRetAttr() &&
                               !bytesResult->getArg(0)->hasStructRetAttr();
  bool identicalStack = sameLayout(types, argument(types, "s_bf_stack_natural", 7),
                                  argument(types, "s_bf_stack_overaligned", 7));
  auto *stack = module->getFunction("s_bf_stack_natural"), *alignedStack = module->getFunction("s_bf_stack_overaligned");
  bool distinctStack = stack && alignedStack && stack->getArg(7)->hasByValAttr() &&
      alignedStack->getArg(7)->hasByValAttr() && stack->getParamAlign(7) == Align(8) &&
      alignedStack->getParamAlign(7) == Align(16);
  outs() << json::Value(json::Object{{"same_btf_layout", identical},
                                    {"different_native_abi", distinct},
                                    {"same_btf_return_layout", identicalResult},
                                    {"different_native_return_abi", distinctResult},
                                    {"same_btf_overaligned_layout", identicalAligned},
                                    {"different_native_overaligned_abi", distinctAligned},
                                    {"same_btf_overaligned_return_layout", identicalAlignedResult},
                                    {"different_native_overaligned_return_abi", distinctAlignedResult},
                                    {"same_btf_stack_layout", identicalStack},
                                    {"different_native_stack_alignment", distinctStack},
                                    {"functions", std::move(rows)}}) << '\n';
  btf__free(types);
  return identical && distinct && identicalResult && distinctResult &&
         identicalAligned && distinctAligned && identicalAlignedResult && distinctAlignedResult &&
         identicalStack && distinctStack ? 0 : 3;
}
