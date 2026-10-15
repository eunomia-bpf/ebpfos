// SPDX-License-Identifier: GPL-2.0-only
// Native type-identity controls, including image-local wrapper names.
#define main field_relocate_main
#include "field_relocate.cpp"
#undef main
#include <filesystem>
#include <unistd.h>

namespace {
struct Shape {
 unsigned padding = 0, elements = 256, fieldOffset = 0;
 bool duplicate = false, valueTag = false, variableTag = false, differentName = false;
 bool pointer = false, enumExtension = false, otherPointee = false;
 bool qualifiedPointee = false, pointeeContract = false;
 bool extraAllocation = false;
};
unsigned fixture(const std::string &path, Shape shape) {
 btf *types = btf__new_empty();
 if (libbpf_get_error(types)) return 0;
 for (unsigned i = 0; i < shape.padding; ++i)
  btf__add_int(types, ("padding" + std::to_string(i)).c_str(), 1, 0);
 int word = btf__add_int(types, "int", 4, BTF_INT_SIGNED);
 int child = 0, member = word;
 if (shape.pointer) {
  int enumeration = btf__add_enum(types, "unrelated_enum", 4);
  if (enumeration < 1 || btf__add_enum_value(types, "original", 0) < 0 ||
      (shape.enumExtension && btf__add_enum_value(types, "added", 1) < 0)) return 0;
  child = btf__add_struct(types, shape.otherPointee ? "other" : "child", 4);
  if (child < 1 || btf__add_field(types, "value", enumeration, 0, 0) < 0) return 0;
  member = shape.qualifiedPointee ? btf__add_type_tag(types, "rcu", child) : child;
  member = btf__add_ptr(types, member);
 }
 int node = btf__add_struct(types, "node", 8);
 if (word < 1 || member < 1 || node < 1 || btf__add_field(types, "field", member, shape.fieldOffset, 0) < 0) return 0;
 int array = btf__add_array(types, word, node, shape.elements);
 int variable = btf__add_var(types, shape.differentName ? "different" : "allocation",
                            BTF_VAR_GLOBAL_ALLOCATED, array);
 int duplicate = shape.duplicate ? btf__add_var(types, "allocation", BTF_VAR_GLOBAL_ALLOCATED, array) : 0;
 int extra = shape.extraAllocation ? btf__add_var(types, "sibling", BTF_VAR_GLOBAL_ALLOCATED, array) : 0;
 int section = btf__add_datasec(types, ".bss", shape.elements * 8 * (duplicate || extra ? 2 : 1));
 if (array < 1 || variable < 1 || section < 1 ||
     btf__add_datasec_var_info(types, variable, 0, shape.elements * 8) < 0) return 0;
 if (duplicate && btf__add_datasec_var_info(types, duplicate, shape.elements * 8, shape.elements * 8) < 0) return 0;
 if (extra && btf__add_datasec_var_info(types, extra, shape.elements * 8, shape.elements * 8) < 0) return 0;
 if (shape.valueTag && btf__add_decl_tag(types, "preserve-contract", node, 0) < 0) return 0;
 if (shape.variableTag && btf__add_decl_tag(types, "preserve-allocation", variable, -1) < 0) return 0;
 if (shape.pointeeContract && btf__add_decl_tag(types, "preserve-pointee", child, -1) < 0) return 0;
 if (ebpfos::native_set::describeGlobalStorageViews(types) < 1) return 0;
 unsigned root = btf__type_by_id(types, variable)->type;
 __u32 size = 0; const void *data = btf__raw_data(types, &size);
 std::ofstream file(path, std::ios::binary);
 file.write(static_cast<const char *>(data), size); file.close(); btf__free(types);
 return file ? root : 0;
}
}

int main(int argc, char **argv) {
 if (argc != 2) return 2;
 char pattern[] = "/tmp/field-relocate-XXXXXX";
 char *directory = mkdtemp(pattern); if (!directory) return 3;
 std::string oldPath = std::string(directory) + "/old.btf", nextPath = std::string(directory) + "/next.btf";
 std::ofstream output(argv[1]); output << "control,expected_match,observed_match,passed\n";
 unsigned failures = 0;
 auto check = [&](const char *name, Shape shape, bool expected, Shape beforeShape = {}) {
  unsigned before = fixture(oldPath, beforeShape), after = fixture(nextPath, shape);
  bool matched = false;
  if (before && after) {
   ebpfos::BTF old(oldPath.c_str()), next(nextPath.c_str());
   int first = btf__add_btf(old.data, next.data);
   if (first > 0) {
    unsigned shift = first - 1;
    for (auto &[id, tags] : next.storageDeclTags) old.storageDeclTags[id + shift] = tags;
    Relocations relocation(old, next, shift);
    matched = relocation.type(before) == after;
   }
  }
  bool passed = before && after && matched == expected; failures += !passed;
  output << name << ',' << expected << ',' << matched << ',' << passed << '\n';
 };
 check("same_native_graph", {}, true);
 check("renumbered_wrapper", { .padding = 3 }, true);
 check("changed_array_extent", { .padding = 3, .elements = 255 }, false);
 check("changed_field_offset", { .padding = 3, .fieldOffset = 32 }, false);
 check("changed_value_contract", { .padding = 3, .valueTag = true }, false);
 check("changed_variable_contract", { .padding = 3, .variableTag = true }, false);
 check("different_allocation", { .padding = 3, .differentName = true }, false);
 check("ambiguous_allocation", { .padding = 3, .duplicate = true }, false);
 Shape sibling; sibling.extraAllocation = true;
 check("unreferenced_sibling_removed", { .padding = 3 }, true, sibling);
 Shape pointer; pointer.pointer = true;
 check("unchanged_pointer_cell", { .padding = 3, .pointer = true }, true, pointer);
 check("unrelated_pointee_enum_extension", { .padding = 3, .pointer = true, .enumExtension = true }, true, pointer);
 check("different_pointer_target", { .padding = 3, .pointer = true, .otherPointee = true }, false, pointer);
 check("qualified_pointer_target", { .padding = 3, .pointer = true, .qualifiedPointee = true }, false, pointer);
 check("changed_pointee_contract", { .padding = 3, .pointer = true, .pointeeContract = true }, false, pointer);
 output.close(); std::filesystem::remove_all(directory);
 return failures ? 1 : 0;
}
