from fast import *
if __name__=='__main__':
    cases=[dict(point=cold,mode='sparse',steps=500,ref=True),
           dict(point=cold,mode='sparse',steps=500,transient_op=True,linear=False,flip=True,fastbank=True)]
    with ThreadPoolExecutor(2) as pool:save('cold.csv',list(pool.map(result,cases)))
