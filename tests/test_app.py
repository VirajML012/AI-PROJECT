import os, tempfile, secrets, unittest, sys, io
from pathlib import Path
from unittest.mock import patch
from concurrent.futures import ThreadPoolExecutor
from fastapi.testclient import TestClient
from openpyxl import load_workbook
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
tmp=tempfile.TemporaryDirectory()
os.environ.update(V3_DB=tmp.name+'/test.sqlite',SURVEY_RPC_TOKEN='',APP_ENV='test',RENDER='',PUBLIC_ORIGIN='',ADMIN_TOKEN=secrets.token_hex(32),SURVEY_KEY_V1=secrets.token_hex(32),GROQ_API_KEY='fake',ASR_MODE='hybrid',SURVEY_CODE='',LOCAL_WHISPER='0')
import server,storage

def sample(lang='gu'):
    return dict(language=lang,profile=['Demo','0012','Test','8','Female','Test','21','India','Gujarat','Surat'],adult=True,consent=True,cloud=False,answers=[dict(text='',english='',state='draft',source='typed',translation='pending') for _ in range(12)])
class Pilot(unittest.TestCase):
    def setUp(self):
        self.client=TestClient(server.app).__enter__()
        self.key=secrets.token_hex(32)
        with storage.db() as q:
            q('delete from sv_records')
            q('delete from sv_limits')
    def tearDown(self):self.client.__exit__(None,None,None)
    def post(self,a,data=None,key=None,status=200):
        r=self.client.post('/api?a='+a,json=data or {},headers={'Origin':'http://testserver','X-Student':'1','X-Recovery':key or self.key})
        self.assertEqual(r.status_code,status,r.content[:100])
        return r if a in ('excel','csv') else r.json()
    def test_privacy(self):
        self.assertEqual(self.client.post('/api?a=config',json={}).status_code,403)
        self.assertEqual(self.client.get('/.env').status_code,404)
        self.assertEqual(self.client.get('/').status_code,200)
        self.assertEqual(len(self.post('config')['survey']['languages']),8)
        self.post('admin',status=403)
        self.post('excel',status=403)
        self.post('login',dict(password='bad'),status=403)
        d=sample()
        d['adult']=False
        self.post('save',dict(v=0,data=d),status=400)
        d['adult']=True
        with patch.object(server,'invite','access'):
            self.post('save',dict(v=0,data=d),status=403)
            self.post('save',dict(v=0,data=d,invite='access'))
        self.post('translate',dict(text='abc'),status=403)
        self.post('save',dict(v=1,data=d,done=True),status=400)
        self.post('load',key=secrets.token_hex(32),status=404)
        d['answers'][0].update(text='private Gujarati answer',state='confirmed')
        self.post('save',dict(v=1,data=d))
        self.post('save',dict(v=1,data=d),status=409)
        self.assertEqual(self.post('load')['data']['answers'][0]['text'],'private Gujarati answer')
        with storage.db() as q:
            blob=q('SELECT payload FROM sv_records').fetchone()[0]
            self.assertNotIn('private Gujarati answer',blob)
        self.post('remove')
        self.post('load',status=404)
    def test_consent_and_translation(self):
        d=sample()
        d['cloud']=True
        self.post('save',dict(v=0,data=d))
        with patch('speech.groq',return_value='Happy'):
            self.assertEqual(self.post('translate',dict(text='ખુશ'))['text'],'Happy')
            r=self.client.post('/api?a=speech',content=b'test',headers={'Origin':'http://testserver','X-Student':'1','X-Recovery':self.key,'Content-Type':'audio/webm'})
            self.assertEqual(r.json()['source'],'groq')
    def test_hosted_login(self):
        import researcher
        with patch.multiple(researcher,PROD=True,email='faculty@example.org',uid='verified'), patch('researcher.httpx.post') as req:
            user=dict(id='wrong',email='faculty@example.org',email_confirmed_at='test')
            req.return_value.json.return_value={'user':user}
            self.post('login',dict(password='password'),status=403)
            user['id']='verified'
            self.post('login',dict(password='password'))
            self.post('admin')
    def test_locations_and_required_fields(self):
        self.assertIn('India',self.client.get('/locations').json())
        self.assertIn('Gujarat',self.client.get('/locations?country=India').json())
        self.assertIn('Surat',self.client.get('/locations?country=India&state=Gujarat').json())
        for i in range(10):
            d=sample()
            d['profile'][i]='  '
            self.post('save',dict(v=0,data=d),status=400)
        d=sample()
        d['profile'][8]='California'
        self.post('save',dict(v=0,data=d),status=400)
        d=sample()
        d['profile'][9]='Example Village'
        self.post('save',dict(v=0,data=d),status=400)
        self.post('save',dict(v=0,data=d,customCity=True))
    def test_profile(self):
        d=sample()
        d['profile'][6]='17'
        self.post('save',dict(v=0,data=d),status=400)
        d['profile'][6]='21'
        with patch.object(server,'invite','demo-class'):
            self.post('save',dict(v=0,data=d,invite='demo-class'))
        record=self.post('load')['data']
        self.assertEqual(record['profile'],d['profile'])
        self.assertNotIn('demo-class',str(record))
        legacy=sample()
        legacy.update(profile=['18–20','CS','5'],fields=['Age group','Course','Semester'],questions=storage.cfg['legacyQuestions'],consentVersion='pilot-1')
        storage.save('aa',0,False,legacy)
        storage.save('aa',1,True,legacy)
        old=storage.page('')['rows'][0]
        self.assertEqual(old['profile'][2:4],['CS','5'])
        self.assertEqual(old['legacyAgeGroup'],'18–20')
        self.post('login',dict(password=storage.ADMIN))
        import csv
        old_rows=list(csv.reader(io.StringIO(self.post('csv').content.decode('utf-8-sig'))))
        self.assertEqual((old_rows[1][9],old_rows[1][13]),('','18–20'))
    def test_exports(self):
        import csv
        self.post('csv',status=403)
        self.post('login',dict(password=storage.ADMIN))
        self.post('csv',{'language':'invalid'},status=400)
        langs=list(storage.cfg['languages'])
        for i,k in enumerate(langs):
            d=sample(k)
            d['profile'][6]=str([18,22,20,21,24,25,40,120][i])
            d['profile'][5]='Custom belief'
            d.update(questions=storage.cfg['legacyQuestions'],fields=storage.cfg['fields'],consentVersion='pilot-3')
            for a in d['answers']:a.update(text='ગુજરાતી',state='confirmed')
            storage.save(str(i),0,False,d)
            storage.save(str(i),1,True,d)
        for k in ['']+langs:
            c=list(csv.reader(io.StringIO(self.post('csv',dict(language=k)).content.decode('utf-8-sig'))))
            x=list(load_workbook(io.BytesIO(self.post('excel',dict(language=k)).content),read_only=True).active.values)
            self.assertEqual(len(c),13 if k else 97)
            self.assertEqual(len(c),len(x))
            self.assertEqual(c[0],list(x[0]))
            self.assertEqual(set(r[2] for r in c[1:]),{k} if k else set(langs))
            for a,b in zip(c[1:],x[1:]):
                self.assertEqual((a[2],a[8],a[9],a[13],a[16]),(b[2],'Custom belief',str(b[9]),b[13],'ગુજરાતી'))
                self.assertEqual(b[13],['18–20','21–24','18–20','21–24','21–24','25+','25+','25+'][langs.index(b[2])])
    def test_70_sessions(self):
        def student(i):
            key=secrets.token_hex(32)
            d=sample(list(storage.cfg['languages'])[i%8])
            def save(v,done=False):return self.post('save',dict(data=d,v=v,done=done),key)['v']
            v=save(0)
            for j,a in enumerate(d['answers']):
                a.update(text='=SUM(1)' if j==0 else 'ખુશ',english='Happy',state='confirmed' if j<11 else 'skipped',translation='manual')
                v=save(v)
            save(v,True)
            return key
        with ThreadPoolExecutor(10) as pool:keys=list(pool.map(student,range(70)))
        self.post('login',dict(password=storage.ADMIN))
        rows=[];after=''
        while True:
            page=self.post('admin&after='+after)['rows']
            rows+=page
            if len(page)<25:break
            after=page[-1]['id']
        self.assertEqual(len({r['id'] for r in rows}),70)
        self.assertEqual(rows[0]['answers'][-1]['text'],'')
        book=load_workbook(io.BytesIO(self.post('excel').content),read_only=True)
        values=list(book.active.values)
        self.assertEqual(len(values),841)
        self.assertEqual(values[1][16],"'=SUM(1)")
        self.post('logout')
        self.post('admin',status=403)
        self.post('remove',key=keys[0])
        self.post('load',key=keys[0],status=404)
    def test_researcher_deletion(self):
        self.post('drafts',status=403)
        self.post('delete_record',status=403)
        d=sample()
        self.post('save',dict(v=0,data=d,draftNotice=True))
        other=secrets.token_hex(32)
        self.post('save',dict(v=0,data=sample('hi')),key=other)
        self.post('login',dict(password=storage.ADMIN))
        def target(r,kind):
            return dict(kind=kind,id=r['id'],version=r['version'],time=r['time'])
        def drafts():return self.post('drafts')['rows']
        old=next(x for x in drafts() if x['language']=='hi')
        self.assertEqual(old['profile'],[])
        self.assertEqual(old['answers'],[])
        before=next(x for x in drafts() if x['language']=='gu')
        self.assertEqual(before['profile'][0],'Demo')
        self.assertNotIn('Demo',self.post('csv').text)
        for a in d['answers']:a.update(state='confirmed',text='Test answer')
        self.post('save',dict(v=1,data=d))
        self.post('delete_record',target(before,'draft'),status=409)
        changed=next(x for x in drafts() if x['language']=='gu')
        self.assertEqual(changed['answers'][0]['text'],'Test answer')
        self.post('save',dict(v=2,data=d,done=True))
        self.post('delete_record',target(changed,'draft'),status=409)
        current=self.post('admin')['rows'][0]
        self.post('delete_record',target(current,'draft'),status=409)
        self.post('delete_record',target(old,'draft'))
        self.assertFalse(drafts())
        self.post('load',key=other,status=404)
        self.assertIn('Test answer',self.post('csv').text)
        self.post('delete_record',target(current,'submission'))
        self.post('delete_record',target(current,'submission'),status=409)
        self.assertFalse(self.post('admin')['rows'])
        self.assertNotIn('Test answer',self.post('csv').text)
        self.assertEqual(len(list(load_workbook(io.BytesIO(self.post('excel').content)).active.values)),1)
        self.post('load',status=404)
    def test_study(self):
        import csv
        cfg=storage.cfg
        self.post('csv',dict(study=True),status=403)
        for lang in cfg['languages']:
            d=sample(lang)
            d['profile'][5]='Hinduism'
            d['answers']=d['answers'][:7]
            d['background']=dict(PRAC=1,FOCC=2,MOCC=1,FIEL=7)
            key=secrets.token_hex(32)
            self.post('save',dict(v=0,data=d,draftNotice=True),key)
            self.assertEqual(len(cfg['follow'][lang]),17)
            for k,items in cfg['follow'][lang].items():
                self.assertEqual(len(items),len(cfg['follow']['en'][k]))
            f=dict(WHEN=4,LONG=3,INTS=2,TEMPER=-1,MOVE=-1,VERBAL=0,reactions=list(range(16)),
                   CON=0,EXPC=2,PLEA=3,PLAN=2,FAIR=1,CAUS=4,COPING=5,MORL=0,SELF=3,RELA=2)
            d['answers'][0].update(text='નમૂનો',follow=f)
            self.post('save',dict(v=1,data=d),key)
            self.assertEqual(self.post('load',key=key)['data']['answers'][0]['follow'],f)
            for a in d['answers']:a.update(text='નમૂનો',state='confirmed',follow=f)
            for bad in ({},{**f,'LONG':5},{**f,'reactions':[16,1]},{**f,'reactions':[1,1]}):
                d['answers'][0]['follow']=bad
                self.post('save',dict(v=2,data=d,done=True),key,400)
            d['answers'][0]['follow']=f
            d['answers'][1]['follow']={**f,'reactions':[16]}
            self.post('save',dict(v=2,data=d,done=True),key)
        self.post('login',dict(password=storage.ADMIN))
        for lang in ['',*cfg['languages']]:
            opt=dict(language=lang,study=True)
            raw=self.post('csv',opt).content.decode('utf-8-sig')
            rows=list(csv.DictReader(io.StringIO(raw)))
            self.assertEqual(len(rows),7 if lang else 56)
            self.assertEqual(len(set(r['MYKEY'] for r in rows)),len(rows))
            self.assertEqual(len(rows[0]),42)
            self.assertEqual([r['Field1'] for r in rows[:7]],cfg['emotions'])
            self.assertEqual([rows[0][k] for k in 'SEX AGE RELI FIEL ERGO TROPHO EXPRES PARAL EXP1 EXP2 EXP10 Field3 Field2 MOVE TEMPER NEUTRO STATE SIT'.split()],
                ['2','21','4','7','4','3','6','3','1','1','1','3','2','-1','-1','','','નમૂનો'])
            self.assertEqual(rows[1]['EXPRES'],'0')
            book=load_workbook(io.BytesIO(self.post('excel',opt).content))
            self.assertEqual(list(book.active.values)[0],tuple(cfg['header']))
            self.assertEqual(book.active.max_row,len(rows)+1)
if __name__=='__main__':unittest.main()
