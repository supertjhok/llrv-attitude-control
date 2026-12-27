from final400 import *
if __name__=='__main__':
    with ProcessPoolExecutor(2) as pool:
        tasks=[pool.submit(grid,k,2,16) for k in ('base5120','opt5120')]
        for t in tasks:t.result()
