// SPDX-License-Identifier: GPL-2.0-only
#pragma once
#include <cstdint>
struct bpf_object;
struct bpf_program;
namespace component_link {
// Bootstrap/diagnostic description, never a runnable native route. The
// owning bpf_object must stay open while any of its descriptions are used.
struct LoadedExport {
 int program_fd = -1;
 std::uint32_t program_id = 0, btf_id = 0, function_btf_id = 0;
 std::uint32_t function_index = 0, instruction_offset = 0;
 std::uint32_t instructions = 0, jit_bytes = 0, jit_functions = 0;
 std::uint64_t handle() const {
  return (std::uint64_t(program_id) << 32) | function_btf_id;
 }
};
// Resolve a callable global subprogram in the actual loaded program. A
// context root and a private helper are different roles and are refused.
int loadedExport(bpf_object *, bpf_program *, const char *btf_name, LoadedExport &);
}
