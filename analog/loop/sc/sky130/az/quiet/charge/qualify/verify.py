from screen import *
if __name__=='__main__':
    launch('refine.csv',[(c,v,t,'base',1,1000,False) for c,v,t in
        [('ss',1.62,-40),('tt',1.8,125),('fs',1.98,125),('lh',1.8,27),('ss',1.62,27)]]+
        [('tt',1.8,27,s,1,n,True) for s in ('base','bus','all') for n in (501,1001)]+
        [('lh',1.8,27,'base',1,1001,True)])
