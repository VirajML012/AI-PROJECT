import base64, contextlib, hashlib, hmac, json, os, sqlite3, time
from pathlib import Path
from cryptography.hazmat.primitives.ciphers.aead import AESGCM
from dotenv import load_dotenv

ROOT=Path(__file__).resolve().parent
load_dotenv(ROOT/'.env',override=False,interpolate=False)
cfg=json.loads((ROOT/'survey.json').read_text(encoding='utf8'))
if len(cfg['questions'])!=7 or len(cfg['fields'])!=10:
    raise RuntimeError('Expected seven questions and ten profile labels.')
import httpx
RPC=os.getenv('SURVEY_RPC_TOKEN','')
URL=os.getenv('SUPABASE_URL','').rstrip('/')
client=httpx.Client(timeout=15) if RPC else None
PROD=os.getenv('APP_ENV')=='production' or bool(os.getenv('RENDER'))
ADMIN=os.getenv('ADMIN_TOKEN','')
secret=os.getenv('SURVEY_KEY_V1','')
if (not PROD and len(ADMIN)<24) or len(secret)!=64 or ADMIN==secret:
    raise RuntimeError('Configure separate strong secrets. Locally run python setup_local.py first.')
key=bytes.fromhex(secret)
cipher=AESGCM(key)
local=Path(os.environ.get('V3_DB',ROOT/'data'/'student-v3.sqlite3'))
if PROD and len(RPC)!=64:raise RuntimeError('Set SURVEY_RPC_TOKEN.')
def remote(op,**args):
    r=client.post(URL+'/rest/v1/rpc/survey_request',headers={'apikey':os.environ['SUPABASE_PUBLISHABLE_KEY'],'x-survey-server':RPC},json=dict(op=op,args=args))
    r.raise_for_status()
    return r.json()['result']
def mac(value):
    return hmac.new(key,value.encode(),hashlib.sha256).hexdigest()
def seal(data,sid,v,done):
    iv=os.urandom(12)
    content=json.dumps(data,ensure_ascii=False,separators=(',',':')).encode()
    return base64.b64encode(iv+cipher.encrypt(iv,content,f'{sid}:{v}:{done}'.encode())).decode()
def unpack(row):
    sid,v,done,payload,stamp=row
    raw=base64.b64decode(payload)
    return json.loads(cipher.decrypt(raw[:12],raw[12:],f'{sid}:{v}:{done}'.encode()))

def close_db():
    if client:client.close()

@contextlib.contextmanager
def db():
    if RPC:raise RuntimeError('Use the hosted storage adapter.')
    local.parent.mkdir(exist_ok=True,parents=True)
    con=sqlite3.connect(local,timeout=25)
    try:
        yield con.execute
        con.commit()
    except Exception:
        con.rollback()
        raise
    finally:con.close()

def init():
    if RPC:
        if not remote('init',signature=mac('key-check')):raise RuntimeError('Restore original SURVEY_KEY_V1.')
        return
    with db() as q:
        q('PRAGMA journal_mode=WAL')
        local.chmod(0o600)
        q('CREATE TABLE IF NOT EXISTS sv_records (id TEXT PRIMARY KEY, v INTEGER, done INTEGER, payload TEXT, stamp BIGINT)')
        q('CREATE TABLE IF NOT EXISTS sv_limits (bucket TEXT PRIMARY KEY, n INTEGER, expires BIGINT)')
        q('CREATE TABLE IF NOT EXISTS sv_meta (id TEXT PRIMARY KEY, signature TEXT)')
        q("INSERT INTO sv_meta VALUES ('key',?) ON CONFLICT(id) DO NOTHING",(mac('key-check'),))
        if q("SELECT signature FROM sv_meta WHERE id='key'").fetchone()[0]!=mac('key-check'):
            raise RuntimeError('Wrong encryption key. Restore your original .env.')
        q('DELETE FROM sv_limits WHERE expires<?',(int(time.time()),))
def allow(bucket,cap,window=60):
    now=int(time.time())
    b=bucket+':'+str(now//window)
    if RPC:return remote('allow',bucket=b,expires=now+window,cap=cap)
    with db() as q:
        if os.urandom(1)[0]<3:q('DELETE FROM sv_limits WHERE expires<?',(now,))
        return q('INSERT INTO sv_limits VALUES (?,1,?) ON CONFLICT(bucket) DO UPDATE SET n=sv_limits.n+1 WHERE sv_limits.n<?',(b,now+window,cap)).rowcount==1
def usage(bucket):
    if RPC:return remote('usage',bucket=bucket)
    with db() as q:return q('SELECT n FROM sv_limits WHERE bucket=?',(bucket,)).fetchone()
def remove(sid):
    if RPC:return remote('remove',id=sid)
    with db() as q:q('DELETE FROM sv_records WHERE id=?',(sid,))
def get(sid):
    if RPC:return remote('get',id=sid)
    with db() as q:return q('SELECT * FROM sv_records WHERE id=?',(sid,)).fetchone()
def save(sid,v,done,data):
    blob=seal(data,sid,v+1,int(done))
    stamp=int(time.time()*1000)
    if RPC:return remote("save",id=sid,v=v,done=int(done),payload=blob,stamp=stamp)
    with db() as q:
        if v==0:
            return q('INSERT INTO sv_records VALUES (?,1,0,?,?) ON CONFLICT(id) DO NOTHING',(sid,blob,stamp)).rowcount==1
        return q('UPDATE sv_records SET v=v+1,done=?,payload=?,stamp=? WHERE id=? AND v=? AND done=0',(int(done),blob,stamp,sid,v)).rowcount==1
def delete_record(sid,v,done,stamp):
    if RPC:return remote('delete_record',id=sid,v=v,done=done,stamp=stamp)
    with db() as q:
        return q('DELETE FROM sv_records WHERE id=? AND v=? AND done=? AND stamp=?',(sid,v,done,stamp)).rowcount==1

def page(after,done=1):
    if RPC:
        obj=remote('page',after=after,done=done)
        rows,drafts=obj['rows'],obj['drafts']
    else:
      with db() as q:
        rows=q('SELECT * FROM sv_records WHERE done=? AND id>? ORDER BY id LIMIT 25',(done,after)).fetchall()
        drafts=q('SELECT count(*) FROM sv_records WHERE done=0').fetchone()[0]
    result=[]
    for row in rows:
        record=unpack(row)
        if len(record['profile'])==3:
            group,course,semester=record['profile']
            record['profile']=['','',course,semester,'','','','','','']
            record['legacyAgeGroup']=group
        if not done:
            record['progress']=sum(a['state']!='draft' for a in record['answers'])
            if record.get('consentVersion') not in ('pilot-4','isear-1'):
                record=dict(language=record['language'],progress=record['progress'],total=len(record['answers']),restricted=True,profile=[],answers=[])
        result.append(dict(**record,id=row[0],time=row[4],version=row[1]))
    return dict(rows=result,drafts=drafts)
