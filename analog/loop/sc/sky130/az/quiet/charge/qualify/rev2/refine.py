from design import *
start=Design('packet auto tap',6,20,.105,spacing=.012)
if __name__=='__main__':
    choices={'space':start,'low':replace(start,early=.08),'drive':replace(start,current=24),
         'wide':replace(start,wide=2),'both':replace(start,both=True),
         'min':replace(start,spacing=.006),'power':replace(start,load=8,current=26,early=.115),
         'high':replace(start,load=7,current=22,early=.115),'tiny':replace(start,load=5,early=.09)}
    sweep('refine.csv',[(k,d,*p,1,500,'sparse') for k,d in choices.items() for p in (cold,hot,tt)])
