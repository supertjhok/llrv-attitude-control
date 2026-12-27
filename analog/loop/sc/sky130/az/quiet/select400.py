from dc import *
options={k:dict(choices[k],relax=True) for k in ('both','combined','wide')}
if __name__=='__main__':
    batch([(k,v,kind,x,12) for k,v in reversed(list(options.items())) for kind,x in [('pre',1),('pre',.2),('level',1),('vos',.001)]],'short.csv',5)
