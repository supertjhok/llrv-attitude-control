from refine import *
candidates={'null':replace(start,pfast='Xnull Xautoz'),'link':replace(start,pfast='Xlink'),
    'az':replace(start,pfast='Xlink Xfix Xnull Xautoz'),'packet':replace(start,pfast='Xsw'),
    'wide':replace(start,wide=2),'both':replace(start,both=True)}
if __name__=='__main__':
    sweep('selective.csv',[(k,d,*p,1,500,'sparse') for k,d in candidates.items()
        for p in (cold,('ss',1.62,-40,'all'),('ff',1.98,125,'base'),tt)])
