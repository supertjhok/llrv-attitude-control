"""Feedback resistor experiment and convergence against finer-mesh references."""
from concurrent.futures import ThreadPoolExecutor
import numpy as np
from sweep import Circuit, SIZES, HERE, SEED, compile_kernel, summarize, save, pulses


def main():
    k = compile_kernel()
    cases = [(s,amp) for s in (5,20,200,1000) for amp in ('OPA189','OPA828')]
    ref = Circuit(k,seconds=102).run()
    rows, edges, checks = [], [], []
    pe = pulses(ref.events)[:230]
    with ThreadPoolExecutor(6) as pool:
        for s,name in cases:
            for rf in (20000,4990):
                c = Circuit(k,s,SIZES[s]*1e-9,name,name,seconds=102,feedback=rf)
                runs = list(pool.map(lambda i:c.run(SEED+i,'both'),range(64)))
                key = dict(S=s,amp=name,rf_ohm=rf)
                stats,(op,cl,w),_ = summarize(ref,runs,key)
                rows.append(stats)
                for j,(t,d,end) in enumerate(pe):
                    edges.append(dict(**key,firing=j+1,direction=int(d),ref_s=t,
                                      open_ms=op[:,j].mean(),open_sd_ms=op[:,j].std(),
                                      close_ms=cl[:,j].mean(),width_ms=w[:,j].mean(),
                                      width_sd_ms=w[:,j].std(),
                                      hardware_open_us=1000*op[:,j].mean()/s))
                print(s,name,rf,stats['angle_rms_deg'],stats['final_open_ms'],flush=True)
        for hz in (2000,4000,8000):
            ideal = Circuit(k,hz=hz,seconds=102).run()
            for s,name in [(20,'OPA189'),(200,'OPA828')]:
                c = Circuit(k,s,SIZES[s]*1e-9,name,name,seconds=102,feedback=4990,hz=hz)
                runs = list(pool.map(lambda i:c.run(SEED+i,'both'),range(32)))
                checks.append(summarize(ideal,runs,dict(S=s,amp=name,hz=hz,rf_ohm=4990))[0])
    save(HERE/'noise_mesh.csv',checks)
    save(HERE/'feedback_firings.csv',edges)
    save(HERE/'feedback.csv',rows)
    rows = []
    for hz in (1000,2000,4000,8000):
        ref = Circuit(k,hz=hz,seconds=102).run()
        for s,name in cases+[(1,'OPA189'),(10000,'OPA189')]:
            r = Circuit(k,s,SIZES[s]*1e-9,name,name,hz=hz,seconds=102).run()
            key = dict(S=s,amp=name,hz=hz,reference_last_s=ref.events[458,0])
            rows.append(summarize(ref,[r],key)[0])
    save(HERE/'convergence.csv',rows)


if __name__=='__main__':
    main()
