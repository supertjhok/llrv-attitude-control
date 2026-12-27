from sweep_noise import *
if __name__=='__main__':
    batch([(s,'tuned',m,1024,1) for s in (200,500) for m in (26,29)],'limit.csv')
