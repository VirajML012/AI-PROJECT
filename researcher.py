"""In hosted mode only the configured Supabase user may open the dashboard."""
import os, re, hmac
import httpx
from storage import ADMIN, PROD
url=os.getenv('SUPABASE_URL','').rstrip('/')
api_key=os.getenv('SUPABASE_PUBLISHABLE_KEY','')
uid=os.getenv('RESEARCHER_UID','')
email=os.getenv('RESEARCHER_EMAIL','').strip().lower()
if PROD and not (re.fullmatch(r'https://[a-z0-9-]+\.supabase\.co',url) and api_key and (not uid or re.fullmatch('[a-f0-9-]{36}',uid)) and '@' in email):
    raise RuntimeError('Set Supabase Auth URL, publishable key, verified researcher email and user UUID.')
def authorized(password):
    if not isinstance(password,str) or not 1<=len(password)<=512:return False
    if not PROD:return hmac.compare_digest(ADMIN.encode(),password.encode())
    try:
        r=httpx.post(url+'/auth/v1/token?grant_type=password',headers={'apikey':api_key},
                     json={'email':email,'password':password},timeout=12)
        r.raise_for_status()
        user=r.json()['user']
        return bool(user.get('email_confirmed_at') and (not uid or user['id']==uid) and user['email'].lower()==email)
    except (httpx.HTTPError,KeyError,AttributeError,ValueError,TypeError):
        return False
