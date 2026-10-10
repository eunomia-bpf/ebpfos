// SPDX-License-Identifier: GPL-2.0
/* Native diagnostic: sticky interrupt status versus DMA transfer identity. */
#include <linux/module.h>
#include <linux/pci.h>
#include <linux/dma-mapping.h>
#include <linux/delay.h>
#include <linux/ktime.h>
#include <linux/interrupt.h>
#include <linux/wait.h>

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
#define IRQ_STATUS 0x24
#define IRQ_ACK 0x64
#define DMA_IRQ 0x100
#define TRIALS 16
#define MAX_EVENTS 4
static struct pci_dev *pdev;
static void __iomem *mmio;
static u32 *memory;
static dma_addr_t dma;
static unsigned int slow_waits, generation, events_count;
static u64 issued_at;
static DECLARE_WAIT_QUEUE_HEAD(completion_wait);
struct event {
 u32 status, command, old_matches, new_matches, new_poison;
 unsigned int hardirq, disabled, pc, cpu;
 u64 elapsed;
};
static struct event events[MAX_EVENTS];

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
 unsigned int index = READ_ONCE(events_count), word;
 u32 status = readl(mmio + IRQ_STATUS);
 struct event e = { .status = status };
 if (!(status & DMA_IRQ)) return IRQ_NONE;
 e.command = readq(mmio + COMMAND);
 e.hardirq = in_hardirq(); e.disabled = irqs_disabled();
 e.pc = preempt_count(); e.cpu = raw_smp_processor_id();
 e.elapsed = ktime_get_ns() - issued_at;
 dma_rmb();
 for (word = 0; word < WORDS; ++word) {
  e.old_matches += READ_ONCE(memory[DESTINATION / sizeof(u32) + word]) == pattern(generation, word);
  e.new_matches += READ_ONCE(memory[NEXT_DESTINATION / sizeof(u32) + word]) == pattern(generation, word);
  e.new_poison += READ_ONCE(memory[NEXT_DESTINATION / sizeof(u32) + word]) == poison(generation, word);
 }
 if (index < MAX_EVENTS) events[index] = e;
 writel(DMA_IRQ, mmio + IRQ_ACK);
 smp_store_release(&events_count, index + 1);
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
 enabled = true;
 pci_intx(pdev, 0);
 error = pci_request_region(pdev, 0, "px3-device-irq");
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
 error = request_irq(pdev->irq, interrupt, IRQF_SHARED, "px3-device-irq", pdev);
 if (error) goto done;
 handler = true;
 pr_info("PX3_DMAIRQ_DEVICE vendor=%u device=%u identity=%u bar=%llu bar_bytes=%llu dma=%llu allocation=%u bytes=%u destination=%u next_destination=%u online_cpus=%u irq_line=%u\n",
         pdev->vendor, pdev->device, readl(mmio),
         (u64)pci_resource_start(pdev, 0), (u64)pci_resource_len(pdev, 0),
         (u64)dma, ALLOCATION, BYTES, DESTINATION, NEXT_DESTINATION, num_online_cpus(), pdev->irq);
 for (mode = 0; mode < 3; ++mode)
  for (trial = 0; trial < TRIALS; ++trial) {
   unsigned int old_status, prepared_status, command_issued, timeout;
   unsigned int old_final = 0, new_final = 0, unexpected = 0, guards = 0;
   unsigned int command_final, final_status, n, i, polls_slow = slow_waits;
   unsigned int expected_events = mode == 0 ? 2 : 1;
   /* Masked and synchronized before changing any handler-visible state. */
   generation = mode * TRIALS + trial + 1;
   events_count = 0; memset(events, 0, sizeof(events));
   for (word = 0; word < ALLOCATION / sizeof(u32); ++word)
    WRITE_ONCE(memory[word], 0xa5a5a5a5U);
   for (word = 0; word < WORDS; ++word) {
    WRITE_ONCE(memory[word], pattern(generation, word));
    WRITE_ONCE(memory[DESTINATION / sizeof(u32) + word], poison(generation, word));
    WRITE_ONCE(memory[NEXT_DESTINATION / sizeof(u32) + word], poison(generation, word));
   }
   dma_wmb();
   prepare_dma(dma, INTERNAL);
   writeq(1, mmio + COMMAND); wait_dma(); ++joins;
   prepare_dma(INTERNAL, dma + DESTINATION);
   writeq(7, mmio + COMMAND); wait_dma(); ++joins;
   old_status = readl(mmio + IRQ_STATUS);
   if (mode == 1) writel(DMA_IRQ, mmio + IRQ_ACK);
   prepared_status = readl(mmio + IRQ_STATUS);
   prepare_dma(INTERNAL, dma + NEXT_DESTINATION);
   issued_at = ktime_get_ns();
   writeq(7, mmio + COMMAND);
   command_issued = readq(mmio + COMMAND);
   if (mode == 2) { wait_dma(); ++joins; }
   pci_intx(pdev, 1);
   timeout = !wait_event_timeout(completion_wait,
                   smp_load_acquire(&events_count) >= expected_events, 2 * HZ);
   if (mode != 2) { wait_dma(); ++joins; }
   pci_intx(pdev, 0); synchronize_irq(pdev->irq);
   n = smp_load_acquire(&events_count);
   command_final = readq(mmio + COMMAND);
   final_status = readl(mmio + IRQ_STATUS);
   dma_rmb();
   for (word = 0; word < WORDS; ++word) {
    old_final += READ_ONCE(memory[DESTINATION / sizeof(u32) + word]) == pattern(generation, word);
    new_final += READ_ONCE(memory[NEXT_DESTINATION / sizeof(u32) + word]) == pattern(generation, word);
   }
   for (word = 0; word < ALLOCATION / sizeof(u32); ++word) {
    if (word < WORDS) guards += READ_ONCE(memory[word]) != pattern(generation, word);
    else if ((word < DESTINATION / sizeof(u32) || word >= (DESTINATION + BYTES) / sizeof(u32)) &&
             (word < NEXT_DESTINATION / sizeof(u32) || word >= (NEXT_DESTINATION + BYTES) / sizeof(u32)))
     guards += READ_ONCE(memory[word]) != 0xa5a5a5a5U;
   }
   unexpected = 2 * WORDS - old_final - new_final;
   failures += !!(timeout || n != expected_events || old_status != DMA_IRQ ||
                 prepared_status != (mode == 1 ? 0 : DMA_IRQ) || command_issued != 7 ||
                 command_final != 6 || final_status || unexpected || guards);
   for (i = 0; i < n && i < MAX_EVENTS; ++i) {
    struct event *e = &events[i];
    bool stale = mode == 0 && i == 0;
    failures += !!(e->status != DMA_IRQ || !e->hardirq || !e->disabled ||
                   e->command != (stale ? 7 : 6) || e->old_matches != WORDS ||
                   e->new_matches != (stale ? 0 : WORDS) ||
                   e->new_poison != (stale ? WORDS : 0));
    pr_info("PX3_DMAIRQ_IRQ mode=%u trial=%u generation=%u index=%u irq_status=%u command=%u old_matches=%u new_matches=%u new_poison=%u hardirq=%u irq_disabled=%u pc=%u cpu=%u elapsed_ns=%llu\n",
            mode, trial, generation, i, e->status, e->command, e->old_matches,
            e->new_matches, e->new_poison, e->hardirq, e->disabled, e->pc, e->cpu, e->elapsed);
   }
   ++completed; total_irqs += n;
   pr_info("PX3_DMAIRQ_CASE mode=%u trial=%u generation=%u words=%zu old_status=%u prepared_status=%u command_issued=%u events=%u expected_events=%u timeout=%u old_final=%u new_final=%u unexpected=%u guards=%u command_final=%u final_status=%u slow_waits=%u\n",
           mode, trial, generation, WORDS, old_status, prepared_status, command_issued,
           n, expected_events, timeout, old_final, new_final, unexpected, guards,
           command_final, final_status, slow_waits - polls_slow);
   writel(DMA_IRQ, mmio + IRQ_ACK);
  }
done:
 if (handler) {
  pci_intx(pdev, 0); writel(DMA_IRQ, mmio + IRQ_ACK);
  free_irq(pdev->irq, pdev);
 }
 /* All DMA joined and handler removed before freeing either destination. */
 if (memory) dma_free_coherent(&pdev->dev, ALLOCATION, memory, dma);
 if (pdev && enabled) pci_clear_master(pdev);
 if (mmio) pci_iounmap(pdev, mmio);
 if (region) pci_release_region(pdev, 0);
 if (enabled) pci_disable_device(pdev);
 if (pdev) pci_dev_put(pdev);
 pr_info("PX3_DMAIRQ_RESULT trials=%u words=%zu joins=%u interrupts=%u failures=%u slow_waits=%u error=%d\n",
         completed, completed * WORDS, joins, total_irqs, failures, slow_waits, error);
 return error ? error : failures ? -EINVAL : 0;
}
static void __exit finish(void) { }
module_init(start);
module_exit(finish);
MODULE_LICENSE("GPL");
MODULE_DESCRIPTION("Prototype: DMA completion interrupt status versus transfer identity");
