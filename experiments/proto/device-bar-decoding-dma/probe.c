// SPDX-License-Identifier: GPL-2.0
/* Native diagnostic: CPU register decoding versus accepted device DMA. */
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
#define IRQ_STATUS 0x24
#define IRQ_ACK 0x64
#define DMA_IRQ 0x100
#define TRIALS 16
static struct pci_dev *pdev;
static void __iomem *mmio;
static u32 *memory;
static dma_addr_t dma;
static unsigned int slow_waits, config_errors;

static void wait_dma(void)
{
 u64 start = ktime_get_ns();
 bool slow = false;
 /* Called only with PCI memory decoding restored. */
 while (readq(mmio + COMMAND) & 1) {
  if (!slow && ktime_get_ns() - start > 2000000000ULL) {
   ++slow_waits; slow = true;
  }
  usleep_range(1000, 2000);
 }
}
static u16 pci_command(void)
{
 u16 value = 0xffff;
 config_errors += !!pci_read_config_word(pdev, PCI_COMMAND, &value);
 return value;
}
static void set_command(u16 value)
{
 config_errors += !!pci_write_config_word(pdev, PCI_COMMAND, value);
}
static u32 pattern(unsigned int gen, unsigned int word)
{
 return 0x65000000U | (gen << 8) | word;
}
static u32 poison(unsigned int gen, unsigned int word)
{
 return 0xdead0000U | (gen << 8) | word;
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
 error = pci_request_region(pdev, 0, "px3-device-bar-decoding");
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
 writel(DMA_IRQ, mmio + IRQ_ACK);
 pr_info("PX3_DMABAR_DEVICE vendor=%u device=%u identity=%u bar=%llu bar_bytes=%llu dma=%llu allocation=%u bytes=%u destination=%u online_cpus=%u\n",
         pdev->vendor, pdev->device, readl(mmio),
         (u64)pci_resource_start(pdev, 0), (u64)pci_resource_len(pdev, 0),
         (u64)dma, ALLOCATION, BYTES, DESTINATION, num_online_cpus());
 for (mode = 0; mode < 3; ++mode)
  for (trial = 0; trial < TRIALS; ++trial) {
   unsigned int gen = mode * TRIALS + trial + 1;
   unsigned int command_before, pci_scope, identity_scope, status_scope;
   unsigned int poison_scope = 0, matches_scope = 0, identity_waited, pci_waited;
   unsigned int matches_waited = 0, ram_timeout = 0, identity_restored;
   unsigned int command_final, status_final, matches_final = 0, unexpected = 0, guards = 0;
   unsigned int context_errors = 0, pc_original, pc_during, cpu, irq_original;
   unsigned int polls_slow = slow_waits;
   u16 original_config;
   unsigned long flags;
   u64 begin, scope_ns, ram_wait_ns, command_scope, command_waited;
   original_config = pci_command();
   for (word = 0; word < ALLOCATION / sizeof(u32); ++word)
    WRITE_ONCE(memory[word], 0xa5a5a5a5U);
   for (word = 0; word < WORDS; ++word) {
    WRITE_ONCE(memory[word], pattern(gen, word));
    WRITE_ONCE(memory[DESTINATION / sizeof(u32) + word], poison(gen, word));
   }
   dma_wmb(); prepare_dma(dma, INTERNAL);
   writeq(1, mmio + COMMAND); wait_dma(); ++joins;
   prepare_dma(INTERNAL, dma + DESTINATION);
   if (mode == 2) { writeq(7, mmio + COMMAND); wait_dma(); ++joins; }
   pc_original = preempt_count(); irq_original = irqs_disabled();
   preempt_disable(); local_irq_save(flags);
   pc_during = preempt_count(); cpu = raw_smp_processor_id();
   begin = ktime_get_ns();
   if (mode != 2) writeq(7, mmio + COMMAND);
   command_before = readq(mmio + COMMAND);
   if (mode != 0) set_command(original_config & ~PCI_COMMAND_MEMORY);
   pci_scope = pci_command(); identity_scope = readl(mmio);
   command_scope = readq(mmio + COMMAND); status_scope = readl(mmio + IRQ_STATUS);
   dma_rmb();
   for (word = 0; word < WORDS; ++word) {
    u32 value = READ_ONCE(memory[DESTINATION / sizeof(u32) + word]);
    poison_scope += value == poison(gen, word);
    matches_scope += value == pattern(gen, word);
   }
   scope_ns = ktime_get_ns() - begin;
   context_errors += pc_during != preempt_count() || !irqs_disabled() ||
                     cpu != raw_smp_processor_id();
   local_irq_restore(flags); preempt_enable();
   context_errors += pc_original != preempt_count() || irq_original != irqs_disabled();
   begin = ktime_get_ns();
   if (mode == 0) { wait_dma(); ++joins; }
   if (mode == 1) {
    /* Observe DMA through RAM while its CPU register window is disabled. */
    while (READ_ONCE(memory[DESTINATION / sizeof(u32)]) != pattern(gen, 0)) {
     if (ktime_get_ns() - begin > 2000000000ULL) { ram_timeout = 1; break; }
     usleep_range(1000, 2000);
    }
   }
   ram_wait_ns = ktime_get_ns() - begin;
   dma_rmb();
   for (word = 0; word < WORDS; ++word)
    matches_waited += READ_ONCE(memory[DESTINATION / sizeof(u32) + word]) == pattern(gen, word);
   identity_waited = readl(mmio); command_waited = readq(mmio + COMMAND);
   pci_waited = pci_command();
   if (mode != 0) set_command(original_config);
   if (mode == 1) { wait_dma(); ++joins; }
   identity_restored = readl(mmio); command_final = readq(mmio + COMMAND);
   status_final = readl(mmio + IRQ_STATUS); dma_rmb();
   for (word = 0; word < WORDS; ++word) {
    u32 value = READ_ONCE(memory[DESTINATION / sizeof(u32) + word]);
    matches_final += value == pattern(gen, word); unexpected += value != pattern(gen, word);
   }
   for (word = 0; word < ALLOCATION / sizeof(u32); ++word) {
    if (word < WORDS) guards += READ_ONCE(memory[word]) != pattern(gen, word);
    else if (word < DESTINATION / sizeof(u32) || word >= (DESTINATION + BYTES) / sizeof(u32))
     guards += READ_ONCE(memory[word]) != 0xa5a5a5a5U;
   }
   failures += !!(command_before != (mode == 2 ? 6 : 7) ||
                 !(pci_scope & PCI_COMMAND_MASTER) || !(pci_waited & PCI_COMMAND_MASTER) ||
                 !!(pci_scope & PCI_COMMAND_MEMORY) != (mode == 0) || pci_scope != pci_waited ||
                 identity_scope != (mode == 0 ? 0x010000ed : 0) || identity_waited != identity_scope ||
                 command_scope != (mode == 0 ? 7 : 0) || command_waited != (mode == 0 ? 6 : 0) ||
                 status_scope != (0) ||
                 poison_scope != (mode == 2 ? 0 : WORDS) || matches_scope != (mode == 2 ? WORDS : 0) ||
                 matches_waited != WORDS || ram_timeout || identity_restored != 0x010000ed ||
                 command_final != 6 || status_final != DMA_IRQ || matches_final != WORDS ||
                 unexpected || guards || context_errors);
   ++completed;
   pr_info("PX3_DMABAR_CASE mode=%u trial=%u generation=%u words=%zu command_before=%u pci_scope=%u identity_scope=%u command_scope=%llu status_scope=%u poison_scope=%u matches_scope=%u identity_waited=%u command_waited=%llu pci_waited=%u matches_waited=%u ram_timeout=%u ram_wait_ns=%llu identity_restored=%u command_final=%u status_final=%u matches_final=%u unexpected=%u guards=%u context_errors=%u pc_during=%u cpu=%u scope_ns=%llu slow_waits=%u\n",
           mode, trial, gen, WORDS, command_before, pci_scope, identity_scope, command_scope,
           status_scope, poison_scope, matches_scope, identity_waited, command_waited,
           pci_waited, matches_waited, ram_timeout, ram_wait_ns, identity_restored,
           command_final, status_final, matches_final, unexpected, guards, context_errors,
           pc_during, cpu, scope_ns, slow_waits - polls_slow);
   writel(DMA_IRQ, mmio + IRQ_ACK);
  }
done:
 /* Decoding restored and every command joined before releasing storage. */
 if (pdev && enabled) pci_clear_master(pdev);
 if (mmio) writel(DMA_IRQ, mmio + IRQ_ACK);
 if (memory) dma_free_coherent(&pdev->dev, ALLOCATION, memory, dma);
 if (mmio) pci_iounmap(pdev, mmio);
 if (region) pci_release_region(pdev, 0);
 if (enabled) pci_disable_device(pdev);
 if (pdev) pci_dev_put(pdev);
 pr_info("PX3_DMABAR_RESULT trials=%u words=%zu joins=%u failures=%u config_errors=%u slow_waits=%u error=%d\n",
         completed, completed * WORDS, joins, failures, config_errors, slow_waits, error);
 return error ? error : failures || config_errors ? -EINVAL : 0;
}
static void __exit finish(void) { }
module_init(start);
module_exit(finish);
MODULE_LICENSE("GPL");
MODULE_DESCRIPTION("Prototype: PCI BAR register decoding versus DMA continuation");
