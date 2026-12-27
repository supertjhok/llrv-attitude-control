"""Local fork PSS export with separate progress log and explicit convergence checks."""
import tempfile,subprocess,os,re
from design4 import *
from chip import NG
from fold import decode
def export(case,p,code=Code()):
    a=periodic(case,p,code)
    body='\n'.join(a)
    path=ROOT/'runs'/('r4_'+sha256(body.encode()).hexdigest()[:16])
    print(path,flush=True)
    if all((path/name).exists() for name in ('orbit.npz','native.npz')):return
    path.mkdir(exist_ok=True,parents=True)
    with tempfile.TemporaryDirectory(prefix='r4-noise-') as tmp:
        td=Path(tmp)
        (td/'.spiceinit').write_text('set ngbehavior=hsa\nset skywaterpdk\nset ng_nomodcheck\nset num_threads=1\noption klu\n')
        (td/'test.cir').write_text(body)
        (path/'test.cir').write_text(body)
        with (path/'log').open('w') as stdout,(path/'progress').open('w') as err:
            subprocess.run([NG,'-b','test.cir'],cwd=tmp,env=dict(os.environ,LLRV_BUDGET='1',LLRV_FAST='1',LLRV_DUMP='1'),
                stdout=stdout,stderr=err,timeout=1300,check=True)
        msg=(path/'log').read_text(errors='replace')+(path/'progress').read_text(errors='replace')
        assert 'aborted' not in msg and 'PSS periodic operating point retained' in msg and 'cyclostationary' in msg,msg[-800:]
        res=float(re.search('normalized residual ([0-9.eE+-]+)',msg)[1])
        assert res<=1
        data=np.loadtxt(td/'trace.dat',skiprows=1,ndmin=2)
        decode(td,path,a,data)
        np.savez_compressed(path/'native',res=res,hz=data[:,0],psd=data[:,1])
if __name__=='__main__':
    from budget4 import run
    k,n=sys.argv[1],int(sys.argv[2])
    export(k,n)
    run(k,n)
