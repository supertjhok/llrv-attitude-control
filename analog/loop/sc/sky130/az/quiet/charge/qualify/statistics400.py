from models import *
from scipy.integrate import simpson

def read(name):
    return np.genfromtxt(D/(name+'.csv'),delimiter=',',names=True,dtype=None,encoding='utf-8')

def integrate(a):
    f=a['Hz']
    rows=[]
    for key,lo,hi in [('LF',1.96,19.6),('upper',19.6,196000),('total',1.96,196000)]:
        sel=(f>=lo*.999999)&(f<=hi*1.000001)
        def integ(x):return simpson(x[sel]*f[sel],x=np.log(f[sel]))
        def rms(x):return 1e6*np.sqrt(integ(x))
        r,b,y=[a['sum_'+s] for s in 'ray']
        ra=a['sum_ra_re']+1j*a['sum_ra_im']
        ry=a['sum_ry_re']+1j*a['sum_ry_im']
        ay=a['sum_ay_re']+1j*a['sum_ay_im']
        # Test using the previous 0.90T read as a proxy for the physical aperture.
        H=(.999767/2000)/(1-(1-.026e-6)*np.exp(-2j*np.pi*f/F))
        resid=y+r*abs(H)**2-2*(H*ry).real
        aperture=y+b*abs(H)**2-2*(H*ay).real
        rows.append(dict(phases=a['phases'][0],band=key,rate_uV=rms(r),aperture_uV=rms(b),angle_uV=rms(y),
                    angle_from_rate_uV=rms(a['q_y']),angle_local_uV=rms(a['y_y']),rate_from_angle_uV=rms(a['y_r']),
                    read_difference_uV=rms(r+b-2*ra.real),rho_ra=integ(ra.real)/np.sqrt(integ(r)*integ(b)),
                    rho_ry=integ(ry.real)/np.sqrt(integ(r)*integ(y)),resid_read_uV=rms(resid),
                    resid_aperture_uV=rms(aperture),rho_resid=integ((ry-H.conj()*r).real)/np.sqrt(integ(r)*integ(resid))))
    return rows

def coherence(a,x):
    return (a['sum_'+x+'_re']**2+a['sum_'+x+'_im']**2)/(a['sum_'+x[0]]*a['sum_'+x[1]])

if __name__=='__main__':
    allrows=[]
    for p in (1280,2560,5120):
        a=read('joint'+str(p))
        allrows+=integrate(a)
    write('bands.csv',allrows)
    write('coherence.csv',[dict(Hz=f,rate_aperture=u,rate_angle=v,angle_phase_deg=t)
         for f,u,v,t in zip(a['Hz'],coherence(a,'ra'),coherence(a,'ry'),np.degrees(np.arctan2(-a['sum_ry_im'],a['sum_ry_re'])))])
    d=read('mismatch')
    write('spread.csv',[dict(metric=k,mean=np.mean(d[k]),sd=np.std(d[k],ddof=1),minimum=min(d[k]),maximum=max(d[k]))
                           for k in d.dtype.names[7:]])
