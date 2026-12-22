"""Repair local Student Voice settings without replacing a database key."""
import io
import os
from pathlib import Path
import re
import secrets
import tempfile
from dotenv import dotenv_values, set_key

root = Path(__file__).resolve().parent
target = root / '.env'

def main():
    original = target.read_bytes() if target.exists() else None
    text = (original if original is not None else (root / '.env.example').read_bytes()).decode('utf-8-sig')
    cfg = dotenv_values(stream=io.StringIO(text), interpolate=False)
    def setting(k):
        return os.environ.get(k, cfg.get(k) or '')
    if setting('RENDER') or setting('APP_ENV') == 'production' or setting('SURVEY_RPC_TOKEN'):
        raise SystemExit('Cloud settings detected. This repair is only for local SQLite installations.')
    database = Path(setting('V3_DB') or root / 'data' / 'student-v3.sqlite3')
    updates = {}
    key = cfg.get('SURVEY_KEY_V1') or ''
    if not re.fullmatch('[0-9a-fA-F]{64}', key):
        if database.exists() or any(Path(str(database)+s).exists() for s in ('-wal','-shm','-journal')):
            raise SystemExit('Existing database detected. Restore the original 64-character SURVEY_KEY_V1 from your private backup. No files changed. Do not delete the database.')
        key = updates['SURVEY_KEY_V1'] = secrets.token_hex(32)
    admin = cfg.get('ADMIN_TOKEN') or ''
    if len(admin.strip()) < 24 or admin.lower() == key.lower() or admin == cfg.get('SURVEY_CODE'):
        updates['ADMIN_TOKEN'] = secrets.token_urlsafe(32)
    if not (cfg.get('SURVEY_CODE') or '').strip():
        updates['SURVEY_CODE'] = secrets.token_hex(6).upper()
    if updates or original is None or original.startswith(b'\xef\xbb\xbf'):
        with tempfile.NamedTemporaryFile(dir=root,prefix='.env.',delete=False) as f:
            temp=Path(f.name)
            f.write(text.encode('utf8'))
        try:
            for k,v in updates.items():
                set_key(str(temp), k, v, quote_mode='never')
            checked=dotenv_values(temp, interpolate=False)
            if any(checked.get(k)!=v for k,v in {**cfg,**updates}.items()):
                raise SystemExit('Cannot safely update .env. Check for invalid quotes or duplicate settings.')
            if original is not None:
                backup=root/('.env.backup-'+secrets.token_hex(5))
                with backup.open('xb') as f:f.write(original)
                backup.chmod(0o600)
                print('Private backup saved as',backup.name)
            os.replace(temp,target)
        finally:
            temp.unlink(missing_ok=True)
    if updates:print('Generated new values for',', '.join(updates))
    print('In .env use ADMIN_TOKEN for local researcher sign-in and SURVEY_CODE for class access.')
    print('Keep .env and backups private. Never change SURVEY_KEY_V1 for an existing database.')

if __name__=='__main__':
    main()
