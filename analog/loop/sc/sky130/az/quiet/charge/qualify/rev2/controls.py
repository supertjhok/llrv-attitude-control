from final import *
if __name__=='__main__':
    sweep('controls.csv',[('baseline',Design(),*p,1,500,'sparse') for p in (tt,cold,hot,('ss',1.62,-40,'all'))]+
          [('rev2',final,*p,1,n,'charge') for n in (500,1000) for p in (hot,('ss',1.62,-40,'all'))])
