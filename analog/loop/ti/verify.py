"""Check completeness and consistency before presenting the local TI results."""
from chart import data
from experiment import CASES, tag, WORK, HERE, VENDOR, np, hashlib
from report import complete


def verify():
    for row in data('sources'):
        assert hashlib.sha256((VENDOR/row['name']).read_bytes()).hexdigest()==row['lib_sha256']
    phase=data('phase')
    summary=data('closed_loop')
    edges=data('events')
    assert len(phase)==45
    expected={(tag(s,m),k,1000) for s,m in CASES for k in ('bare','onepole' if m else 'original','tuned')}
    expected.update(('200',k,h) for k in ('bare','original','tuned') for h in (500,250,125))
    expected.update((n,'tuned',250) for n in ('200_140','200_828'))
    expected.update((n,k,250) for n in ('100','1000','5000') for k in ('bare','original','tuned'))
    assert {(r['name'],r['case'],int(r['limit_us'])) for r in summary}==expected
    assert len(summary)==len(expected) and len(edges)==230*len(summary)
    for row in phase:
        path=WORK/('ac_'+row['name']+row['case']+'.raw')
        assert complete(path)
        op=path.with_suffix('.op.raw').read_bytes().split('Binary:\n'.encode('utf-16le'))[1]
        assert np.max(np.abs(np.frombuffer(op,'<f8')))<1e-3
        if row['case']=='tuned':
            assert all(float(row[k])>0 for k in ('ci10_pF','ci15_pF'))
    for r in summary:
        eq=lambda x: all(x[k]==r[k] for k in ('name','case','limit_us'))
        group=[x for x in edges if eq(x)]
        assert [int(x['firing']) for x in group]==list(range(1,231))
        assert group[-1]['opening_ms']==r['last_ms'] and group[-1]['width_ms']==''
        for kind in ('opening','width'):
            vals=[float(x[kind+'_ms']) for x in group if x[kind+'_ms']]
            assert np.isclose(np.mean(np.square(vals))**.5,float(r[kind+'_rms_ms']),rtol=1e-7)
        np.testing.assert_allclose(float(r['last_ms'])*1000/float(r['S']),float(r['last_bench_us']),rtol=1e-7)
    print(f'Passed {len(phase)} loaded AC checks, {len(summary)} transients versus ideal and {len(edges)} opening checks.')
    for k in ('bare','original','tuned','ref'):
        deck=WORK/f'ti200{k}_125_0.02_102.cir'
        (HERE/f'{k}_200.cir').write_text(deck.read_text().replace('../vendor/','vendor/'),encoding='ascii')


if __name__=='__main__':
    verify()
