"""Run a matched TI macromodel study. Results are local to this folder."""
from phase import *
import argparse


CASES=[(s,None) for s in (200,100,1000,5000,1,2,5,10,20,50,500,2000,10000)]+[(200,'140'),(200,'828')]


def tag(s,m):
    return str(s)+('_'+m if m else '')


def variant(s,m,key):
    if key=='tuned':
        return tune(s,m)
    if key=='onepole':
        # Recompute the previous single-pole delay prescription for an alternative part.
        from optimize import correction
        from performance import PARTS
        parts,r10,r15,c5,c1,_=values(s,m)
        fg=[PARTS['OPA'+x] for x in parts]
        pp=[(fg[0],2*r10,r10,10e-12),(fg[1],.4/(s*c5),1e4/c5,c5),
            (fg[2],r15,r15,10e-12),(fg[3],np.pi/(1.8*s*c1),1e4/c1,c1)]
        return tuple(np.round(1e12*correction(pp),1))
    return key


def ac(s,m,lead,key):
    text=net(s,m,lead,ac=True)
    return cached('ac_'+tag(s,m)+key,text)


def cached(name,text):
    path=WORK/(name+'.cir')
    log=path.with_suffix('.log')
    output=path.with_suffix('.raw')
    if path.exists() and output.exists() and log.exists() and path.read_text().replace('threads=1 ','')==text:
        report=log.read_text(errors='replace')
        if 'Total elapsed time:' in report and not any(t in report.upper() for t in ('WARNING:','ERROR:')):
            return output
    return run(name,text.replace('.options ','.options threads=1 '),timeout=1000)


def tune(s,m):
    key='onepole' if m else 'original'
    lead=variant(s,m,key)
    r=summary(ac(s,m,lead,key),s,m,lead)
    return r['target10_pF'],r['target15_pF']


def ac_suite():
    rows=[]
    for s,m in CASES:
        for key in ['onepole' if m else 'original','tuned','bare']:
            lead=variant(s,m,key)
            path=ac(s,m,lead,key)
            rows.append(dict(name=tag(s,m),case=key,**summary(path,s,m,lead)))
        save(HERE/'phase.csv',rows)


def transient(s,m,key,step=1000,trip=.2,stop=102):
    ideal=key=='ref'
    lead=variant(s,m,key) if not ideal else 'bare'
    text=net(s,None if ideal else m,lead,limit=step,trip=trip,duration=stop,method='gear',ref=ideal)
    text=text.replace('reltol=1e-6','reltol=1e-4')
    # Direct Newton can return an impossible operating point for the reset
    # integrators at low S. Start with Gmin stepping in those cases.
    if s<=100 and not ideal:
        text=text.replace('.options ','.options noopiter ')
    ending='' if (step,trip,stop)==(1000,.2,102) else f'_{step}_{trip}_{stop}'
    return cached('ti'+tag(s,None if ideal else m)+key+ending,text)


def run_cases(ids,step,trip,stop):
    for s,m in CASES:
        if tag(s,m) not in ids:
            continue
        for key in ('ref','bare','onepole' if m else 'original','tuned'):
            transient(s,m,key,step,trip,stop)


if __name__=='__main__':
    a=argparse.ArgumentParser()
    a.add_argument('--ac',action='store_true')
    a.add_argument('--cases',nargs='+')
    a.add_argument('--step',type=int,default=1000)
    a.add_argument('--trip',type=float,default=.2)
    a.add_argument('--stop',type=int,default=102)
    args=a.parse_args()
    if args.ac: ac_suite()
    if args.cases: run_cases(args.cases,args.step,args.trip,args.stop)
