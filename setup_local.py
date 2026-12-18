"""One-time Windows or Linux bootstrap. Never overwrites existing secrets."""
from pathlib import Path
import secrets

root = Path(__file__).resolve().parent
target = root / '.env'
if target.exists():
    print('Keeping your existing .env. Your private researcher password is ADMIN_TOKEN inside it.')
elif (root/'data'/'student-v3.sqlite3').exists():
    raise SystemExit('Restore the original .env for this database before starting.')
else:
    template = (root/'.env.example').read_text(encoding='utf8')
    for k in ('SURVEY_KEY_V1','ADMIN_TOKEN'):
        template = template.replace('\n'+k+'=\n','\n'+k+'='+secrets.token_hex(32)+'\n')
    with target.open('x',encoding='utf8') as f:
        f.write(template)
    target.chmod(0o600)
    print('Created .env. Keep a secure backup. ADMIN_TOKEN is your researcher password.')
