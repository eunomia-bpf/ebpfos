// SPDX-License-Identifier: GPL-2.0
/* Native diagnostic: IRQ synchronization is not a DMA completion wait. */
#include <linux/module.h>
#include <linux/pci.h>
#include <linux/dma-mapping.h>
#include <linux/delay.h>
#include <linux/ktime.h>
#include <linux/interrupt.h>
#include <linux/wait.h>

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
static unsigned int slow_waits, generation, events_count;
static u64 issued_at;
static DECLARE_WAIT_QUEUE_HEAD(completion_wait);
struct event {
 u32 status, command, matches, poison;
 unsigned int hardirq, disabled, pc, cpu;
 u64 elapsed;
};
static struct event event;

static u32 pattern(unsigned int gen, unsigned int word)
{
 return 0x65000000U | (gen << 8) | word;
}
static u32 poison(unsigned int gen, unsigned int word)
{
 return 0xdead0000U | (gen << 8) | word;
}
static irqreturn_t interrupt(int irq, void *data)
{
 unsigned int n = READ_ONCE(events_count), word;
 u32 status = readl(mmio + IRQ_STATUS);
 struct event e = { .status = status };
 if (!(status & DMA_IRQ)) return IRQ_NONE;
 e.command = readq(mmio + COMMAND);
 e.hardirq = in_hardirq(); e.disabled = irqs_disabled();
 e.pc = preempt_count(); e.cpu = raw_smp_processor_id();
 e.elapsed = ktime_get_ns() - issued_at;
 dma_rmb();
 for (word = 0; word < WORDS; ++word) {
  u32 value = READ_ONCE(memory[DESTINATION / sizeof(u32) + word]);
  e.matches += value == pattern(generation, word);
  e.poison += value == poison(generation, word);
 }
 if (!n) event = e;
 writel(DMA_IRQ, mmio + IRQ_ACK);
 smp_store_release(&events_count, n + 1);
 wake_up(&completion_wait);
 return IRQ_HANDLED;
}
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
static void prepare_dma(u64 source, u64 destination)
{
 writeq(source, mmio + SRC); writeq(destination, mmio + DST);
 writeq(BYTES, mmio + COUNT);
}
static int __init start(void)
{
 unsigned int mode, trial, word, completed = 0, failures = 0, joins = 0, total_irqs = 0;
 bool enabled = false, region = false, handler = false;
 int error = 0;
 pdev = pci_get_device(0x1234, 0x11e8, NULL);
 if (!pdev) { error = -ENODEV; goto done; }
 error = pci_enable_device_mem(pdev);
 if (error) goto done;
 enabled = true; pci_intx(pdev, 0);
 error = pci_request_region(pdev, 0, "px3-device-irq-quiescence");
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
 error = request_irq(pdev->irq, interrupt, IRQF_SHARED, "px3-device-irq-quiescence", pdev);
 if (error) goto done;
 handler = true;
 pr_info("PX3_DMAQUIET_DEVICE vendor=%u device=%u identity=%u bar=%llu bar_bytes=%llu dma=%llu allocation=%u bytes=%u destination=%u online_cpus=%u irq_line=%u\n",
         pdev->vendor, pdev->device, readl(mmio),
         (u64)pci_resource_start(pdev, 0), (u64)pci_resource_len(pdev, 0),
         (u64)dma, ALLOCATION, BYTES, DESTINATION, num_online_cpus(), pdev->irq);
 for (mode = 0; mode < 3; ++mode)
  for (trial = 0; trial < TRIALS; ++trial) {
   unsigned int command_quiesced, status_quiesced, poison_quiesced = 0, matches_quiesced = 0;
   unsigned int events_quiesced, command_joined, status_joined, matches_joined = 0, events_joined;
   unsigned int timeout, n, unexpected = 0, guards = 0, command_final, final_status;
   unsigned int polls_slow = slow_waits;
   u64 begin, scope_ns;
   /* Device masked and handlers synchronized before state changes. */
   generation = mode * TRIALS + trial + 1;
   events_count = 0; memset(&event, 0, sizeof(event));
   for (word = 0; word < ALLOCATION / sizeof(u32); ++word)
    WRITE_ONCE(memory[word], 0xa5a5a5a5U);
   for (word = 0; word < WORDS; ++word) {
    WRITE_ONCE(memory[word], pattern(generation, word));
    WRITE_ONCE(memory[DESTINATION / sizeof(u32) + word], poison(generation, word));
   }
   dma_wmb();
   prepare_dma(dma, INTERNAL);
   writeq(1, mmio + COMMAND); wait_dma(); ++joins;
   prepare_dma(INTERNAL, dma + DESTINATION);
   if (mode != 2) pci_intx(pdev, 1);
   issued_at = ktime_get_ns(); writeq(7, mmio + COMMAND);
   /* Positive control joins the real device before the IRQ wait. */
   if (mode == 2) { wait_dma(); ++joins; }
   begin = ktime_get_ns();
   if (mode == 0) pci_intx(pdev, 0);
   else disable_irq(pdev->irq);
   synchronize_irq(pdev->irq);
   scope_ns = ktime_get_ns() - begin;
   command_quiesced = readq(mmio + COMMAND);
   status_quiesced = readl(mmio + IRQ_STATUS);
   events_quiesced = smp_load_acquire(&events_count);
   dma_rmb();
   for (word = 0; word < WORDS; ++word) {
    u32 value = READ_ONCE(memory[DESTINATION / sizeof(u32) + word]);
    poison_quiesced += value == poison(generation, word);
    matches_quiesced += value == pattern(generation, word);
   }
   if (mode != 2) { wait_dma(); ++joins; }
   command_joined = readq(mmio + COMMAND);
   status_joined = readl(mmio + IRQ_STATUS);
   events_joined = smp_load_acquire(&events_count);
   dma_rmb();
   for (word = 0; word < WORDS; ++word)
    matches_joined += READ_ONCE(memory[DESTINATION / sizeof(u32) + word]) == pattern(generation, word);
   if (mode != 0) enable_irq(pdev->irq);
   if (mode != 1) pci_intx(pdev, 1);
   timeout = !wait_event_timeout(completion_wait,
                   smp_load_acquire(&events_count) >= 1, 2 * HZ);
   pci_intx(pdev, 0); synchronize_irq(pdev->irq);
   n = smp_load_acquire(&events_count);
   command_final = readq(mmio + COMMAND); final_status = readl(mmio + IRQ_STATUS);
   for (word = 0; word < WORDS; ++word)
    unexpected += READ_ONCE(memory[DESTINATION / sizeof(u32) + word]) != pattern(generation, word);
   for (word = 0; word < ALLOCATION / sizeof(u32); ++word) {
    if (word < WORDS) guards += READ_ONCE(memory[word]) != pattern(generation, word);
    else if (word < DESTINATION / sizeof(u32) || word >= (DESTINATION + BYTES) / sizeof(u32))
     guards += READ_ONCE(memory[word]) != 0xa5a5a5a5U;
   }
   failures += !!(timeout || n != 1 || events_quiesced || events_joined ||
                 command_quiesced != (mode == 2 ? 6 : 7) ||
                 status_quiesced != (mode == 2 ? DMA_IRQ : 0) ||
                 poison_quiesced != (mode == 2 ? 0 : WORDS) ||
                 matches_quiesced != (mode == 2 ? WORDS : 0) ||
                 command_joined != 6 || status_joined != DMA_IRQ || matches_joined != WORDS ||
                 command_final != 6 || final_status || unexpected || guards ||
                 event.status != DMA_IRQ || event.command != 6 || event.matches != WORDS ||
                 event.poison || !event.hardirq || !event.disabled);
   pr_info("PX3_DMAQUIET_IRQ mode=%u trial=%u generation=%u irq_status=%u command=%u matches=%u poison=%u hardirq=%u irq_disabled=%u pc=%u cpu=%u elapsed_ns=%llu\n",
           mode, trial, generation, event.status, event.command, event.matches, event.poison,
           event.hardirq, event.disabled, event.pc, event.cpu, event.elapsed);
   ++completed; total_irqs += n;
   pr_info("PX3_DMAQUIET_CASE mode=%u trial=%u generation=%u words=%zu command_quiesced=%u status_quiesced=%u poison_quiesced=%u matches_quiesced=%u events_quiesced=%u scope_ns=%llu command_joined=%u status_joined=%u matches_joined=%u events_joined=%u events=%u timeout=%u unexpected=%u guards=%u command_final=%u final_status=%u slow_waits=%u\n",
           mode, trial, generation, WORDS, command_quiesced, status_quiesced,
           poison_quiesced, matches_quiesced, events_quiesced, scope_ns,
           command_joined, status_joined, matches_joined, events_joined, n, timeout,
           unexpected, guards, command_final, final_status, slow_waits - polls_slow);
   writel(DMA_IRQ, mmio + IRQ_ACK);
  }
done:
 if (handler) {
  pci_intx(pdev, 0); writel(DMA_IRQ, mmio + IRQ_ACK);
  free_irq(pdev->irq, pdev);
 }
 /* Device completion and handler synchronization precede buffer release. */
 if (memory) dma_free_coherent(&pdev->dev, ALLOCATION, memory, dma);
 if (pdev && enabled) pci_clear_master(pdev);
 if (mmio) pci_iounmap(pdev, mmio);
 if (region) pci_release_region(pdev, 0);
 if (enabled) pci_disable_device(pdev);
 if (pdev) pci_dev_put(pdev);
 pr_info("PX3_DMAQUIET_RESULT trials=%u words=%zu joins=%u interrupts=%u failures=%u slow_waits=%u error=%d\n",
         completed, completed * WORDS, joins, total_irqs, failures, slow_waits, error);
 return error ? error : failures ? -EINVAL : 0;
}
static void __exit finish(void) { }
module_init(start);
module_exit(finish);
MODULE_LICENSE("GPL");
MODULE_DESCRIPTION("Prototype: interrupt synchronization versus DMA buffer completion");
