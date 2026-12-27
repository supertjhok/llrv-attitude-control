from final400 import *
def lower(tag):
    out=ROOT/'runs'/tag
    with np.load(out/'orbit.npz') as d:orbit=dict(d)
    f=np.geomspace(1.96,19.6,17)
    p,err=solve(orbit,f)
    with np.load(out/'bdf2_16.npz') as hi:
        np.testing.assert_allclose(p[:,-1],hi['psd'][:,0],rtol=1e-6,atol=1e-25)
        np.savez_compressed(out/'full',hz=np.r_[f[:-1],hi['hz']],psd=np.column_stack([p[:,:-1],hi['psd']]),names=hi['names'],res=err)
    print(tag,err,flush=True)
if __name__=='__main__':
    with ProcessPoolExecutor(2) as pool:list(pool.map(lower,['base5120','opt5120']))
