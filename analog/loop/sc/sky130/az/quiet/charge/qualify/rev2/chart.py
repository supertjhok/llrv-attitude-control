from calibrate import *
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
navy='#153752'
red='#b55332'
green='#007966'
blue='#286584'
plt.rcParams.update({'axes.spines.right':False,'axes.spines.top':False,'text.color':navy,'axes.titlecolor':navy,
    'axes.labelcolor':navy,'axes.titleweight':'bold','axes.titlelocation':'left','font.size':10})
fig,ax=plt.subplots(2,2,figsize=(12,8))
fig.subplots_adjust(top=.795,bottom=.085,left=.09,right=.965,wspace=.29,hspace=.56)
fig.text(.09,.94,'400 kHz   /   SKY130 integrator revision 2',weight='bold',fontsize=19)
fig.text(.09,.898,'Matched process corners at 1.62, 1.80 and 1.98 V     •     −40, 27 and 125 °C     •     0.36 V differential full scale',fontsize=11)
for a in ax.flat:
    a.set_axisbelow(True)
    a.grid(axis='y',color='#d6e2e8')
old=read('../pvt.csv')[:45]
new=read('corners.csv')
assert all(tuple(x[k] for k in ('corner','V','C'))==tuple(y[k] for k in ('corner','V','C')) for x,y in zip(old,new))
for a,key,title,unit in [(ax[0,0],'pre_ppm','All 90 revised cases recover in time','Pre-sample error (ppm FS)'),
                         (ax[0,1],'gain_ppm','Cold transfer loss falls sharply','Absolute packet gain error (ppm)')]:
    for m,rows,label,col in [('o',old,'Previous',red),('s',new[:45],'Revised',green),('^',new[45:90],'Revised + wiring',blue)]:
        a.semilogy(np.arange(45),[abs(float(r[key])) for r in rows],m,color=col,label=label,ms=4)
    a.set_xticks([4,13,22,31,40],['TT','SS','FF','SF','FS'])
    if key=='pre_ppm':a.axhline(100,ls='--',lw=1,color=navy)
    a.set_title(title,pad=30)
    a.set_ylabel(unit)
    for x in np.arange(8.5,44,9):a.axvline(x,c='#d6e2e8',lw=.75)
    a.legend(loc='lower left',bbox_to_anchor=(-.015,1),borderaxespad=0,frameon=False,ncol=3,handletextpad=.18,columnspacing=1)
a=ax[1,0]
c=read('calibration.csv')[:24]
for x,label,col in [('before','Untrimmed',red),('after','Trimmed',green)]:
    a.semilogy(np.arange(1,25),[1000*abs(float(r[x+'_hold_uV'])) for r in c],'o',c=col,label=label,ms=5)
a.legend(frameon=False,ncol=2,loc='lower left',bbox_to_anchor=(0,1),borderaxespad=0)
a.set_ylabel('Absolute hold offset (nV/update)')
a.set_xlabel('Mismatch draw, checked at 70% hold')
a.set_title('Offset correction at an unseen level',pad=30)
b=ax[1,1]
data=read('noise.csv')+read('resolve.csv')
for name,col,label in [('ref',red,'Previous'),('rev2',green,'Revised')]:
    vals=[float(r['low_uV']) for r in data if r['name']==name and r['source']=='total']
    b.plot(range(3),vals,'o-',c=col,lw=2,label=label)
b.set_xticks(range(3),['2,560','5,120','10,240'])
b.set_xlabel('Phases per clock period')
b.set_ylim(32,44)
b.set_ylabel('1.96–19.6 Hz noise (µV RMS)')
b.set_title('The low-band advantage shrinks with refinement',pad=30,fontsize=11)
b.legend(frameon=False,ncol=2,loc='lower left',bbox_to_anchor=(0,1),borderaxespad=0)
fig.savefig(ROOT/'revision.png',dpi=135)
