from screen import *
if __name__=='__main__':
    launch('stacked.csv',[(c,v,125,s,1,1000,s!='base',a) for c,v in [('tt',1.8),('fs',1.98)]
        for s in ('base','bus','all') for a in (.12,.16)])
