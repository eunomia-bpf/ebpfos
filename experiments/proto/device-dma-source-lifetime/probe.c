// SPDX-License-Identifier: GPL-2.0
/* Native diagnostic: when does the device read a submitted DMA source? */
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
 while (readq(mmio + COMMAND) & 1) {
  if (!slow && ktime_get_ns() - start > 2000000000ULL) {
   ++slow_waits; slow = true;
  }
  /* Storage stays allocated even if the device is unusually slow. */
  usleep_range(1000, 2000);
 }
}
static u32 pattern(unsigned int gen, unsigned int word, bool changed)
{
 return (changed ? 0x75000000U : 0x65000000U) | (gen << 8) | word;
}
static void prepare_dma(u64 source, u64 destination)
{
 writeq(source, mmio + SRC); writeq(destination, mmio + DST);
 writeq(BYTES, mmio + COUNT);
}
static int __init start(void)
{
 unsigned int mode, trial, word, completed = 0, failures = 0, joins = 0;
 bool enabled = false, region = false;
 int error = 0;
 pdev = pci_get_device(0x1234, 0x11e8, NULL);
 if (!pdev) { error = -ENODEV; goto done; }
 error = pci_enable_device_mem(pdev);
 if (error) goto done;
 enabled = true; pci_intx(pdev, 0);
 error = pci_request_region(pdev, 0, "px3-device-dma-source");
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
 pr_info("PX3_DMASRC_DEVICE vendor=%u device=%u identity=%u bar=%llu bar_bytes=%llu dma=%llu allocation=%u bytes=%u destination=%u online_cpus=%u\n",
         pdev->vendor, pdev->device, readl(mmio),
         (u64)pci_resource_start(pdev, 0), (u64)pci_resource_len(pdev, 0),
         (u64)dma, ALLOCATION, BYTES, DESTINATION, num_online_cpus());
 for (mode = 0; mode < 4; ++mode)
  for (trial = 0; trial < TRIALS; ++trial) {
   unsigned int gen = mode * TRIALS + trial + 1;
   unsigned int source_old = 0, source_new = 0, returned_old = 0, returned_new = 0;
   unsigned int returned_poison = 0, unexpected = 0, guards = 0, context_errors = 0;
   unsigned int pc_original, pc_during, cpu, irq_original, polls_slow = slow_waits;
   unsigned long flags;
   u64 begin, scope_ns, completion_ns, return_ns, command_issued;
   u64 command_before_mutation, command_after_mutation, command_completed, command_returned;
   bool expect_changed = mode == 1 || mode == 2;
   for (word = 0; word < ALLOCATION / sizeof(u32); ++word)
    WRITE_ONCE(memory[word], 0xa5a5a5a5U);
   for (word = 0; word < WORDS; ++word) {
    WRITE_ONCE(memory[word], pattern(gen, word, false));
    WRITE_ONCE(memory[DESTINATION / sizeof(u32) + word], 0xdeadbeefU);
   }
   dma_wmb(); prepare_dma(dma, INTERNAL);
   pc_original = preempt_count(); irq_original = irqs_disabled();
   preempt_disable(); local_irq_save(flags);
   pc_during = preempt_count(); cpu = raw_smp_processor_id();
   begin = ktime_get_ns();
   writeq(1, mmio + COMMAND); command_issued = readq(mmio + COMMAND);
   if (mode == 2) { asm volatile("mfence" ::: "memory"); (void)readq(mmio + COMMAND); }
   command_before_mutation = readq(mmio + COMMAND);
   if (expect_changed) {
    for (word = 0; word < WORDS; ++word)
     WRITE_ONCE(memory[word], pattern(gen, word, true));
    dma_wmb();
   }
   command_after_mutation = readq(mmio + COMMAND);
   scope_ns = ktime_get_ns() - begin;
   context_errors += pc_during != preempt_count() || !irqs_disabled() ||
                     cpu != raw_smp_processor_id();
   local_irq_restore(flags); preempt_enable();
   context_errors += pc_original != preempt_count() || irq_original != irqs_disabled();
   begin = ktime_get_ns(); wait_dma(); ++joins;
   completion_ns = ktime_get_ns() - begin; command_completed = readq(mmio + COMMAND);
   if (mode == 3) {
    for (word = 0; word < WORDS; ++word)
     WRITE_ONCE(memory[word], pattern(gen, word, true));
    dma_wmb();
   }
   for (word = 0; word < WORDS; ++word) {
    source_old += READ_ONCE(memory[word]) == pattern(gen, word, false);
    source_new += READ_ONCE(memory[word]) == pattern(gen, word, true);
   }
   prepare_dma(INTERNAL, dma + DESTINATION);
   begin = ktime_get_ns(); writeq(3, mmio + COMMAND); wait_dma(); ++joins;
   return_ns = ktime_get_ns() - begin; command_returned = readq(mmio + COMMAND);
   dma_rmb();
   for (word = 0; word < WORDS; ++word) {
    u32 value = READ_ONCE(memory[DESTINATION / sizeof(u32) + word]);
    returned_old += value == pattern(gen, word, false);
    returned_new += value == pattern(gen, word, true);
    returned_poison += value == 0xdeadbeefU;
    unexpected += value != pattern(gen, word, expect_changed);
   }
   for (word = 0; word < ALLOCATION / sizeof(u32); ++word)
    if ((word >= WORDS && word < DESTINATION / sizeof(u32)) ||
        word >= (DESTINATION + BYTES) / sizeof(u32))
     guards += READ_ONCE(memory[word]) != 0xa5a5a5a5U;
   failures += !!(command_issued != 1 || command_before_mutation != 1 ||
                 command_after_mutation != 1 || command_completed != 0 || command_returned != 2 ||
                 source_old != (mode == 0 ? WORDS : 0) || source_new != (mode == 0 ? 0 : WORDS) ||
                 returned_old != (expect_changed ? 0 : WORDS) ||
                 returned_new != (expect_changed ? WORDS : 0) ||
                 returned_poison || unexpected || guards || context_errors);
   ++completed;
   pr_info("PX3_DMASRC_CASE mode=%u trial=%u generation=%u words=%zu command_issued=%llu command_before_mutation=%llu command_after_mutation=%llu command_completed=%llu command_returned=%llu source_old=%u source_new=%u returned_old=%u returned_new=%u returned_poison=%u unexpected=%u guards=%u context_errors=%u pc_during=%u cpu=%u scope_ns=%llu completion_ns=%llu return_ns=%llu slow_waits=%u\n",
           mode, trial, gen, WORDS, command_issued, command_before_mutation,
           command_after_mutation, command_completed, command_returned, source_old, source_new,
           returned_old, returned_new, returned_poison, unexpected, guards, context_errors,
           pc_during, cpu, scope_ns, completion_ns, return_ns, slow_waits - polls_slow);
  }
done:
 /* Every DMA command was joined while both coherent regions stayed allocated. */
 if (pdev && enabled) pci_clear_master(pdev);
 if (memory) dma_free_coherent(&pdev->dev, ALLOCATION, memory, dma);
 if (mmio) pci_iounmap(pdev, mmio);
 if (region) pci_release_region(pdev, 0);
 if (enabled) pci_disable_device(pdev);
 if (pdev) pci_dev_put(pdev);
 pr_info("PX3_DMASRC_RESULT trials=%u words=%zu joins=%u failures=%u slow_waits=%u error=%d\n",
         completed, completed * WORDS, joins, failures, slow_waits, error);
 return error ? error : failures ? -EINVAL : 0;
}
static void __exit finish(void) { }
module_init(start);
module_exit(finish);
MODULE_LICENSE("GPL");
MODULE_DESCRIPTION("Prototype: DMA source lifetime from submission through completion");
