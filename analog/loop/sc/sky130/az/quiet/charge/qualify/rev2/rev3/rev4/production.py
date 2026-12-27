from bench4 import *
def jobs():
    return [dict(label='production',point=p,sense=True,delay=4,boost=4) for p in
           (tt,cold,hot,('ss',1.62,-40,'all'))]+[
           dict(label='mismatch',point=('tt_mm',1.8,27,'base'),seed=302,sense=True,delay=4,boost=4)]
if __name__=='__main__':batch4('production.csv',jobs(),5)
