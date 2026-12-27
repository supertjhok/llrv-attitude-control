"""Full nonlinear poly, sized selectors and complete control hardware."""
from measure import *
if __name__=='__main__':
    jobs=[dict(point=p,flip=True,fastbank=True,linear=False) for p in (tt,cold,hot,('ss',1.62,-40,'all'))]
    batch('physical.csv',jobs)
