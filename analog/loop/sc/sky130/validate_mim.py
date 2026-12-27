"""Short, slower cross-check with a PDK MIM model in every feedback branch."""
from pair import *
if __name__=='__main__':
    rows=[]
    for s in [200,500]:
        params=dict(selected(s),variant='base',cycles=7)
        rows.append(measure(('mim'+str(s),params)))
        rows.append(measure(('equiv'+str(s),dict(params,variant='equiv'))))
        text='\n'.join(pair(**params)).replace(str(PDK),'sky130A')
        (ROOT/f'mim_{s}.cir').write_text(text,encoding='ascii')
    write('full_mim.csv',rows)
