from screen import *
if __name__=='__main__':
    launch('retry.csv',[('fs',1.98,125,s,1,1000,mode,a) for s in ('bus','all') for a in (.12,.16)
                        for mode in ('sparse','charge')]+[('fs',1.98,125,'base',1,1000,mode,.12) for mode in ('sparse','charge')])
