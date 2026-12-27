"""Check provenance of local cached PSS data in the simulation environment."""
from budget4 import D, read, periodic, sha256, ROOT, np

for r in read(D/'bands.csv'):
    if r['source']!='total':
        continue
    case,p=r['case'],int(r['phases'])
    a=periodic(case,p)
    tag=sha256(('\n'.join(a)).encode()).hexdigest()[:16]
    path=ROOT/'runs'/r['orbit']
    assert tag in r['orbit'],(case,p,tag,r['orbit'])
    with np.load(path/'native.npz') as native:
        assert float(native['res'])==float(r['pss'])
    with np.load(path/'orbit.npz') as orbit, np.load(D/f'{case}{p}.npz') as data:
        np.testing.assert_array_equal(orbit['names'],data['names'])
    print(case,p,tag,'verified')
