"""ISEAR-compatible coding. Never derive psychological scores from free text."""
from storage import cfg, mac

def validate(data, error):
    bg=data.get('background',{})
    if set(bg)!=set(cfg['background']) or any(not 0<=v<len(cfg['background'][k]) for k,v in bg.items()):
        error('Complete the study background fields.')
    for a in data['answers']:
        f=a['follow']
        if a['state']=='skipped':
            a['follow']={}
            continue
        for k,v in f.items():
            if k not in cfg['keys']:error('Unknown follow-up.')
            if k=='reactions':
                if not isinstance(v,list) or not v or len(v)!=len(set(v)) or not all(0<=i<=16 for i in v) or (16 in v and len(v)>1):
                    error('Check your reaction choices.')
            else:
                low=-1 if k in ('MOVE','TEMPER') else int(k in ('WHEN','LONG','INTS','COPING'))
                if type(v)!=int or not low<=v<low+len(cfg['follow']['en'][k])-1:error('Invalid follow-up answer.')
        if a['state']=='confirmed' and (set(f)!=set(cfg['keys']) or not a['text'].strip()):
            error('Please complete the situation and follow-ups.')

def number(label):
    # Stable study-local numbers, within Excel's integer precision.
    return int(mac('isear:'+label)[:11],16)+1

def coded(row,i,a):
    p=row['profile']
    subj=number(row['id'])
    religion={'Christianity — Protestant':1,'Christianity — Catholic':2,'Judaism':3,
              'Hinduism':4,'Buddhism':5,'Indigenous or tribal religion':6,
              'No religion':8,'Atheism':8,'Prefer not to say':''}.get(p[5],7)
    f=a['follow']
    s=set(f['reactions'])
    values=dict(ID=subj,SUBJ=subj,CITY=number(str(p[7:10])),COUN=number(p[7]),
        SEX={'Male':1,'Female':2}.get(p[4],''),AGE=int(p[6]),RELI=religion,
        EMOT=i+1,Field1=cfg['emotions'][i],MYKEY=subj*10+i+1,SIT=a['text'],
        ERGO=len(s & {0,1,2,3}),TROPHO=len(s & {4,5,6}),EXPRES=len(s & {6,7,8,9,10,11}),
        EXP1=int(7 in s),EXP2=int(6 in s),EXP10=int(12 in s),PARAL=len(s & {13,14,15}),
        Field3=f['LONG'],Field2=f['INTS'])
    values.update({k:v or '' for k,v in row['background'].items()})
    values.update(f)
    return values
