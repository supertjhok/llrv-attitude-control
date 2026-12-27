from sweep_noise import *
if __name__=='__main__':
    batch([(s,mode,m,512,4) for m in [26,16] for s in [200,500] for mode in ['trim','old']],'noise.csv',6)
