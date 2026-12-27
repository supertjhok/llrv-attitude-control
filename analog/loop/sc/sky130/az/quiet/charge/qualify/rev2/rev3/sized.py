from measure import *
if __name__=='__main__':
    pts=[tt,cold,hot,('ss',1.62,-40,'all')]
    batch('sized.csv',[dict(point=p,fastbank=True,flip=True) for p in pts])
