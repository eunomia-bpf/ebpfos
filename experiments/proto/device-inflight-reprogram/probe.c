// SPDX-License-Identifier: GPL-2.0
/* Native diagnostic: reprogram or stop an in-flight emulated DMA. */
#include <linux/module.h>
#include <linux/pci.h>
#include <linux/dma-mapping.h>
#include <linux/delay.h>
#include <linux/ktime.h>

#define BYTES 256
#define WORDS (BYTES / sizeof(u32))
#define ALLOCATION 2048
#define DESTINATION 512
#define NEXT_DESTINATION 1024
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
static void prepare_dma(u64 source, u64 destination, u64 count)
{
 writeq(source, mmio + SRC); writeq(destination, mmio + DST);
 writeq(count, mmio + COUNT);
}
static int __init start(void)
{
 unsigned int mode, trial, word, completed = 0, failures = 0;
 bool enabled = false, region = false;
 int error = 0;
 unsigned int joins = 0;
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
 pr_info("PX3_DMARE_DEVICE vendor=%u device=%u identity=%u bar=%llu bar_bytes=%llu dma=%llu allocation=%u bytes=%u destination=%u next_destination=%u online_cpus=%u\n",
         pdev->vendor, pdev->device, readl(mmio),
         (u64)pci_resource_start(pdev, 0), (u64)pci_resource_len(pdev, 0),
         (u64)dma, ALLOCATION, BYTES, DESTINATION, NEXT_DESTINATION, num_online_cpus());
 for (mode = 0; mode < 3; ++mode)
  for (trial = 0; trial < TRIALS; ++trial) {
   unsigned int gen = mode * TRIALS + trial + 1;
   u32 *old_target = memory + DESTINATION / sizeof(u32);
   u32 *new_target = memory + NEXT_DESTINATION / sizeof(u32);
   unsigned int old_before = 0, new_before = 0, old_final = 0, new_final = 0;
   unsigned int new_poison = 0, unexpected = 0, guards = 0, context_errors = 0;
   unsigned int pc_original, pc_during, cpu, irq_original;
   unsigned int busy_before, busy_after, command_final, polls_slow = slow_waits;
   u64 source_after, destination_after, count_after, begin, scope_ns;
   unsigned long flags;
   for (word = 0; word < ALLOCATION / sizeof(u32); ++word)
    WRITE_ONCE(memory[word], 0xa5a5a5a5U);
   for (word = 0; word < WORDS; ++word) {
    WRITE_ONCE(memory[word], pattern(gen, word));
    WRITE_ONCE(old_target[word], poison(gen, word));
    WRITE_ONCE(new_target[word], poison(gen, word));
   }
   dma_wmb();
   prepare_dma(dma, INTERNAL, BYTES);
   writeq(1, mmio + COMMAND); wait_dma(); ++joins;
   prepare_dma(INTERNAL, dma + DESTINATION, BYTES);
   if (mode == 1) {
    writeq(3, mmio + COMMAND); wait_dma(); ++joins;
   }
   pc_original = preempt_count(); irq_original = irqs_disabled();
   preempt_disable(); local_irq_save(flags);
   pc_during = preempt_count(); cpu = raw_smp_processor_id();
   begin = ktime_get_ns();
   if (mode != 1) writeq(3, mmio + COMMAND);
   busy_before = readq(mmio + COMMAND);
   if (mode != 2) {
    /* Request the upper half into a different live destination. */
    prepare_dma(INTERNAL + BYTES / 2, dma + NEXT_DESTINATION, BYTES / 2);
    writeq(3, mmio + COMMAND);
   } else {
    /* Attempt to stop by clearing RUN while preserving direction. */
    writeq(2, mmio + COMMAND);
   }
   source_after = readq(mmio + SRC);
   destination_after = readq(mmio + DST);
   count_after = readq(mmio + COUNT);
   busy_after = readq(mmio + COMMAND);
   for (word = 0; word < WORDS; ++word) {
    old_before += READ_ONCE(old_target[word]) == poison(gen, word);
    new_before += READ_ONCE(new_target[word]) == poison(gen, word);
   }
   scope_ns = ktime_get_ns() - begin;
   context_errors += pc_during != preempt_count() || !irqs_disabled() ||
                     cpu != raw_smp_processor_id();
   local_irq_restore(flags); preempt_enable();
   context_errors += pc_original != preempt_count() || irq_original != irqs_disabled();
   wait_dma(); ++joins;
   command_final = readq(mmio + COMMAND); dma_rmb();
   for (word = 0; word < WORDS; ++word) {
    u32 o = READ_ONCE(old_target[word]), n = READ_ONCE(new_target[word]);
    old_final += o == pattern(gen, word);
    new_final += word < WORDS / 2 && n == pattern(gen, word + WORDS / 2);
    new_poison += n == poison(gen, word);
    unexpected += o != pattern(gen, word);
    unexpected += n != poison(gen, word) &&
                  !(word < WORDS / 2 && n == pattern(gen, word + WORDS / 2));
   }
   for (word = 0; word < ALLOCATION / sizeof(u32); ++word) {
    if (word < WORDS) guards += READ_ONCE(memory[word]) != pattern(gen, word);
    else if ((word < DESTINATION / sizeof(u32) || word >= (DESTINATION + BYTES) / sizeof(u32)) &&
             (word < NEXT_DESTINATION / sizeof(u32) || word >= (NEXT_DESTINATION + BYTES) / sizeof(u32)))
     guards += READ_ONCE(memory[word]) != 0xa5a5a5a5U;
   }
   failures += !!(unexpected || guards || context_errors || (command_final & 1) ||
                 old_final != WORDS ||
                 new_final != (mode == 1 ? WORDS / 2 : 0) ||
                 new_poison != (mode == 1 ? WORDS / 2 : WORDS));
   ++completed;
   pr_info("PX3_DMARE_CASE mode=%u trial=%u generation=%u words=%zu busy_before=%u busy_after=%u source_after=%llu destination_after=%llu count_after=%llu old_poison_before=%u new_poison_before=%u old_final=%u new_final=%u new_poison_final=%u unexpected=%u guards=%u context_errors=%u pc_during=%u cpu=%u command_final=%u slow_waits=%u scope_ns=%llu\n",
           mode, trial, gen, WORDS, busy_before, busy_after, source_after,
           destination_after, count_after, old_before, new_before, old_final,
           new_final, new_poison, unexpected, guards, context_errors, pc_during,
           cpu, command_final, slow_waits - polls_slow, scope_ns);
  }
done:
 /* Every submitted DMA was joined before this buffer can be released. */
 if (memory) dma_free_coherent(&pdev->dev, ALLOCATION, memory, dma);
 if (pdev && enabled) pci_clear_master(pdev);
 if (mmio) pci_iounmap(pdev, mmio);
 if (region) pci_release_region(pdev, 0);
 if (enabled) pci_disable_device(pdev);
 if (pdev) pci_dev_put(pdev);
 pr_info("PX3_DMARE_RESULT trials=%u words=%zu joins=%u failures=%u slow_waits=%u error=%d\n",
         completed, completed * WORDS, joins, failures, slow_waits, error);
 return error ? error : failures ? -EINVAL : 0;
}
static void __exit finish(void) { }
module_init(start);
module_exit(finish);
MODULE_LICENSE("GPL");
MODULE_DESCRIPTION("Prototype: in-flight DMA register changes versus joined reprogramming");
