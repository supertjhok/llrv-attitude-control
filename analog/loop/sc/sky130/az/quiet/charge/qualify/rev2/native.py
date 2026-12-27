from final import *
if __name__=='__main__':
    decks()
    msg,z=spice(native())
    assert 'separable source laws enabled' in msg and len(z)==11
    save('native.csv',[dict(Hz=f,PSD=p,integral_V=r) for f,p,r in z])
