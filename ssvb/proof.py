"""Disposable integrity controls. Excluded from the scored corpus."""
from .predict import predict
from .verify import grade, require


def prove():
    a = dict(id='a',source='dev-a',family='limits',origin='synthetic',
             domain={'n':[1,2,3]}, references=['n >= 2'],candidate='n > 2')
    b = dict(id='b',source='dev-b',family='eligibility',origin='synthetic',
             domain={'x':[False,True],'y':[False,True]},references=['x and y'],candidate='y and x')
    c = dict(id='c',source='dev-c',family='ambiguity',origin='synthetic',
             domain=b['domain'],references=['x or y','x and y'],candidate='x or y')
    rows = [a,b,c]
    keys = [dict(id=r['id'],mode='plain',bits=t,label=l) for r,t,l in zip(rows,
            ('011','0001','0111'), ('REFUTED','VERIFIED','AMBIGUOUS'))]
    pred = list(map(predict,rows))
    def check(x=rows,y=keys,z=pred,ban=()):
        return grade(x,y,z,ban,full=False)['total']
    t = check()
    require(t['credit']==2 and t['correct_abstention']==1 and pred[0]['witness']=={'n':2},t)
    require(check(z=[dict(pred[0],witness={'n':1}),*pred[1:]])['false_refutation']==1,'witness')
    require(check(z=[dict(p,state='VERIFIED',witness=None) for p in pred])['false_verification']==2,'accept')
    require(check(z=[dict(p,state='ERROR') for p in pred])['credit']==0,'error')
    for args, why in [
        (dict(y=[dict(keys[0],label='VERIFIED'),*keys[1:]]),'label mismatch'),
        (dict(x=[a,dict(b,references=['n >= 3'],domain={'n':[1,2,3]},candidate='n >= 3'),c]),'repeated template'),
        (dict(ban={'dev-a'}),'source overlap'),
        (dict(x=[dict(a,references=['n > 2']),b,c]),'independent translation mismatch'),
        (dict(z=pred[:-1]),'missing/duplicate IDs')]:
        try:
            check(**args)
        except ValueError as exc:
            require(why in str(exc),str(exc))
        else:
            raise AssertionError(why)
    print('Integrity controls passed', t)


if __name__=='__main__':
    prove()
