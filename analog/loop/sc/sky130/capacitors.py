"""AC check of the 2,000-unit SKY130 MIM bank and the output CDS capacitor."""
from cell import *
def check():
    l=head()+['Vtest sig 0 dc 0 ac 1']
    keys=['unit','bank','cds']
    for name,w,m in zip(keys,[4,4,22],[1,2000,1]):
        l+=[f'V{name} sig {name} 0',mim(name,name,'0',w)+f' m={m}']
    l+=control('ac lin 3 400k 1Meg',[f'imag(i(V{k}))' for k in keys]+[f'real(i(V{k}))' for k in keys])
    z=run(l,'mim')
    print(list(z))
    rows=[]
    for k in keys:
        for f,re,im in zip(z['frequency'],z[f'real(i(V{k}))'],z[f'imag(i(V{k}))']):
            r=1/(re+1j*im)
            rows.append(dict(case=k,f=f,C_fF=-1e15/(2*np.pi*f*r.imag),R_ohm=r.real))
    write('caps.csv',rows)
if __name__=='__main__':check()
