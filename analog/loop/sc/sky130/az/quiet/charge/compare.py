from designs import *

def spectra(k):analyze(k,designs[k],5120,16)
if __name__=='__main__':
    with ProcessPoolExecutor(4) as pool:list(pool.map(spectra,designs))
