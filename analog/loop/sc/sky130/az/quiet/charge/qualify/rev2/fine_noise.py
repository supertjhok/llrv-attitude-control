from final import final
from noise import compare,Design
if __name__=='__main__':
    compare('noise.csv',[(name,d,p) for p in (2560,5120) for name,d in (('ref',Design()),('rev2',final))])
