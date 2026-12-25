"""Student Voice V3: run python server.py after setup_local.py."""
import os, io, re, time, secrets, hmac, json, threading
from datetime import datetime,timezone
from typing import Literal
from contextlib import asynccontextmanager
from fastapi import FastAPI, Request, HTTPException
from fastapi.responses import JSONResponse, FileResponse, Response
from fastapi.concurrency import run_in_threadpool
from pydantic import BaseModel,ConfigDict,Field,ValidationError
from storage import delete_record,close_db,cfg,ADMIN,ROOT,PROD,mac,usage,remove,allow,init,get,unpack,save,page
import speech, researcher, locations, isear

@asynccontextmanager
async def lifespan(app):
    init()
    try:yield
    finally:close_db()
app=FastAPI(lifespan=lifespan,docs_url=None,redoc_url=None,openapi_url=None)
public=os.getenv('PUBLIC_ORIGIN',os.getenv('RENDER_EXTERNAL_URL','')).rstrip('/')
if PROD and not public.startswith('https://'):raise RuntimeError('Set PUBLIC_ORIGIN to the exact HTTPS site origin.')
invite=os.getenv('SURVEY_CODE','')
sessions={}
mutex=threading.Lock()
def same(a,b):return hmac.compare_digest(a.encode(),b.encode())
def error(msg,status=400):raise HTTPException(status,msg)

class Strict(BaseModel):
    model_config=ConfigDict(strict=True,extra='forbid')
class Answer(Strict):
    follow:dict[str,int|list[int]]=Field(default_factory=dict,max_length=17)
    text:str=Field(max_length=2500)
    english:str=Field(max_length=4000)
    state:Literal['draft','confirmed','skipped']
    source:Literal['typed','browser','whisper','groq','server']
    translation:Literal['manual','device','groq','pending','same','whisper']
class Data(Strict):
    language:str
    profile:list[str]=Field(min_length=3,max_length=10)
    adult:bool
    consent:bool
    cloud:bool
    background:dict[str,int]=Field(default_factory=dict,max_length=4)
    answers:list[Answer]=Field(min_length=7,max_length=12)
class Submission(Strict):
    v:int=Field(ge=0,le=100000)
    data:Data
    done:bool=False
    draftNotice:bool=False
    customCity:bool=False
    invite:str=Field(default='',max_length=128)

@app.middleware('http')
async def protect(request,call_next):
    try:r=await call_next(request)
    except Exception:r=JSONResponse({'error':'Service unavailable. Retry shortly.'},503)
    for k,v in {'Cache-Control':'private, no-store','X-Content-Type-Options':'nosniff','X-Frame-Options':'DENY','Referrer-Policy':'no-referrer','Permissions-Policy':'microphone=(self), camera=(), geolocation=(), payment=()'}.items():r.headers[k]=v
    if PROD:r.headers['Strict-Transport-Security']='max-age=31536000'
    r.headers['Content-Security-Policy']=("default-src 'none'; script-src 'self' 'wasm-unsafe-eval' https://cdn.jsdelivr.net; connect-src https://cdn.jsdelivr.net https://*.huggingface.co https://huggingface.co https://*.hf.co; worker-src 'self' blob:" if request.url.path=='/local-asr.js' else "default-src 'self'; base-uri 'none'; frame-ancestors 'none'; form-action 'self'; object-src 'none'; img-src 'self' data:; media-src 'self' blob:; worker-src 'self' blob:")
    return r

@app.exception_handler(HTTPException)
async def handled(req,e):return JSONResponse({'error':e.detail},status_code=e.status_code)

@app.get('/health')
def health():return {'ok':True}

@app.get('/')
def home():return FileResponse(ROOT/'static'/'index.html')

@app.get('/locations')
def locations_list(country:str='',state:str=''):
    return locations.choices(country,state)

@app.get('/{asset}')
def asset(asset:str):
    if asset not in ('app.js','style.css','local-asr.js'):error('Missing file',404)
    return FileResponse(ROOT/'static'/asset,media_type='text/css' if asset.endswith('.css') else 'text/javascript')

def export_data(kind,language,study=False):
    import csv
    from openpyxl import Workbook
    from openpyxl.utils import get_column_letter
    from openpyxl.cell.cell import ILLEGAL_CHARACTERS_RE
    if not isinstance(language,str) or (language and language not in cfg['languages']):
        error('Invalid language selection.')
    label=cfg['languages'][language][0] if language else 'All'
    header=['ID','UTC','Language',*cfg['fields'],'Age group','Question','Prompt','Original','English','Status','Input','Translation','Cloud consent','Consent version']
    if study:
        header=cfg['header']
        label='ISEAR-'+label
    else:
        header+=['Study ID','Record key','Emotion','Background codes','Follow-up codes']
    if kind=='excel':
        w=Workbook(write_only=True)
        sheet=w.create_sheet('Responses')
        sheet.freeze_panes='D2'
        for i,width in enumerate([29,34,14,25,24,28,13,20,30,10,24,24,22,16,13,48,52,52,16,14,18,18,18],1):
            sheet.column_dimensions[get_column_letter(i)].width=width
        if study:
            for i,k in enumerate(header,1):sheet.column_dimensions[get_column_letter(i)].width=65 if k=='SIT' else 18 if k in ('ID','CITY','COUN','MYKEY','SUBJ') else 12
        emit=sheet.append
    else:
        output=io.StringIO(newline='')
        emit=csv.writer(output,quoting=csv.QUOTE_ALL).writerow
    emit(header)
    def safe(value):
        if not isinstance(value,str):return value
        value=ILLEGAL_CHARACTERS_RE.sub('',value)
        return "'"+value if re.match(r'^[\s\u200b-\u200f\ufeff]*[=+@＝＋＠－-]|^[\t\r\n]',value) else value
    after=''
    while True:
        rows=page(after)['rows']
        for row in rows:
            after=row['id']
            if language and row['language']!=language:continue
            profile=list(row['profile'])
            group=row.get('legacyAgeGroup','')
            if profile[6].strip().isdigit():
                age=int(profile[6])
                profile[6]=age
                group='18–20' if age<=20 else '21–24' if age<=24 else '25+'
            common=[after,datetime.fromtimestamp(row['time']/1000,timezone.utc).isoformat(),row['language'],*profile,group]
            for i,a in enumerate(row['answers']):
                current=row['consentVersion']=='isear-1'
                if study:
                    if current and a['state']=='confirmed':
                        values=isear.coded(row,i,a)
                        emit([safe(values.get(k,'')) for k in header])
                    continue
                extra=[isear.number(after),isear.number(after)*10+i+1,cfg['emotions'][i],json.dumps(row['background']),json.dumps(a['follow'])] if current else ['']*5
                emit([safe(x) for x in [*common,i+1,row['questions'][i],a['text'],a['english'],a['state'],a['source'],a['translation'],row['cloud'],row['consentVersion'],*extra]])
        if len(rows)<25:break
    if kind=='excel':
        buf=io.BytesIO()
        w.save(buf)
        content=buf.getvalue()
        mime='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet'
        ext='xlsx'
    else:
        content=output.getvalue().encode('utf-8-sig')
        mime='text/csv'
        ext='csv'
    return Response(content,media_type=mime,headers={'Content-Disposition':f'attachment; filename=student-voice-{label}.{ext}'})

def dispatch(action,client,code,cookie,after,body,mime):
    if not allow('req'+client,3000):error('Please wait a minute.',429)
    if action=='config':return dict(cloud=bool(speech.KEY),local=speech.LOCAL,invite=bool(invite),survey=cfg)
    now=time.monotonic()
    if action=='login':
        if not allow('login'+client,8,600):error('Too many attempts. Wait 10 minutes.',429)
        if not researcher.authorized(json.loads(body).get('password','')):error('Invalid researcher password.',403)
        token=secrets.token_urlsafe(40)
        with mutex:
            for k in list(sessions):
                if sessions[k]<now:del sessions[k]
            sessions[mac(token)]=now+600
        r=JSONResponse({'ok':True})
        r.set_cookie('sv_admin',token,secure=PROD,httponly=True,samesite='strict',path='/api')
        return r
    if action=='logout':
        with mutex:sessions.pop(mac(cookie),None)
        r=JSONResponse({'ok':True});r.delete_cookie('sv_admin',path='/api')
        return r
    if action in ('admin','drafts','delete_record','excel','csv'):
        with mutex:
            if sessions.get(mac(cookie),0)<=now:error('Sign in with your researcher password.',403)
            sessions[mac(cookie)]=now+600
        if not re.fullmatch('[0-9a-f]{0,24}',after):error('Invalid page.')
        if action in ('excel','csv'):return export_data(action,json.loads(body).get('language',''),json.loads(body).get('study') is True)
        if action=='delete_record':
            obj=json.loads(body)
            sid,v,stamp,kind=obj['id'],obj['version'],obj['time'],obj['kind']
            if not re.fullmatch('[0-9a-f]{24}',sid) or kind not in ('submission','draft') or any(type(x)!=int or not 0<x<2**53 for x in (v,stamp)):
                error('Invalid record.')
            if not delete_record(sid,v,int(kind=='submission'),stamp):
                error('Record changed or already deleted. Refresh and review before trying again.',409)
            return {'ok':True}
        result=page(after,int(action!='drafts'))
        result['usage']={k:usage(k+'day:'+str(int(time.time())//86400)) for k in ('speech','translate')}
        return result
    if not re.fullmatch('[0-9a-f]{64}',code):error('Check your private recovery code.')
    sid=mac('student:'+code)[:24]
    if action=='remove':
        remove(sid)
        return {'ok':True}
    row=get(sid)
    if action=='load':
        if not allow('load'+client,180):error('Try again in one minute.',429)
        if not row:error('This private code was not found.',404)
        return dict(data=unpack(row),done=row[2],v=row[1],id=sid)
    if action in ('speech','translate','local'):
        if not row or row[2]:error('Start a survey first.',403)
        data=unpack(row);lang=data['language']
        if action!='local' and not data['cloud']:error('Cloud consent required.',403)
        if not allow('asr'+sid,60,86400):error('Use on-device input.',429)
        if action=='translate':
            value=json.loads(body)['text']
            if not isinstance(value,str) or not 1<=len(value)<=2500:error('Invalid text.')
            text=speech.groq(action,lang,value)
            if not text:error('Translation unavailable. Enter English or leave for review.',503)
            return {'text':text}
        if mime not in ('audio/webm','audio/mp4','video/mp4','video/webm'):error('Use MP4 or WebM.')
        if action=='speech':
            text=speech.groq(action,lang,body,mime)
            if text:return dict(text=text,source='groq')
        text=speech.local(body,lang)
        if text:return dict(text=text[0],english=text[1],source='server')
        error('Use the on-device fallback.',503)
    if action!='save':error('Unknown operation.')
    obj=Submission.model_validate_json(body)
    data=obj.data.model_dump()
    v=obj.v
    if not data['adult'] or not data['consent'] or data['language'] not in cfg['languages']:error('Please check consent and language.')
    if any(len(x)>80 for x in data['profile']):error('Profile value too long.')
    study=len(data['answers'])==7
    if len(data['answers']) not in (7,12):error('Invalid survey length.')
    if v==0:
        if len(data['profile'])!=len(cfg['fields']):error('Refresh the page for the new student form.')
        profile=data['profile']
        for field,value in zip(cfg['fields'],profile):
            if not value.strip():error('Please complete '+field+'.')
        if profile[4] not in ('Female','Male','Non-binary','Another gender'):error('Select a gender.')
        country,region,city=profile[7:]
        if region not in locations.WORLD.get(country,{}):error('Select a state for your country.')
        if not obj.customCity and city not in locations.WORLD[country][region]:error('Select a city for your state.')
        if not re.fullmatch(r'(1[89]|[2-9][0-9]|1[01][0-9]|120)',profile[6]):error('Enter an age from 18 to 120.')
        if profile[3] and profile[3] not in [str(i) for i in range(1,13)]:error('Choose a valid semester.')
        if row or obj.done or any(a['state']!='draft' or a['text'] or a['english'] for a in data['answers']):error('Start a fresh survey.')
        if invite and (not allow('invite'+client,130) or not same(obj.invite.strip(),invite.strip())):error('Check the survey access code.',403)
        if data['cloud'] and not speech.KEY:error('Cloud processing disabled.')
        if not allow('start'+client,110) or not allow('starts',500,86400):error('Pilot start limit reached.',429)
        if study and not obj.draftNotice:error('Review the consent notice.')
        data.update(questions=cfg['questions' if study else 'legacyQuestions'],fields=cfg['fields'],consentVersion='isear-1' if study else 'pilot-4' if obj.draftNotice else 'pilot-3')
    else:
        if not row or row[2] or v!=row[1]:error('Survey changed or closed. Resume the latest saved copy.',409)
        if not allow('save'+sid,1200,86400):error('Daily save limit reached.',429)
        old=unpack(row)
        if len(old['answers'])!=len(data['answers']) or old.get('background',{})!=data['background']:error('Survey version changed.')
        if any(data[k]!=old[k] for k in ('language','cloud','profile')):error('Profile changed.')
        for k in ('questions','fields','consentVersion'):data[k]=old[k]
    if study:isear.validate(data,error)
    elif data['background'] or any(a['follow'] for a in data['answers']):error('Invalid legacy response.')
    for a in data['answers']:
        if a['state']=='skipped':a.update(text='',english='',translation='pending')
        elif data['language']=='en':a.update(english=a['text'],translation='same')
        if obj.done and (a['state']=='draft' or (a['state']=='confirmed' and not a['text'].strip())):error('Review all questions.')
    if not save(sid,v,obj.done,data):error('Concurrent save. Resume the latest copy.',409)
    return dict(v=v+1,id=sid)

@app.post('/api')
async def api(request:Request,a:str='',after:str=''):
    h=request.headers
    origin=public or str(request.base_url).rstrip('/')
    if h.get('origin')!=origin or h.get('x-student')!='1' or h.get('sec-fetch-site','same-origin')!='same-origin':
        error('Use the original website address.',403)
    if not public and request.url.hostname not in ('localhost','127.0.0.1','::1','testserver'):error('Localhost only.',403)
    mime=h.get('content-type','').split(';')[0]
    audio=a in ('speech','local')
    limit=5000000 if audio else 375000 if a=='save' else 18000
    if not audio and mime!='application/json':error('JSON required.')
    buf=bytearray()
    async for chunk in request.stream():
        if len(buf)+len(chunk)>limit:error('Request too large.',413)
        buf.extend(chunk)
    try:
        return await run_in_threadpool(dispatch,a,mac(request.client.host)[:20],h.get('x-recovery',''),request.cookies.get('sv_admin',''),after,bytes(buf),mime)
    except (ValidationError,ValueError,KeyError,TypeError,AttributeError):error('Invalid input. Check your entries.')

if __name__=='__main__':
    import uvicorn
    uvicorn.run(app,host='0.0.0.0' if PROD else '127.0.0.1',port=int(os.getenv('PORT','8000')),access_log=False)
