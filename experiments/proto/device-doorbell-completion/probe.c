// SPDX-License-Identifier: GPL-2.0
/* Native diagnostic: an emulated PCI DMA doorbell versus completion. */
#include <linux/module.h>
#include <linux/pci.h>
#include <linux/dma-mapping.h>
#include <linux/delay.h>
#include <linux/ktime.h>

#define BYTES 256
#define WORDS (BYTES / sizeof(u32))
#define ALLOCATION 1024
#define DESTINATION 512
#define INTERNAL 0x40000
#define SRC 0x80
#define DST 0x88
#define COUNT 0x90
#define COMMAND 0x98
#define TRIALS 16
static struct pci_dev *pdev;
static void __iomem *mmio;
static u32 *memory;
static dma_addr_t dma;
static unsigned int slow_waits;

static void wait_dma(void)
{
 u64 start = ktime_get_ns();
 bool slow = false;
 /* Keep the buffer allocated for the entire real transfer, even if slow. */
 while (readq(mmio + COMMAND) & 1) {
  if (!slow && ktime_get_ns() - start > 2000000000ULL) {
   ++slow_waits; slow = true;
  }
  usleep_range(1000, 2000);
 }
}
static u32 pattern(unsigned int trial, unsigned int word)
{
 return 0x65000000U | (trial << 8) | word;
}
static u32 poison(unsigned int trial, unsigned int word)
{
 return 0xdead0000U | (trial << 8) | word;
}
static void prepare_dma(u64 source, u64 destination)
{
 writeq(source, mmio + SRC); writeq(destination, mmio + DST);
 writeq(BYTES, mmio + COUNT);
}
static int __init start(void)
{
 unsigned int mode, trial, word, completed = 0, failures = 0;
 bool enabled = false, region = false;
 int error = 0;
 pdev = pci_get_device(0x1234, 0x11e8, NULL);
 if (!pdev) { error = -ENODEV; goto done; }
 error = pci_enable_device_mem(pdev);
 if (error) goto done;
 enabled = true;
 error = pci_request_region(pdev, 0, "px3-device-doorbell");
 if (error) goto done;
 region = true;
 error = dma_set_mask_and_coherent(&pdev->dev, DMA_BIT_MASK(32));
 if (error) goto done;
 mmio = pci_iomap(pdev, 0, 0);
 if (!mmio) { error = -ENOMEM; goto done; }
 pci_set_master(pdev);
 memory = dma_alloc_coherent(&pdev->dev, ALLOCATION, &dma, GFP_KERNEL);
 if (!memory) { error = -ENOMEM; goto done; }
 if (readl(mmio) != 0x010000ed) { error = -EINVAL; goto done; }
 pr_info("PX3_DMAD_DEVICE vendor=%u device=%u identity=%u bar=%llu bar_bytes=%llu dma=%llu allocation=%u bytes=%u destination=%u online_cpus=%u\n",
         pdev->vendor, pdev->device, readl(mmio),
         (u64)pci_resource_start(pdev, 0), (u64)pci_resource_len(pdev, 0),
         (u64)dma, ALLOCATION, BYTES, DESTINATION, num_online_cpus());
 for (mode = 0; mode < 4; ++mode)
  for (trial = 0; trial < TRIALS; ++trial) {
   unsigned int generation = mode * TRIALS + trial + 1;
   unsigned int old = 0, fresh = 0, unexpected = 0, final_errors = 0, guards = 0;
   unsigned int command_before = 0, command_after, command_final;
   unsigned int polls_slow = slow_waits;
   u64 begin, snapshot_ns, complete_ns;
   u32 *destination = memory + DESTINATION / sizeof(u32);
   for (word = 0; word < ALLOCATION / sizeof(u32); ++word)
    WRITE_ONCE(memory[word], 0xa5a5a5a5U);
   for (word = 0; word < WORDS; ++word)
    WRITE_ONCE(memory[word], pattern(generation, word));
   dma_wmb();
   prepare_dma(dma, INTERNAL);
   writeq(1, mmio + COMMAND); wait_dma();
   for (word = 0; word < WORDS; ++word)
    WRITE_ONCE(destination[word], poison(generation, word));
   dma_wmb();
   prepare_dma(INTERNAL, dma + DESTINATION);
   begin = ktime_get_ns();
   writeq(3, mmio + COMMAND);
   if (mode == 1) asm volatile("mfence" : : : "memory");
   if (mode == 2) command_before = readq(mmio + COMMAND);
   if (mode == 3) wait_dma();
   for (word = 0; word < WORDS; ++word) {
    u32 value = READ_ONCE(destination[word]);
    old += value == poison(generation, word);
    fresh += value == pattern(generation, word);
    unexpected += value != poison(generation, word) && value != pattern(generation, word);
   }
   snapshot_ns = ktime_get_ns() - begin;
   command_after = readq(mmio + COMMAND);
   wait_dma();
   command_final = readq(mmio + COMMAND);
   dma_rmb();
   complete_ns = ktime_get_ns() - begin;
   for (word = 0; word < WORDS; ++word)
    final_errors += READ_ONCE(destination[word]) != pattern(generation, word);
   for (word = 0; word < ALLOCATION / sizeof(u32); ++word) {
    if (word < WORDS) guards += READ_ONCE(memory[word]) != pattern(generation, word);
    else if (word < DESTINATION / sizeof(u32) || word >= (DESTINATION + BYTES) / sizeof(u32))
     guards += READ_ONCE(memory[word]) != 0xa5a5a5a5U;
   }
   failures += !!(unexpected || final_errors || guards || (command_final & 1) ||
                 (mode == 3 && old));
   ++completed;
   pr_info("PX3_DMAD_CASE mode=%u trial=%u generation=%u words=%zu old=%u fresh=%u unexpected=%u readback_valid=%u command_before=%u command_after=%u command_final=%u final_errors=%u guards=%u slow_waits=%u snapshot_ns=%llu complete_ns=%llu\n",
           mode, trial, generation, WORDS, old, fresh, unexpected, mode == 2,
           command_before, command_after, command_final, final_errors, guards,
           slow_waits - polls_slow, snapshot_ns, complete_ns);
  }
done:
 /* Every submitted DMA was joined before this buffer can be released. */
 if (memory) dma_free_coherent(&pdev->dev, ALLOCATION, memory, dma);
 if (pdev && enabled) pci_clear_master(pdev);
 if (mmio) pci_iounmap(pdev, mmio);
 if (region) pci_release_region(pdev, 0);
 if (enabled) pci_disable_device(pdev);
 if (pdev) pci_dev_put(pdev);
 pr_info("PX3_DMAD_RESULT trials=%u words=%zu transfers=%u failures=%u slow_waits=%u error=%d\n",
         completed, completed * WORDS, completed * 2, failures, slow_waits, error);
 return error ? error : failures ? -EINVAL : 0;
}
static void __exit finish(void) { }
module_init(start);
module_exit(finish);
MODULE_LICENSE("GPL");
MODULE_DESCRIPTION("Prototype: CPU fence and MMIO readback versus actual DMA completion");
