// SPDX-License-Identifier: GPL-2.0-only
// Native witness for a writer whose body exists only in module assembly.
// Link with test_pointer_field_facts.py's module-asm-writer.c.
#include <cstdio>
struct node { node *next; unsigned count; };
extern "C" void live(node *, node *);
extern "C" void module_clear(node *);
int main() {
    node target{nullptr, 37};
    for (unsigned i=0; i<1024; ++i) {
        node storage{nullptr, i};
        live(&storage, &target);
        if (storage.next != &target || storage.count != i) return 1;
        module_clear(&storage);
        if (storage.next || storage.count != i || target.count != 37) return 2;
    }
    std::puts("MODULE_ASSEMBLY_WRITES_NULL 1024 guards=2");
    return 0;
}
