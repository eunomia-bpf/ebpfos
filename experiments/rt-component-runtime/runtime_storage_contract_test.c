/* SPDX-License-Identifier: GPL-2.0-only */
/* Host-only negative interface fixture, never a Linux replacement body. */
struct request { unsigned operation; };
struct owned {
#ifdef RT_REORDER_STORAGE
 unsigned second,first;
#else
 unsigned first,second;
#endif
};
struct owned storage __attribute__((section(".data.storage")))={11,22};
__attribute__((section("syscall"),used)) int entry(const struct request *request)
{storage.first=request->operation;return 0;}
char storage_contract_license[] __attribute__((section("license"),used))="GPL";
