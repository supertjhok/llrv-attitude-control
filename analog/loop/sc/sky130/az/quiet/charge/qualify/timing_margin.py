from screen import *
if __name__=='__main__':
    launch('advance.csv',[(c,v,125,'base',1,500,False,.12)
           for c,v in product(('tt','sf','fs','ff','ss'),(1.62,1.8,1.98))]+
           [('tt',1.8,27,s,1,1000,s!='base',.12) for s in ('bus','base','all')]+
           [('ss',1.62,-40,'base',1,1000,False,.12)])
    def plate(job):
        c,v,t=job
        a=bench(c,v,t,'base',1,500)
        i=next(i for i,s in enumerate(a) if s.startswith('wrdata '))
        a[i]+=' v(platem) v(botp) v(botm) v(vinp) v(vinm)'
        msg,z=spice(a)
        def read(ph,i):return np.interp((6+ph)/F,z[:,0],z[:,i])
        def diff(ph,i):return read(ph,i)-read(ph,i+1)
        return dict(corner=c,V=v,C=t,input_V=diff(.499,11),plates_V=diff(.499,7),
                    bottom_V=diff(.499,9),sampled_V=diff(.499,7)-diff(.499,9),
                    residual_V=diff(.939,7)-diff(.939,9))
    with ThreadPoolExecutor(6) as pool:
        write('aperture.csv',list(pool.map(plate,product(('ss','tt'),(1.62,1.8),(-40,27)))))
