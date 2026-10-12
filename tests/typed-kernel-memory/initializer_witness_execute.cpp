// SPDX-License-Identifier: GPL-2.0-only
// Private compiler-control data: the opaque instruction references object
// without an LLVM operand; object in turn points to the restored word.
#include <cstdint>
#include <cstdio>
extern "C" void *object;
extern "C" unsigned long witness_read();
int main() {
    if (!object || *static_cast<uint64_t *>(object)!=31 || witness_read()!=0)
        return 1;
    std::puts("OPAQUE_ASSEMBLY_DATA 31");
    return 0;
}
