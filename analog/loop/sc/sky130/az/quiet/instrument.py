"""Add diagnostic output to a pinned temporary source tree only."""
import sys
from pathlib import Path
p=Path(sys.argv[1]).resolve()
assert p.is_relative_to('/tmp') and p.name=='dcpss.c'
s=p.read_text()
def edit(before,after):
    global s
    assert s.count(before)==1,before
    s=s.replace(before,after)

tag='    /* complex DFT of each entry: harmonics h = 0..H'
edit(tag,r'''    if (getenv("LLRV_DUMP")) {
        FILE *fp=fopen("matrix.bin","wb");
        int len=0; IFuid *names=NULL;
        if (!fp || CKTnames(ckt,&len,&names) || len!=N) return 1;
        int dims[]={N,nnz,(int)P};
        fwrite(dims,sizeof(int),3,fp);
        fwrite(rr,sizeof(int),nnz,fp); fwrite(cc,sizeof(int),nnz,fp);
        fwrite(Gt,sizeof(double),(size_t)P*nnz,fp);
        fwrite(Ct,sizeof(double),(size_t)P*nnz,fp);
        for(int j=0;j<N;j++) fprintf(fp,"%s\n",names[j]);
        FREE(names); fclose(fp);
    }
'''+tag)
edit('            point[i].power += pn_power(w->gen+g, P, nq, br, bi, false);',r'''            double contribution = pn_power(w->gen+g, P, nq, br, bi, false);
            point[i].power += contribution;
            if (getenv("LLRV_BUDGET") && contribution>0)
                printf("BUDGET %.16g %s %.16g\n",point[i].freq,d->namelist[g],contribution);''')
edit('    int error = pn_cyclo_batch(ckt, job, d, M, &point, 1, NULL);',r'''    int G=d->numPlots, N=job->PSSopMsize;
    double *ef=TMALLOC(double,G);
    memset(ef,0,sizeof(double)*G);
    bool ok=pn_noise_laws(ckt,G,ef,true);
    if(getenv("LLRV_DUMP")) {
        if(!ok) {fprintf(stderr,"Unsupported noise laws\n"); FREE(ef); return E_BADMATRIX;}
        FILE *fp=fopen("density.bin","wb");
        if(!fp) return E_BADMATRIX;
        fwrite(&G,sizeof(int),1,fp); fwrite(ef,sizeof(double),G,fp);
        fwrite(pr,sizeof(double),N*(2*M+1),fp);
        fwrite(pi,sizeof(double),N*(2*M+1),fp);
        Ndata copy=*d;
        copy.instantaneous=1; copy.freq=1; copy.negative=0;
        copy.pairs=TMALLOC(Npair,G);
        double *probes=TMALLOC(double,10*N);
        unsigned int seed=3727;
        for(int j=0;j<10*N;j++){
            seed=1664525u*seed+1013904223u;
            probes[j]=(double)seed/2147483648.-1.;
        }
        fwrite(probes,sizeof(double),10*N,fp);
        for(long k=0;k<job->PSSopPoints;k++){
            if(pss_load_sample(ckt,job,k,false)) return E_BADMATRIX;
            for(int u=0;u<5;u++){
                memcpy(ckt->CKTrhs+1,probes+2*u*N,N*sizeof(double));
                memcpy(ckt->CKTirhs+1,probes+(2*u+1)*N,N*sizeof(double));
                double dummy;
                if(pn_devices(ckt,&copy,N_CALC,&dummy)) return E_BADMATRIX;
                fwrite(copy.outpVector,sizeof(double),G,fp);
            }
        }
        for(int j=0;j<G;j++) fprintf(fp,"%s\n",d->namelist[j]);
        FREE(copy.pairs); FREE(probes); fclose(fp);
    }
    int error = pn_cyclo_batch(ckt, job, d, M, &point, 1, ok && getenv("LLRV_FAST") ? ef : NULL);
    FREE(ef);''')
p.write_text(s)
