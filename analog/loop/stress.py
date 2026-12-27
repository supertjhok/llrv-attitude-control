"""Matched hold-out simulations, including a series with broader tolerances."""
import csv
from concurrent.futures import ThreadPoolExecutor
import numpy as np
from optimize import build, trial, HERE, compile_kernel, Circuit, summarize, save


def main():
    k=compile_kernel()
    with (HERE/'designs.csv').open() as f:
        designs=[build(x) for x in csv.DictReader(f) if x['goal']=='balanced']
    rows=[]
    with ThreadPoolExecutor(6) as pool:
        for s,p,ci,ppm in designs:
            if s not in (50,100,200,1000,2000,5000):
                continue
            for case in ['standard','wide','no_lead','all25ppm','fine']:
                hz=8000 if case=='fine' else 2000
                ref=Circuit(k,seconds=102,hz=hz).run()
                lead=np.zeros(2) if case=='no_lead' else ci
                trim=np.full(4,25.) if case=='all25ppm' else ppm
                band,cap=(.2,.5) if case=='wide' else (.1,.2)
                runs=list(pool.map(lambda i:trial(k,s,p,lead,trim,i,59117,hz,band,cap),range(32)))
                row,_,_=summarize(ref,runs,dict(S=s,case=case,hz=hz))
                rows.append(row)
                print(s,case,row['angle_rms_deg'],row['firing_rms_ms'],flush=True)
            save(HERE/'stress.csv',rows)


if __name__=='__main__':
    main()
