"""Plot published service prices; no compilation, guest run or timing correction."""
from pathlib import Path
import argparse,csv
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import numpy as np

HERE=Path(__file__).resolve().parent
DATA=HERE.parent/'accounting-service-agent-20261019'

def read(name):
 with (DATA/(name+'.csv')).open() as stream:return list(csv.DictReader(stream))

def main():
 parser=argparse.ArgumentParser(description=__doc__)
 parser.add_argument('--preview',type=Path)
 parser.add_argument('--pdf',type=Path)
 args=parser.parse_args()
 labels=['priced','priced-2','priced-3'];x=np.arange(3)
 joint={(r['boot'],r['metric']):r for r in read('joint-summary')}
 ordinary={r['boot']:r for r in read('call-summary')}
 decisions={r['boot']:r for r in read('application-summary')}
 plt.rcParams.update({'font.size':10,'svg.hashsalt':'wk-service-20261019','axes.spines.top':False,'axes.spines.right':False})
 fig,axes=plt.subplots(1,3,figsize=(15,4.7),gridspec_kw={'width_ratios':[1,1,1.1]})
 blue,orange,green='#2878B5','#C66B26','#438C61'
 a=axes[0]
 for offset,metric,color,label in [(-.18,'primary_ns',blue,'Inventory (decision)'),(.18,'joint_ns',orange,'Pair (native reference)')]:
  values=[100*float(decisions[boot]['median_gain']) if metric=='primary_ns' else 100*(1-float(joint[(boot,metric)]['proposal_over_native'])) for boot in labels]
  bars=a.bar(x+offset,values,.34,color=color,label=label)
  a.bar_label(bars,labels=[f'{v:+.1f}%'for v in values],padding=3,fontsize=9)
 a.axhline(0,color='#666666',lw=.8);a.set_ylim(-18,16)
 a.set_title('Full application windows');a.set_ylabel('Gain over matched reference (%)')
 a.legend(loc='upper left',frameon=False,fontsize=9)
 a.set_xticks(x,['Copy 1','Copy 2','Copy 3'])
 a=axes[1]
 for offset,key,color,label in [(-.24,'original_over_native','#787878','Unchanged'),(0,'proposal_over_native',blue,'Batch copy'),(.24,'adaptive_over_native',green,'Adaptive')]:
  values=[float(ordinary[boot][key])for boot in labels]
  bars=a.bar(x+offset,values,.22,color=color,label=label)
  a.bar_label(bars,labels=[f'{v:.2f}×'for v in values],padding=3,fontsize=8,rotation=0 if key=='original_over_native'else 90)
 a.axhline(1,color='#666666',lw=.8,ls='--');a.set_ylim(0,2.1)
 a.set_title('Ordinary syscall loop');a.set_ylabel('Loop cost / native')
 a.legend(loc='upper right',frameon=False,fontsize=8,ncol=1)
 a.set_xticks(x,['Copy 1','Copy 2','Copy 3'])
 a=axes[2]
 for offset,key,color,label in [(-.18,'charged_cost_ns','#787878','Charged cost (lower bound)'),(.18,'projected_credit_ns',blue,'Projected credit: 5,000 jobs')]:
  values=[float(decisions[boot][key])/1e9 for boot in labels]
  bars=a.barh(x+offset,values,.32,color=color,label=label)
  a.bar_label(bars,labels=[f'{v:,.1f}s'for v in values],padding=4,fontsize=9)
 a.set_xlim(0,2500);a.invert_yaxis();a.set_title('All three decisions: rollback')
 a.set_xlabel('Seconds');a.set_yticks(x,[f'Copy {i+1}: {decisions[b]["wins"]}/32 wins'for i,b in enumerate(labels)])
 a.legend(loc='lower right',frameon=False,fontsize=8)
 fig.suptitle('Credential-service extension: matched application benefit and deployment cost',fontsize=13,y=.98)
 fig.text(.5,.055,'Provided C IPC fixture; three probe-free loads; CLOCK_MONOTONIC. Inventory uses the faster native/unchanged decision reference; pair uses native.',ha='center',fontsize=8)
 fig.text(.5,.018,'Syscall loops include user code/clock reads. Cost includes measured failed controls. None is an isolated binding price or switching pause.',ha='center',fontsize=8)
 fig.subplots_adjust(left=.065,right=.985,bottom=.22,top=.82,wspace=.47)
 svg=HERE/'credential-service-costs.svg'
 fig.savefig(svg)
 svg.write_text('\n'.join(line.rstrip()for line in svg.read_text().splitlines())+'\n')
 if args.pdf:fig.savefig(args.pdf,metadata={'CreationDate':None,'ModDate':None})
 if args.preview:fig.savefig(args.preview,dpi=130)
 plt.close(fig)
if __name__=='__main__':main()
