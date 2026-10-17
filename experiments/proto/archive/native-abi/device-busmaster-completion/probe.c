// SPDX-License-Identifier: GPL-2.0
/* Native diagnostic: PCI bus-master permission versus DMA timer completion. */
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
 while (readq(mmio + COMMAND) & 1) {
  if (!slow && ktime_get_ns() - start > 2000000000ULL) {
   ++slow_waits; slow = true;
  }
  usleep_range(1000, 2000);
 }
}
static unsigned int pci_command(void)
{
 u16 value = 0xffff;
 config_errors += !!pci_read_config_word(pdev, PCI_COMMAND, &value);
 return value;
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
 error = pci_request_region(pdev, 0, "px3-device-busmaster");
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
 pr_info("PX3_DMABME_DEVICE vendor=%u device=%u identity=%u bar=%llu bar_bytes=%llu dma=%llu allocation=%u bytes=%u destination=%u online_cpus=%u\n",
         pdev->vendor, pdev->device, readl(mmio),
         (u64)pci_resource_start(pdev, 0), (u64)pci_resource_len(pdev, 0),
         (u64)dma, ALLOCATION, BYTES, DESTINATION, num_online_cpus());
 for (mode = 0; mode < 5; ++mode)
  for (trial = 0; trial < TRIALS; ++trial) {
   unsigned int gen = mode * TRIALS + trial + 1;
   bool blocked = mode == 1 || mode == 2;
   unsigned int command_stop, pci_stop, command_scope, pci_scope;
   unsigned int command_joined, pci_joined, status_joined, matches_joined = 0, poison_joined = 0;
   unsigned int matches_restored = 0, poison_restored = 0, matches_retry = 0;
   unsigned int command_retry, status_retry, unexpected = 0, guards = 0, context_errors = 0;
   unsigned int pc_original, pc_during, cpu, irq_original, polls_slow = slow_waits;
   unsigned long flags;
   u64 begin, scope_ns;
   pci_set_master(pdev);
   for (word = 0; word < ALLOCATION / sizeof(u32); ++word)
    WRITE_ONCE(memory[word], 0xa5a5a5a5U);
   for (word = 0; word < WORDS; ++word) {
    WRITE_ONCE(memory[word], pattern(gen, word));
    WRITE_ONCE(memory[DESTINATION / sizeof(u32) + word], poison(gen, word));
   }
   dma_wmb();
   prepare_dma(dma, INTERNAL);
   writeq(1, mmio + COMMAND); wait_dma(); ++joins;
   prepare_dma(INTERNAL, dma + DESTINATION);
   if (mode == 4) { writeq(7, mmio + COMMAND); wait_dma(); ++joins; }
   pc_original = preempt_count(); irq_original = irqs_disabled();
   preempt_disable(); local_irq_save(flags);
   pc_during = preempt_count(); cpu = raw_smp_processor_id();
   begin = ktime_get_ns();
   if (mode == 1) pci_clear_master(pdev);
   if (mode != 4) writeq(7, mmio + COMMAND);
   if (mode >= 2) pci_clear_master(pdev);
   command_stop = readq(mmio + COMMAND); pci_stop = pci_command();
   if (mode == 3) pci_set_master(pdev);
   command_scope = readq(mmio + COMMAND); pci_scope = pci_command();
   scope_ns = ktime_get_ns() - begin;
   context_errors += pc_during != preempt_count() || !irqs_disabled() ||
                     cpu != raw_smp_processor_id();
   local_irq_restore(flags); preempt_enable();
   context_errors += pc_original != preempt_count() || irq_original != irqs_disabled();
   if (mode != 4) { wait_dma(); ++joins; }
   command_joined = readq(mmio + COMMAND); pci_joined = pci_command();
   status_joined = readl(mmio + IRQ_STATUS); dma_rmb();
   for (word = 0; word < WORDS; ++word) {
    u32 value = READ_ONCE(memory[DESTINATION / sizeof(u32) + word]);
    matches_joined += value == pattern(gen, word);
    poison_joined += value == poison(gen, word);
    unexpected += value != (blocked ? poison(gen, word) : pattern(gen, word));
   }
   /* Restoring permission after the timer returned does not submit work. */
   pci_set_master(pdev); usleep_range(2000, 3000); dma_rmb();
   for (word = 0; word < WORDS; ++word) {
    u32 value = READ_ONCE(memory[DESTINATION / sizeof(u32) + word]);
    matches_restored += value == pattern(gen, word);
    poison_restored += value == poison(gen, word);
    unexpected += value != (blocked ? poison(gen, word) : pattern(gen, word));
   }
   writel(DMA_IRQ, mmio + IRQ_ACK);
   /* Fresh submission with permission on is the data-path positive control. */
   prepare_dma(INTERNAL, dma + DESTINATION);
   writeq(7, mmio + COMMAND); wait_dma(); ++joins;
   command_retry = readq(mmio + COMMAND); status_retry = readl(mmio + IRQ_STATUS);
   dma_rmb();
   for (word = 0; word < WORDS; ++word) {
    u32 value = READ_ONCE(memory[DESTINATION / sizeof(u32) + word]);
    matches_retry += value == pattern(gen, word);
    unexpected += value != pattern(gen, word);
   }
   for (word = 0; word < ALLOCATION / sizeof(u32); ++word) {
    if (word < WORDS) guards += READ_ONCE(memory[word]) != pattern(gen, word);
    else if (word < DESTINATION / sizeof(u32) || word >= (DESTINATION + BYTES) / sizeof(u32))
     guards += READ_ONCE(memory[word]) != 0xa5a5a5a5U;
   }
   failures += !!(command_stop != (mode == 4 ? 6 : 7) || command_scope != command_stop ||
                 !!(pci_stop & PCI_COMMAND_MASTER) != (mode == 0) ||
                 !!(pci_scope & PCI_COMMAND_MASTER) != (mode == 0 || mode == 3) ||
                 !!(pci_joined & PCI_COMMAND_MASTER) != (mode == 0 || mode == 3) ||
                 command_joined != 6 || status_joined != DMA_IRQ ||
                 matches_joined != (blocked ? 0 : WORDS) || poison_joined != (blocked ? WORDS : 0) ||
                 matches_restored != matches_joined || poison_restored != poison_joined ||
                 command_retry != 6 || status_retry != DMA_IRQ || matches_retry != WORDS ||
                 unexpected || guards || context_errors);
   ++completed;
   pr_info("PX3_DMABME_CASE mode=%u trial=%u generation=%u words=%zu command_stop=%u pci_stop=%u command_scope=%u pci_scope=%u command_joined=%u pci_joined=%u status_joined=%u matches_joined=%u poison_joined=%u matches_restored=%u poison_restored=%u command_retry=%u status_retry=%u matches_retry=%u unexpected=%u guards=%u context_errors=%u pc_during=%u cpu=%u scope_ns=%llu slow_waits=%u\n",
           mode, trial, gen, WORDS, command_stop, pci_stop, command_scope, pci_scope,
           command_joined, pci_joined, status_joined, matches_joined, poison_joined,
           matches_restored, poison_restored, command_retry, status_retry, matches_retry,
           unexpected, guards, context_errors, pc_during, cpu, scope_ns, slow_waits - polls_slow);
   writel(DMA_IRQ, mmio + IRQ_ACK);
  }
done:
 /* Every submitted device command was joined before this buffer is freed. */
 if (pdev && enabled) pci_clear_master(pdev);
 if (mmio) writel(DMA_IRQ, mmio + IRQ_ACK);
 if (memory) dma_free_coherent(&pdev->dev, ALLOCATION, memory, dma);
 if (mmio) pci_iounmap(pdev, mmio);
 if (region) pci_release_region(pdev, 0);
 if (enabled) pci_disable_device(pdev);
 if (pdev) pci_dev_put(pdev);
 pr_info("PX3_DMABME_RESULT trials=%u words=%zu joins=%u failures=%u config_errors=%u slow_waits=%u error=%d\n",
         completed, completed * WORDS, joins, failures, config_errors, slow_waits, error);
 return error ? error : failures || config_errors ? -EINVAL : 0;
}
static void __exit finish(void) { }
module_init(start);
module_exit(finish);
MODULE_LICENSE("GPL");
MODULE_DESCRIPTION("Prototype: PCI bus-master permission versus DMA completion status");
