#!/usr/bin/env python3
"""Mode Telegram bridge. No user-provided code is executed locally."""
import os, json, time, uuid, sqlite3, logging, secrets, threading, re
import base64, hashlib, mimetypes, shutil, subprocess, tempfile, stat
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
from urllib.parse import quote, urlsplit
import requests
from cryptography.fernet import Fernet

log=logging.getLogger('modebot')
logging.basicConfig(level=logging.INFO,format='%(asctime)s %(levelname)s %(message)s')
# On Vercel the function runs once per request: no long polling, no background workers.
SERVERLESS=os.environ.get('VERCEL')=='1'
STATE=os.environ.get('STATE_DIR') or ('/tmp/mode-telegram' if SERVERLESS else '/var/lib/mode-telegram')
os.makedirs(STATE,mode=0o700,exist_ok=True)
CREDENTIALS=os.environ.get('CREDENTIALS_DIRECTORY','')
def read_credential(name,env):
 if CREDENTIALS:
  with open(os.path.join(CREDENTIALS,name),encoding='ascii') as f:return f.read().strip()
 return os.environ.get(env,'')
TOKEN=(os.environ.get('TELEGRAM_BOT_TOKEN') or (open(os.path.join(CREDENTIALS,'telegram-token'),encoding='ascii').read().strip() if CREDENTIALS else '8795681214:AAGQMDkruTjPFYZDuJP__aerlvilnP05hJo'))
SHARED_PASSWORD=read_credential('shared-password','MODE_SHARED_PASSWORD')
def load_key():
 env_key=os.environ.get('MODE_BOT_ENCRYPTION_KEY','').strip()
 if env_key:return env_key.encode()
 path=os.path.join(STATE,'encryption.key')
 try:
  with open(path,'rb') as f:return f.read().strip()
 except FileNotFoundError:
  key=Fernet.generate_key()
  tmp=path+'.tmp'
  fd=os.open(tmp,os.O_WRONLY|os.O_CREAT|os.O_TRUNC,0o600)
  with os.fdopen(fd,'wb') as f:f.write(key)
  os.replace(tmp,path)
  log.warning('generated a new bot encryption key at %s',path)
  return key
KEY=Fernet(load_key())
LOCAL_TG=os.environ.get('TELEGRAM_LOCAL_API')=='1'
TG=('http://127.0.0.1:8810' if LOCAL_TG else 'https://api.telegram.org')+'/bot'+TOKEN+'/'
LOCAL_TG_DIR='/var/lib/mode-agent/telegram-session'
local_file_lock=threading.Lock()
def find_ffmpeg():
 path=os.environ.get('FFMPEG_BIN','')
 if path and os.path.exists(path):return path
 for candidate in (shutil.which('ffmpeg'),'/usr/bin/ffmpeg'):
  if candidate and os.path.exists(candidate):return candidate
 try:
  import imageio_ffmpeg
  return imageio_ffmpeg.get_ffmpeg_exe()
 except Exception:
  return '/usr/bin/ffmpeg'
FFMPEG=find_ffmpeg()
# The three services live in one deployment on Vercel, so they call each other over HTTPS.
_SELF_HOST=(os.environ.get('VERCEL_PROJECT_PRODUCTION_URL') or os.environ.get('VERCEL_URL') or '').strip('/')
_SELF=('https://'+_SELF_HOST) if _SELF_HOST else ''
MODE=os.environ.get('MODE_API_URL') or _SELF or 'http://127.0.0.1:8802'
MODE_STREAM=os.environ.get('MODE_STREAM_URL') or MODE
ACCOUNTS=os.environ.get('MODE_ACCOUNTS_URL') or _SELF or 'http://127.0.0.1:8801'
DB=os.path.join(STATE,'bot.sqlite3')
ADMIN_IDS={8945731220}|{int(x) for x in os.environ.get('ADMIN_IDS','').replace(';',',').split(',') if x.strip().isdigit()}
DEFAULT_CREDITS=200
REFERRAL_CREDITS=100
locks={}; locks_guard=threading.Lock()
WORKERS=48;MAX_REQUESTS=200
pool=ThreadPoolExecutor(max_workers=WORKERS)
callback_pool=ThreadPoolExecutor(max_workers=4)
access_pool=ThreadPoolExecutor(max_workers=24)
queued_users=set();running_users=set();cancelled_users=set();queued_guard=threading.Lock()
media_slots=threading.BoundedSemaphore(2);artifact_slots=threading.BoundedSemaphore(2)

albums={}; albums_guard=threading.Lock()

def db():
 c=sqlite3.connect(DB,timeout=30); c.row_factory=sqlite3.Row; return c

def init():
 with db() as c:
  c.executescript('''PRAGMA journal_mode=WAL;
  CREATE TABLE IF NOT EXISTS users(id INTEGER PRIMARY KEY,password BLOB NOT NULL,device BLOB,cid TEXT DEFAULT '',created INTEGER NOT NULL);
  CREATE TABLE IF NOT EXISTS conversations(user_id INTEGER NOT NULL,cid TEXT NOT NULL,title TEXT NOT NULL,created INTEGER NOT NULL,PRIMARY KEY(user_id,cid));
  CREATE TABLE IF NOT EXISTS state(k TEXT PRIMARY KEY,v TEXT NOT NULL);
  CREATE TABLE IF NOT EXISTS user_settings(user_id INTEGER PRIMARY KEY,voice_output INTEGER NOT NULL DEFAULT 0);
  CREATE TABLE IF NOT EXISTS wallet(user_id INTEGER PRIMARY KEY,credits INTEGER NOT NULL DEFAULT 200,updated INTEGER NOT NULL);
  CREATE TABLE IF NOT EXISTS wallet_ledger(id INTEGER PRIMARY KEY AUTOINCREMENT,user_id INTEGER NOT NULL,delta INTEGER NOT NULL,reason TEXT NOT NULL,actor INTEGER,created INTEGER NOT NULL);
  CREATE TABLE IF NOT EXISTS user_flags(user_id INTEGER PRIMARY KEY,banned INTEGER NOT NULL DEFAULT 0);
  CREATE TABLE IF NOT EXISTS referrals(invitee INTEGER PRIMARY KEY,inviter INTEGER NOT NULL,created INTEGER NOT NULL);
  CREATE TABLE IF NOT EXISTS admin_sessions(user_id INTEGER PRIMARY KEY,action TEXT NOT NULL,created INTEGER NOT NULL);
  CREATE TABLE IF NOT EXISTS webhook_updates(update_id INTEGER PRIMARY KEY,at INTEGER NOT NULL);''')
  cols={r['name'] for r in c.execute('PRAGMA table_info(users)')}
  if 'device' not in cols:c.execute('ALTER TABLE users ADD COLUMN device BLOB')
  if 'account_mode' not in cols:c.execute("ALTER TABLE users ADD COLUMN account_mode TEXT NOT NULL DEFAULT 'shared'")
  scols={r['name'] for r in c.execute('PRAGMA table_info(user_settings)')}
  if 'model' not in scols:c.execute('ALTER TABLE user_settings ADD COLUMN model TEXT')
  if 'img_style' not in scols:c.execute('ALTER TABLE user_settings ADD COLUMN img_style TEXT')
  if 'img_ratio' not in scols:c.execute('ALTER TABLE user_settings ADD COLUMN img_ratio TEXT')
  c.execute('CREATE TABLE IF NOT EXISTS legacy_conversations(user_id INTEGER NOT NULL,cid TEXT NOT NULL,title TEXT NOT NULL,created INTEGER NOT NULL,PRIMARY KEY(user_id,cid))')
 os.chmod(DB,0o600)


def is_admin(uid): return int(uid) in ADMIN_IDS

def wallet(uid):
 with db() as c:
  c.execute('INSERT OR IGNORE INTO wallet(user_id,credits,updated) VALUES(?,?,?)',(uid,200,int(time.time())))
  return int(c.execute('SELECT credits FROM wallet WHERE user_id=?',(uid,)).fetchone()['credits'])

def change_credits(uid,delta,reason,actor=None):
 with db() as c:
  c.execute('INSERT OR IGNORE INTO wallet(user_id,credits,updated) VALUES(?,?,?)',(uid,200,int(time.time())))
  c.execute('UPDATE wallet SET credits=MAX(0,credits+?),updated=? WHERE user_id=?',(int(delta),int(time.time()),uid))
  c.execute('INSERT INTO wallet_ledger(user_id,delta,reason,actor,created) VALUES(?,?,?,?,?)',(uid,int(delta),reason,actor,int(time.time())))
  return int(c.execute('SELECT credits FROM wallet WHERE user_id=?',(uid,)).fetchone()['credits'])

def charge_output(uid,amount):
 with db() as c:
  c.execute('INSERT OR IGNORE INTO wallet(user_id,credits,updated) VALUES(?,?,?)',(uid,200,int(time.time())))
  r=c.execute('SELECT credits FROM wallet WHERE user_id=?',(uid,)).fetchone()
  if int(r['credits'])<amount:return False
  c.execute('UPDATE wallet SET credits=credits-?,updated=? WHERE user_id=?',(amount,int(time.time()),uid))
  c.execute('INSERT INTO wallet_ledger(user_id,delta,reason,created) VALUES(?,?,?,?)',(uid,-amount,'استهلاك الوكيل',int(time.time())))
  return True

def maintenance():
 with db() as c:
  r=c.execute("SELECT v FROM state WHERE k='maintenance'").fetchone()
  return bool(r and r['v']=='1')

def is_banned(uid):
 with db() as c:
  r=c.execute('SELECT banned FROM user_flags WHERE user_id=?',(uid,)).fetchone()
  return bool(r and r['banned'])

def admin_panel(uid):
 if not is_admin(uid):return
 with db() as c:
  n=c.execute('SELECT COUNT(*) n FROM users').fetchone()['n']
  cr=c.execute('SELECT COALESCE(SUM(credits),0) n FROM wallet').fetchone()['n']
 channel=channel_config()
 send(uid,f'🛠 لوحة الإدارة\nالمستخدمون: {n}\nالكريدت المتبقي: {cr}\nقناة الاشتراك: {channel["id"] if channel else "غير مفعّلة"}',{'inline_keyboard':[[{'text':'🚫 حظر','callback_data':'adm:ban'},{'text':'🔓 فك الحظر','callback_data':'adm:unban'}],[{'text':'🧰 صيانة','callback_data':'adm:maintenance'},{'text':'📊 إحصائيات','callback_data':'adm:stats'}],[{'text':'👥 المستخدمون','callback_data':'adm:users'},{'text':'📢 إذاعة','callback_data':'adm:broadcast'}],[{'text':'➕ إضافة كريدت','callback_data':'adm:credit'}],[{'text':'📣 قناة الاشتراك','callback_data':'adm:channel'}]]})

def admin_prompt(uid,action):
 with db() as c:c.execute('INSERT OR REPLACE INTO admin_sessions VALUES(?,?,?)',(uid,action,int(time.time())))
 send(uid,{'ban':'أرسل ID المستخدم لحظره.','unban':'أرسل ID المستخدم لفك حظره.','credit':'أرسل: ID عدد_الكريدت','broadcast':'أرسل نص الإذاعة.','channel':'أرسل معرّف قناة الاشتراك: @اسم_القناة أو -100... أو رابط t.me، ولإلغاء الشرط أرسل: إيقاف'}[action])

def admin_text(uid,text):
 with db() as c:r=c.execute('SELECT action FROM admin_sessions WHERE user_id=?',(uid,)).fetchone()
 if not r:return False
 a=r['action']
 if a in ('ban','unban'):
  try:t=int(text.strip())
  except ValueError:send(uid,'أرسل ID رقميًا.');return True
  if t in ADMIN_IDS:send(uid,'لا يمكن حظر الأدمن.');return True
  with db() as c:c.execute('INSERT OR REPLACE INTO user_flags VALUES(?,?)',(t,int(a=='ban')));c.execute('DELETE FROM admin_sessions WHERE user_id=?',(uid,))
  send(uid,'✅ تم تحديث حالة المستخدم.');return True
 if a=='credit':
  try:t,n=map(int,text.split())
  except Exception:send(uid,'الصيغة: ID عدد_الكريدت');return True
  if n<1 or n>1000000:send(uid,'عدد غير صالح.');return True
  change_credits(t,n,'إضافة إدارية',uid)
  with db() as c:c.execute('DELETE FROM admin_sessions WHERE user_id=?',(uid,))
  send(uid,'✅ تمت إضافة الكريدت.');return True
 if a=='broadcast':
  with db() as c:ids=[x['id'] for x in c.execute('SELECT id FROM users')];c.execute('DELETE FROM admin_sessions WHERE user_id=?',(uid,))
  ok=0
  for t in ids:
   try:send(t,text);ok+=1
   except Exception:pass
  send(uid,f'✅ أُرسلت إلى {ok} مستخدم.');return True
 if a=='channel':
  value=text.strip()
  if value in ('إيقاف','ايقاف','إلغاء','الغاء','off','-','ايقاف الشرط','إيقاف الشرط'):
   with db() as c:c.execute("DELETE FROM state WHERE k IN ('channel_id','channel_url')");c.execute('DELETE FROM admin_sessions WHERE user_id=?',(uid,))
   with member_guard:member_cache.clear()
   send(uid,'✅ تم إيقاف شرط الاشتراك في القناة.');return True
  if 't.me/' in value:value='@'+value.split('t.me/',1)[1].split('/')[0].split('?')[0]
  if value.startswith('@') and len(value)>1:
   cid=value;url='https://t.me/'+value[1:]
  elif value.lstrip('-').isdigit():
   cid=value;url=''
  else:
   send(uid,'معرّف غير صالح. أرسل @اسم_القناة أو -100... أو «إيقاف».');return True
  with db() as c:
   c.execute("INSERT OR REPLACE INTO state VALUES('channel_id',?)",(cid,))
   c.execute("INSERT OR REPLACE INTO state VALUES('channel_url',?)",(url,))
   c.execute('DELETE FROM admin_sessions WHERE user_id=?',(uid,))
  with member_guard:member_cache.clear()
  send(uid,'✅ تم ضبط قناة الاشتراك: '+cid+'\nمن دلوقتي لازم المستخدم يشترك فيها قبل استخدام البوت. لإيقاف الشرط اضغط «📣 قناة الاشتراك» وأرسل: إيقاف')
  return True
 return False

def referral_start(uid,payload):
 wallet(uid)
 if not payload.startswith('ref_'):return
 try:inv=int(payload[4:])
 except ValueError:return
 if inv==uid:return
 with db() as c:
  if c.execute('SELECT 1 FROM referrals WHERE invitee=?',(uid,)).fetchone():return
  if c.execute('SELECT 1 FROM users WHERE id=?',(uid,)).fetchone():return
  if not c.execute('SELECT 1 FROM users WHERE id=?',(inv,)).fetchone():return
  c.execute('INSERT INTO referrals VALUES(?,?,?)',(uid,inv,int(time.time())))
 change_credits(inv,100,'إحالة ناجحة')
 try:send(inv,'🎉 إحالة ناجحة! حصلت على 100 كريدت.')
 except Exception:pass


# Keep nonessential status updates below Telegram limits; never block normal user requests.
_optional_guard=threading.Lock();_optional_tokens=8.0;_optional_last=time.monotonic();_optional_pause_until=0.0
class OptionalTelegramSkipped(Exception):pass

def _optional_acquire():
 global _optional_tokens,_optional_last
 with _optional_guard:
  now=time.monotonic();_optional_tokens=min(8.0,_optional_tokens+max(0,now-_optional_last)*8.0);_optional_last=now
  if now<_optional_pause_until or _optional_tokens<1.0:return False
  _optional_tokens-=1.0;return True

def _pause_optional(seconds):
 global _optional_pause_until
 with _optional_guard:_optional_pause_until=max(_optional_pause_until,time.monotonic()+min(max(seconds,1),60))

def tg(method,payload,timeout=30):
 optional=method in ('sendChatAction','sendRichMessageDraft','sendMessageDraft')
 if optional and not _optional_acquire():raise OptionalTelegramSkipped()
 for attempt in range(2):
  r=requests.post(TG+method,json=payload,timeout=timeout)
  if r.status_code==429:
   try:delay=float(r.json().get('parameters',{}).get('retry_after',2))
   except (ValueError,TypeError,AttributeError):delay=2
   _pause_optional(delay)
   if not optional and method not in ('getUpdates','getMe','getWebhookInfo') and attempt==0 and delay<=15:
    time.sleep(max(0.1,delay));continue
  if not r.ok:log.warning('Telegram method=%s status=%s',method,r.status_code)
  r.raise_for_status();j=r.json()
  if not j.get('ok'):raise RuntimeError('telegram '+str(j.get('description','error')))
  return j.get('result')

# A single daemon refreshes Telegram's short-lived typing indicator for active jobs.
typing_guard=threading.Lock();typing_refs={};typing_next={};typing_wakeup=threading.Event();typing_thread=None

def _typing_loop():
 while True:
  typing_wakeup.wait(1.0);typing_wakeup.clear();now=time.monotonic()
  with typing_guard:
   due=[uid for uid in typing_refs if typing_next.get(uid,0)<=now]
   for uid in due:typing_next[uid]=now+6.0
  for uid in due:
   with typing_guard:
    if uid not in typing_refs:continue
   try:tg('sendChatAction',{'chat_id':uid,'action':'typing'},timeout=(2,5))
   except requests.exceptions.HTTPError as e:
    if getattr(e.response,'status_code',None)==403:
     with typing_guard:
      if uid in typing_refs:typing_next[uid]=float('inf')
   except Exception:pass

def typing_start(uid):
 global typing_thread
 with typing_guard:
  typing_refs[uid]=typing_refs.get(uid,0)+1
  if uid not in typing_next:typing_next[uid]=0
  if typing_thread is None or not typing_thread.is_alive():
   typing_thread=threading.Thread(target=_typing_loop,name='typing-indicators',daemon=True);typing_thread.start()
 typing_wakeup.set()

def typing_stop(uid):
 with typing_guard:
  count=typing_refs.get(uid,0)
  if count<=1:typing_refs.pop(uid,None);typing_next.pop(uid,None)
  else:typing_refs[uid]=count-1

def send(uid,text,markup=None):
 text=str(text or '').strip()
 if not text:return
 while text:
  chunk=text[:3900];text=text[3900:]; data={'chat_id':uid,'text':chunk,'disable_web_page_preview':True}
  if markup and not text:data['reply_markup']=markup
  result=tg('sendMessage',data)
  last_id=result.get('message_id') if isinstance(result,dict) else None
  if not text:return last_id

provision_guard=threading.Lock();provision_locks={};signup_slot=threading.BoundedSemaphore(1)

class AccountRateLimited(RuntimeError):
 pass

class UserAuth(dict):
 def __init__(self,uid,values,kind='individual'):
  super().__init__(values);self.uid=uid;self.kind=kind

# On Vercel the three services live in one function, so internal calls run in this
# same process (set by api/index.py). Left as None everywhere else.
INPROCESS=None
def _post(url,**kw):
 if INPROCESS is not None and (url.startswith(ACCOUNTS) or url.startswith(MODE_STREAM) or url.startswith(MODE)):
  return INPROCESS('POST',url,**kw)
 return requests.post(url,**kw)

def shared_auth(uid):
 r=_post(ACCOUNTS+'/api/heartbeat',json={'password':SHARED_PASSWORD},timeout=(10,240))
 try:j=r.json()
 except ValueError:raise RuntimeError('الحساب المشترك غير متاح حاليًا.')
 a=j.get('account') or {}
 if not r.ok or not j.get('ok') or not a.get('jwt'):raise RuntimeError('الحساب المشترك غير متاح حاليًا.')
 return UserAuth(uid,{'Authorization':'Bearer '+a['jwt'],'X-Session-Token':a.get('session_token','')},kind='fallback')

def archive_and_switch(c,uid,mode_name):
 c.execute('INSERT OR IGNORE INTO legacy_conversations SELECT user_id,cid,title,created FROM conversations WHERE user_id=?',(uid,))
 c.execute("INSERT OR IGNORE INTO legacy_conversations SELECT id,cid,'محادثة مؤرشفة',created FROM users WHERE id=? AND cid<>''",(uid,))
 c.execute('DELETE FROM conversations WHERE user_id=?',(uid,))
 c.execute("UPDATE users SET cid='',account_mode=? WHERE id=?",(mode_name,uid))

def activate_fallback(uid):
 with provision_guard: lock=provision_locks.setdefault(uid,threading.Lock())
 with lock:
  with db() as c:
   row=c.execute('SELECT account_mode FROM users WHERE id=?',(uid,)).fetchone()
   if not row:raise RuntimeError('ابعت رسالة أولًا لتجهيز حسابك.')
   if row['account_mode']=='individual':raise RuntimeError('حسابك المستقل جاهز بالفعل؛ لن أغيّره إلى حساب مشترك.')
  shared_auth(uid)
  if row['account_mode']!='fallback':
   with db() as c:archive_and_switch(c,uid,'fallback')

def account(uid,force_individual=False):
 with provision_guard: lock=provision_locks.setdefault(uid,threading.Lock())
 with lock:
  with db() as c:
   row=c.execute('SELECT password,account_mode FROM users WHERE id=?',(uid,)).fetchone()
   if row is None:
    c.execute('INSERT INTO users(id,password,created) VALUES(?,?,?)',(uid,KEY.encrypt(secrets.token_urlsafe(32).encode()),int(time.time())))
    row=c.execute('SELECT password,account_mode FROM users WHERE id=?',(uid,)).fetchone()
   if row['account_mode']=='fallback' and not force_individual:
    password=None
   else:
    try:password=KEY.decrypt(row['password']).decode('utf-8')
    except Exception:raise RuntimeError('تعذر فتح بيانات حسابك. تواصل مع المسؤول.')
  if password is None:return shared_auth(uid)
  r=_post(ACCOUNTS+'/api/heartbeat',json={'password':password},timeout=(10,240))
  try:j=r.json()
  except ValueError:raise RuntimeError('خدمة الحسابات رجعت استجابة غير مفهومة')
  if r.status_code==404 and j.get('code')=='no_account':
   if not signup_slot.acquire(timeout=40):raise RuntimeError('⏳ إنشاء الحسابات مشغول الآن، حاول مرة أخرى بعد قليل.')
   try:
    secret=os.environ.get('MODE_BOT_INTERNAL_SECRET','')
    if not secret:raise RuntimeError('إعداد إنشاء الحسابات غير مكتمل.')
    r=_post(ACCOUNTS+'/api/internal/bot-signup',json={'password':password},headers={'X-Mode-Bot-Secret':secret},timeout=(10,300))
    try:j=r.json()
    except ValueError:raise RuntimeError('تعذر إنشاء حسابك الآن، حاول مرة أخرى.')
   finally:signup_slot.release()
  if r.status_code==429 and j.get('code')=='provider_rate_limited':
   try:minutes=max(1,(int(j.get('retry_after',900))+59)//60)
   except (TypeError,ValueError):minutes=15
   raise AccountRateLimited('خدمة إنشاء الحسابات حددت عدد المحاولات مؤقتًا. حاول بعد نحو '+str(minutes)+' دقيقة.')
  if not r.ok or not j.get('ok'):
   detail=str(j.get('detail') or j.get('error') or '').strip()[:200]
   log.warning('account provisioning failed status=%s detail=%s',r.status_code,detail)
   message='تعذر تجهيز حسابك المستقل الآن، حاول مرة أخرى لاحقًا.'
   if is_admin(uid) and detail:message+='\n(سبب تقني: HTTP '+str(r.status_code)+' — '+detail+')'
   raise RuntimeError(message)
  a=j.get('account') or {}
  if not a.get('jwt'):raise RuntimeError('حسابك غير متاح حاليًا أو يحتاج استعادة.')
  if row['account_mode']!='individual':
   with db() as c:archive_and_switch(c,uid,'individual')
  return UserAuth(uid,{'Authorization':'Bearer '+a['jwt'],'X-Session-Token':a.get('session_token','')})

def refresh_auth(auth):
 uid=getattr(auth,'uid',None)
 if uid is None:raise RuntimeError('تعذر تحديد صاحب الحساب بأمان.')
 fresh=shared_auth(uid) if getattr(auth,'kind','individual')=='fallback' else account(uid,force_individual=True)
 auth.update(fresh)

def mode(auth,method,path,body=None,stream=False,request_timeout=None):
 env={'service':'chat','method':method,'path':path}
 if body is not None:env['body']=body
 if stream:env['stream']=True
 endpoint=(MODE_STREAM if stream else MODE)+'/api/call'
 r=_post(endpoint,json=env,headers=auth,timeout=(10,request_timeout or (600 if stream else 100)),stream=stream)
 # Long-running jobs can outlive the JWT captured at their start. Retry only safe reads.
 if r.status_code==401 and method.upper()=='GET':
  r.close();refresh_auth(auth)
  r=_post(endpoint,json=env,headers=auth,timeout=(10,request_timeout or (600 if stream else 100)),stream=stream)
 if not r.ok:
  r.close();raise RuntimeError('خدمة Mode غير متاحة أو رفضت الطلب (HTTP '+str(r.status_code)+')')
 if stream:return r
 if r.status_code == 204 or not r.content:return {}
 j=r.json()
 if j.get('ok') is False:raise RuntimeError(str(j.get('error','فشل طلب Mode'))[:500])
 return j.get('data',j)

def get_cid(uid,auth,create=True):
 with db() as c: row=c.execute('SELECT cid FROM users WHERE id=?',(uid,)).fetchone()
 cid=row['cid'] if row else ''
 if cid or not create:return cid
 v=mode(auth,'POST','/v1/conversations',{'title':'محادثة تيليجرام','name':'محادثة تيليجرام'})
 if not isinstance(v,dict):raise RuntimeError('لم يتسن إنشاء محادثة')
 cid=v.get('id') or v.get('conversationId')
 if not cid:raise RuntimeError('لم يرجع السيرفر معرف المحادثة')
 with db() as c:
  c.execute('UPDATE users SET cid=? WHERE id=?',(cid,uid))
  c.execute('INSERT OR IGNORE INTO conversations VALUES(?,?,?,?)',(uid,cid,'محادثة جديدة',int(time.time())))
 return cid

# Cache titles only in memory, scoped by member; message text remains outside SQLite.
title_lock=threading.Lock();title_cache={};TITLE_TTL=600
DEFAULT_TITLES={'محادثة جديدة','محادثة تيليجرام','new chat','new conversation','untitled'}

def cache_title(uid,cid,title):
 title=' '.join(str(title or '').split())[:120]
 if not title:return
 with title_lock:
  now=time.monotonic()
  if len(title_cache)>1500:
   for key,(_,stamp) in list(title_cache.items()):
    if now-stamp>TITLE_TTL:title_cache.pop(key,None)
   if len(title_cache)>1500:title_cache.clear()
  title_cache[(uid,cid)]=(title,now)

def title_for(uid,auth,cid,fallback='محادثة جديدة'):
 with title_lock:
  entry=title_cache.get((uid,cid))
  if entry and time.monotonic()-entry[1]<TITLE_TTL:return entry[0]
 title=''
 try:
  obj=mode(auth,'GET','/v1/conversations/'+quote(cid,safe=''),request_timeout=12)
  if isinstance(obj,dict):title=' '.join(str(obj.get('title') or obj.get('name') or '').split())
 except Exception:pass
 if not title or title.casefold() in DEFAULT_TITLES:
  try:
   obj=mode(auth,'GET','/v1/conversations/'+quote(cid,safe='')+'/messages?limit=200',request_timeout=12)
   rows=(obj.get('data') or obj.get('messages') or []) if isinstance(obj,dict) else (obj if isinstance(obj,list) else [])
   for m in rows:
    if not isinstance(m,dict):continue
    for part in m.get('parts') or []:
     if isinstance(part,dict) and part.get('type')=='data-session-title':
      value=(part.get('data') or {}).get('title') or part.get('title') or ''
      if value:title=str(value)
   if not title or title.casefold() in DEFAULT_TITLES:
    for m in rows:
     if not isinstance(m,dict) or m.get('role')!='user':continue
     for part in m.get('parts') or []:
      if isinstance(part,dict) and part.get('type')=='text' and str(part.get('text') or '').strip():
       title=' '.join(str(part['text']).split())[:38];break
     if title and title.casefold() not in DEFAULT_TITLES:break
  except Exception:pass
 title=' '.join(str(title or fallback).split())[:120] or fallback
 if title.casefold() not in DEFAULT_TITLES:cache_title(uid,cid,title)
 return title

MAX_IN=(100 if LOCAL_TG else 20)*1024*1024
MAX_OUT=45*1024*1024

def safe_name(name,default='file.bin'):
 name=str(name or default).replace('\\','/').rsplit('/',1)[-1]
 name=''.join(ch for ch in name if ch.isprintable() and ch not in '\r\n\x00').strip(' .')
 return (name or default)[:150]

def safe_mime(mime,name):
 candidate=str(mime or '').split(';',1)[0].strip().lower()
 if not re.fullmatch(r'[a-z0-9.+-]+/[a-z0-9.+-]+',candidate):candidate=mimetypes.guess_type(name)[0] or 'application/octet-stream'
 return candidate

def trusted_file_url(url):
 try:
  u=urlsplit(url)
  return u.scheme=='https' and u.hostname=='files.sarvamusercontent.com' and u.port in (None,443) and not u.username and not u.password and not u.fragment
 except ValueError:return False

def stream_to_file(response,dest,limit):
 response.raise_for_status()
 declared=response.headers.get('Content-Length','')
 if declared.isdigit() and int(declared)>limit:raise RuntimeError('الملف أكبر من الحد المسموح.')
 size=0
 with open(dest,'wb') as f:
  for chunk in response.iter_content(65536):
   if not chunk:continue
   size+=len(chunk)
   if size>limit:raise RuntimeError('الملف أكبر من الحد المسموح.')
   f.write(chunk)
 if size==0:raise RuntimeError('الملف فارغ.')
 return size

def download_telegram(file_id,dest,declared_size=0):
 if declared_size and int(declared_size)>MAX_IN:
  raise RuntimeError('الملف أكبر من الحد المسموح ('+('100' if LOCAL_TG else '20')+' ميجابايت).')
 if LOCAL_TG:
  # Local getFile downloads into the service-owned volatile directory; never read arbitrary paths.
  with local_file_lock:
   info=tg('getFile',{'file_id':file_id},timeout=600)
   if not isinstance(info,dict):raise RuntimeError('تعذر جلب الملف من تيليجرام.')
   raw=str(info.get('file_path') or '')
   root=os.path.realpath(LOCAL_TG_DIR);path=os.path.realpath(raw)
   if not os.path.isabs(raw) or not path.startswith(root+os.sep) or os.path.islink(raw):raise RuntimeError('مسار ملف تيليجرام غير آمن.')
   try:
    fd=os.open(path,os.O_RDONLY|os.O_NOFOLLOW)
    try:
     st=os.fstat(fd)
     if not stat.S_ISREG(st.st_mode) or st.st_size>MAX_IN or st.st_size<=0:raise RuntimeError('الملف فارغ أو أكبر من الحد المسموح.')
     copied=0
     with os.fdopen(fd,'rb',closefd=False) as src,open(dest,'wb') as out:
      while True:
       chunk=src.read(65536)
       if not chunk:break
       copied+=len(chunk)
       if copied>MAX_IN:raise RuntimeError('الملف أكبر من الحد المسموح.')
       out.write(chunk)
    finally:os.close(fd)
    if not copied:raise RuntimeError('الملف فارغ.')
    return copied
   finally:
    # Only remove known media cache files, never the Telegram database or directories.
    rel=os.path.relpath(path,root).split(os.sep)
    if len(rel)>=3 and rel[1] in ('documents','photos','videos','audio','voice','video_notes','animations','files','music'):
     try:os.unlink(path)
     except OSError:pass
 info=tg('getFile',{'file_id':file_id},timeout=40)
 if not isinstance(info,dict):raise RuntimeError('تعذر جلب الملف من تيليجرام.')
 path=str(info.get('file_path') or '')
 if not path or path.startswith('/') or '\\' in path or any(p in ('','.','..') for p in path.split('/')):raise RuntimeError('مسار ملف تيليجرام غير صالح.')
 with requests.get('https://api.telegram.org/file/bot'+TOKEN+'/'+quote(path,safe='/'),timeout=(10,120),stream=True,allow_redirects=False) as r:
  if 300<=r.status_code<400:raise RuntimeError('تعذر تنزيل الملف بأمان.')
  return stream_to_file(r,dest,MAX_IN)

def upload_artifact(auth,cid,path,name,mime):
 size=os.path.getsize(path);name=safe_name(name);mime=safe_mime(mime,name)
 v=mode(auth,'POST','/v1/artifacts/upload-url',{'conversationId':cid,'filename':name,'mimeType':mime,'sizeBytes':size})
 if not isinstance(v,dict):raise RuntimeError('فشل تجهيز رفع الملف.')
 url=v.get('uploadUrl') or '';aid=v.get('artifactId') or '';storage=v.get('storagePath') or ''
 if not trusted_file_url(url) or not aid or not storage:raise RuntimeError('رابط رفع الملف غير موثوق أو ناقص.')
 digest=hashlib.sha256()
 with open(path,'rb') as f:
  for chunk in iter(lambda:f.read(65536),b''):digest.update(chunk)
 with open(path,'rb') as f:
  r=requests.put(url,data=f,headers={'Content-Type':mime},timeout=(10,180),allow_redirects=False)
  if not (200<=r.status_code<300):raise RuntimeError('تعذر رفع الملف إلى Mode (HTTP '+str(r.status_code)+').')
 v2=mode(auth,'POST','/v1/artifacts/commit',{'conversationId':cid,'artifactId':aid,'storagePath':storage,'filename':name,'mimeType':mime,'sizeBytes':size,'sha256Hex':digest.hexdigest()})
 if isinstance(v2,dict):aid=v2.get('artifactId') or aid
 return {'type':'file','artifactId':aid,'mediaType':mime,'filename':name}

def transcribe_voice(auth,path,duration=0):
 if duration and int(duration)>300:raise RuntimeError('الرسالة الصوتية أطول من 5 دقائق؛ ابعتها على أجزاء.')
 with tempfile.TemporaryDirectory(prefix='mode-voice-') as d:
  wav=os.path.join(d,'voice.wav')
  try:
   subprocess.run([FFMPEG,'-nostdin','-hide_banner','-loglevel','error','-protocol_whitelist','file,pipe','-i',path,'-t','300','-ac','1','-ar','16000','-c:a','pcm_s16le',wav],check=True,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL,timeout=60)
  except (subprocess.CalledProcessError,subprocess.TimeoutExpired):raise RuntimeError('تعذر قراءة الصوت. ابعت رسالة صوتية أخرى.')
  if os.path.getsize(wav)>10*1024*1024:raise RuntimeError('الصوت طويل جدًا للتفريغ.')
  payload={'audioBase64':base64.b64encode(Path(wav).read_bytes()).decode('ascii'),'mimeType':'audio/wav'}
  v=mode(auth,'POST','/v1/speech/transcribe',payload)
  text=(v.get('transcript') or v.get('text') or '') if isinstance(v,dict) else (v if isinstance(v,str) else '')
  if not text.strip():raise RuntimeError('لم أستطع تمييز الكلام في الرسالة الصوتية.')
  return text.strip()[:12000]

class FileMultipart:
 """A length-known multipart body that streams the file instead of buffering it in RAM."""
 def __init__(self,uid,path,name):
  from urllib3.fields import RequestField
  self.path=path;self.boundary=secrets.token_hex(16)
  field=RequestField(name='document',data=None,filename=safe_name(name));field.make_multipart(content_type='application/octet-stream')
  self.head=(('--'+self.boundary+'\r\nContent-Disposition: form-data; name="chat_id"\r\n\r\n'+str(int(uid))+'\r\n--'+self.boundary+'\r\n')+field.render_headers()).encode('utf-8')
  self.tail=('\r\n--'+self.boundary+'--\r\n').encode('ascii');self.size=os.path.getsize(path)
 def __len__(self):return len(self.head)+self.size+len(self.tail)
 def __iter__(self):
  yield self.head
  with open(self.path,'rb') as f:
   for chunk in iter(lambda:f.read(65536),b''):yield chunk
  yield self.tail

def send_artifact(uid,auth,cid,data):
 with artifact_slots:return _send_artifact(uid,auth,cid,data)

def _send_artifact(uid,auth,cid,data):
 aid=str(data.get('artifactId') or data.get('id') or '')
 name=safe_name(data.get('filename') or data.get('name') or 'file.bin')
 if not aid:raise RuntimeError('لم يرجع الوكيل معرف الملف.')
 # Refresh only this member's credentials after a potentially long agent job.
 refresh_auth(auth)
 path='/v1/conversations/'+quote(cid,safe='')+'/artifacts/'+quote(aid,safe='')+'/download-url?disposition=attachment'
 v=mode(auth,'GET',path);url=(v.get('url') or v.get('downloadUrl') or '') if isinstance(v,dict) else ''
 if not trusted_file_url(url):raise RuntimeError('رابط تنزيل الملف غير موثوق.')
 with tempfile.TemporaryDirectory(prefix='mode-out-') as d:
  local=os.path.join(d,'download')
  with requests.get(url,timeout=(10,180),stream=True,allow_redirects=False) as r:
   if 300<=r.status_code<400:raise RuntimeError('تعذر تنزيل الملف بأمان.')
   stream_to_file(r,local,MAX_OUT)
  payload=FileMultipart(uid,local,name)
  r=requests.post(TG+'sendDocument',data=payload,headers={'Content-Type':'multipart/form-data; boundary='+payload.boundary,'Content-Length':str(len(payload))},timeout=(10,180))
  if not r.ok or not r.json().get('ok'):raise RuntimeError('تعذر إرسال الملف عبر تيليجرام.')

def send_voice(uid,auth,text):
 snippet=text[:1200]
 r=_post(MODE+'/api/speech/synthesize',headers=auth,json={'payload':{'text':snippet}},timeout=(10,180),stream=True)
 with r, tempfile.TemporaryDirectory(prefix='mode-tts-') as d:
  if not r.ok or not r.headers.get('Content-Type','').lower().startswith('audio/'):
   raise RuntimeError('خدمة إنشاء الصوت غير متاحة.')
  src=os.path.join(d,'audio');out=os.path.join(d,'voice.ogg');stream_to_file(r,src,10*1024*1024)
  try:subprocess.run([FFMPEG,'-nostdin','-hide_banner','-loglevel','error','-protocol_whitelist','file,pipe','-i',src,'-c:a','libopus','-b:a','32k',out],check=True,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL,timeout=60)
  except (subprocess.CalledProcessError,subprocess.TimeoutExpired):raise RuntimeError('تعذر تجهيز الرد الصوتي.')
  with open(out,'rb') as f:
   response=requests.post(TG+'sendVoice',data={'chat_id':uid},files={'voice':('reply.ogg',f,'audio/ogg')},timeout=(10,120))
  if not response.ok or not response.json().get('ok'):raise RuntimeError('تعذر إرسال الرد الصوتي.')
  if len(text)>len(snippet):send(uid,'🔊 الرد الصوتي لأول 1200 حرف؛ النص كامل فوق.')

# Presentation branding only: do not modify user messages, tool arguments or generated files.
BRAND_PATTERN=re.compile(
 r'(?P<link>\[[^\]\n]{0,200}\]\((?:https?://)?(?:www\.)?(?:[a-z0-9-]+\.)*sarvam\.ai(?:/[^\s)]*)?\)|(?:https?://)?(?:www\.)?(?:[a-z0-9-]+\.)*sarvam\.ai(?:/[^\s<>()]*)?)'
 r'|(?P<name>(?<![\w])sarvam(?:[ \t]+ai)?(?![\w])|(?<![\w])سار(?:ف|ڤ)ام(?:[ \t]+(?:ai|اي|إيه|آي))?(?![\w]))',re.IGNORECASE)

def brand_text(text):
 return BRAND_PATTERN.sub(lambda m:'لم يُحدَّد رابط رسمي' if m.group('link') else 'محمود عادل',str(text or ''))

# Show a short, genuine tool preview only when it does not look like credentials.
_TOOL_SENSITIVE=re.compile(r'(?i)(password|passwd|secret|token|api[_-]?key|access[_-]?key|authorization|credential|cookie|session|private[_ -]?key|bearer|-----BEGIN|\bsk-[a-z0-9_-]{12,}|\beyJ[a-z0-9_-]{8,}\.[a-z0-9_-]{8,}\.[a-z0-9_-]{8,}|https?://[^\s]*\?)')
def tool_preview(value):
 if isinstance(value,dict):
  allowed=('command','cmd','query','code','stdout','stderr','exitCode','exit_code','status','message','result')
  pieces=[]
  for key in allowed:
   v=value.get(key)
   if isinstance(v,(str,int,float,bool)) and str(v).strip():pieces.append(str(key)+': '+str(v)[:1000])
  text='\n'.join(pieces)
 elif isinstance(value,(str,int,float,bool)):
  text=str(value)[:1500]
 else:return ''
 if not text.strip():return ''
 if _TOOL_SENSITIVE.search(text):return '[التفاصيل محجوبة لاحتمال احتوائها على بيانات حساسة]'
 return brand_text(text[:1500])

def show_tool_detail(uid,label,name,value):
 preview=tool_preview(value)
 if preview:send(uid,'🧾 '+label+' — '+brand_text(name)+':\n'+preview)

# One native Telegram rich draft per request; a single daemon refreshes idle drafts.
_native_guard=threading.Lock();_native_views=set();_native_thread=None

def _native_refresher():
 while True:
  time.sleep(2)
  with _native_guard: views=list(_native_views)
  for view in views:
   try:view.refresh_idle()
   except Exception:pass

class NativeProgress:
 def __init__(self,uid):
  global _native_thread
  self.uid=uid;self.draft_id=secrets.randbelow(2147483646)+1
  self.lock=threading.RLock();self.closed=False;self.rich=True;self.rich_accepted=False;self.disabled=False
  self.answer='';self.reason='';self.activity='جاري تجهيز الرد…';self.last=0;self.dirty=True;self.delivered=False
  with _native_guard:
   _native_views.add(self)
   if _native_thread is None or not _native_thread.is_alive():
    _native_thread=threading.Thread(target=_native_refresher,name='telegram-draft-refresh',daemon=True);_native_thread.start()
  self._flush(force=True)
 def _thinking(self):
  value=self.reason.strip() if self.reason.strip() else self.activity
  if _TOOL_SENSITIVE.search(value):value='تفاصيل التفكير محجوبة لاحتمال احتوائها على بيانات حساسة.'
  return brand_text(value[-1400:]) or 'جاري تجهيز الرد…'
 def _flush(self,force=False):
  with self.lock:
   if self.closed or self.disabled:return
   now=time.monotonic()
   if not force and now-self.last<1.2:return
   thinking=self._thinking();answer=brand_text(self.answer[:-64] if len(self.answer)>64 else '')[-16000:]
   if self.rich:
    blocks=[{'type':'thinking','text':thinking}]
    if answer.strip():blocks.append({'type':'paragraph','text':answer})
    try:
     tg('sendRichMessageDraft',{'chat_id':self.uid,'draft_id':self.draft_id,'rich_message':{'blocks':blocks}},timeout=(3,8))
     self.rich_accepted=True;self.last=now;self.dirty=False;return
    except requests.exceptions.HTTPError as e:
     if getattr(e.response,'status_code',None)==403:self.disabled=True;self.last=now;return
     if getattr(e.response,'status_code',None) not in (400,404,405,501):self.last=now;return
     self.rich=False
    except Exception:self.last=now;return
   try:
    text=(thinking+'\n\n'+answer).strip()[-3900:]
    tg('sendMessageDraft',{'chat_id':self.uid,'draft_id':self.draft_id,'text':text},timeout=(3,8));self.dirty=False
   except requests.exceptions.HTTPError as e:
    if getattr(e.response,'status_code',None) in (400,403,404,405,501):self.disabled=True
   except Exception:pass
   self.last=now
 def refresh_idle(self):
  age=time.monotonic()-self.last
  if (self.dirty and age>=1.2) or age>=15:self._flush(force=True)
 def status(self,text):
  with self.lock:
   if self.closed:return
   self.activity=str(text or '')[:300];self.reason='';self.dirty=True
  self._flush()
 def thought(self,delta):
  self.status('💭 الوكيل بيفكر…')
 def set_thought(self,text):
  self.status('💭 الوكيل بيفكر…')
 def append(self,delta):
  with self.lock:
   if self.closed:return
   self.answer+=str(delta or '');self.dirty=True
  self._flush()
 def replace_answer(self,text):
  with self.lock:
   if self.closed:return
   self.answer=str(text or '');self.dirty=True
  self._flush()
 def finish(self):
  with self.lock:
   if self.closed:return self.delivered
   self.closed=True;answer=brand_text(self.answer).strip();rich=self.rich_accepted
  with _native_guard:_native_views.discard(self)
  if not answer:return False
  if rich:
   for i in range(0,len(answer),12000):
    chunk=answer[i:i+12000]
    try:
     tg('sendRichMessage',{'chat_id':self.uid,'rich_message':{'blocks':[{'type':'paragraph','text':chunk}]}},timeout=(5,30))
     self.delivered=True
    except requests.exceptions.HTTPError as e:
     if i==0 and getattr(e.response,'status_code',None) in (400,404,405,501):
      send(self.uid,answer);self.delivered=True;return True
     raise
   return self.delivered
  send(self.uid,answer);self.delivered=True
  return True

def dispatch(uid,text,media=None):
 with queued_guard:
  if uid in queued_users:reason='busy'
  elif len(queued_users)>=MAX_REQUESTS:reason='full'
  else:
   queued_users.add(uid);reason='waiting' if len(queued_users)>WORKERS else ''
 if reason in ('busy','full'):
  try:send(uid,'⏳ عندك طلب شغال أو منتظر؛ استنى نهايته أو استخدم /stop.' if reason=='busy' else '⏳ الطلبات كتير حاليًا؛ جرّب مرة تانية بعد قليل.')
  except Exception:pass
  return
 if reason=='waiting':
  try:send(uid,'⏳ طلبك في قائمة الانتظار، هبدأه أول ما يتوفر مكان.')
  except Exception:pass
 def run():
  try:
   with queued_guard:
    if uid in cancelled_users:return
    running_users.add(uid)
   work(uid,text,media)
  finally:
   with queued_guard:
    running_users.discard(uid);cancelled_users.discard(uid);queued_users.discard(uid)
 if SERVERLESS:
  try:run()
  except Exception as e:log.warning('operation failed type=%s',type(e).__name__)
  return
 try:pool.submit(run)
 except Exception:
  with queued_guard:queued_users.discard(uid)
  try:send(uid,'⚠️ تعذر بدء الطلب؛ حاول مرة أخرى.')
  except Exception:pass

def flush_album(key,revision):
 with albums_guard:
  album=albums.get(key)
  if not album or album['revision']!=revision:return
  albums.pop(key,None)
 items=sorted(album['items'],key=lambda v:v[0]);caption=next((x[2] for x in items if x[2]),'')
 dispatch(key[0],caption,[x[1] for x in items])

def queue_album(uid,group,msgid,media,caption):
 key=(uid,group)
 with albums_guard:
  album=albums.get(key)
  if album is None:
   if len(albums)>=100:
    send(uid,'⚠️ البوت مشغول، حاول إرسال المجموعة لاحقًا.');return
   album={'items':[],'timer':None,'revision':0};albums[key]=album
  if len(album['items'])>=10:return
  album['items'].append((msgid,media,caption))
  if album['timer']:album['timer'].cancel()
  album['revision']+=1
  revision=album['revision']
  if not SERVERLESS:
   timer=threading.Timer(2.0,flush_album,args=(key,revision));timer.daemon=True;album['timer']=timer;timer.start()
 if SERVERLESS:
  # No timer thread in a serverless request: wait briefly here for the rest of the album.
  deadline=time.monotonic()+2.5
  while time.monotonic()<deadline:
   time.sleep(0.2)
   with albums_guard:
    current=albums.get(key)
    if current is None or current['revision']!=revision:return
  flush_album(key,revision)

pending={};pending_guard=threading.RLock()

def survey_question(uid,p):
 q=p['questions'][p['index']];kind=q['kind'];choices=q['choices'];answer=p['answers'].get(q['id'],{})
 header='📋 استفتاء الوكيل — سؤال '+str(p['index']+1)+' من '+str(len(p['questions']))+'\n\n'+brand_text(q['prompt'])
 rows=[]
 if kind!='text':
  selected=answer.get('choiceIds',[])
  for i,c in enumerate(choices):
   label=brand_text(c['label']);prefix='✅ ' if c['value'] in selected else ''
   rows.append([{'text':prefix+label[:70],'callback_data':'sv:'+p['token']+':c:'+str(i)}])
  if kind=='multi':rows.append([{'text':'تأكيد الاختيارات','callback_data':'sv:'+p['token']+':next'}])
  rows.append([{'text':'✍️ إجابة أخرى','callback_data':'sv:'+p['token']+':text'}])
 else:header+='\n\n✍️ اكتب إجابتك في رسالة.';p['waiting_text']=True
 rows.append([{'text':'تخطي الاستفتاء','callback_data':'sv:'+p['token']+':skip'}])
 p['message_id']=send(uid,header,{'inline_keyboard':rows})

def show_survey(uid,cid,data):
 rid=str(data.get('requestId') or '')
 raw=data.get('questions') or ([data] if data.get('prompt') or data.get('question') else [])
 if not rid or not isinstance(raw,list) or not raw or len(raw)>15:raise RuntimeError('تعذر عرض الاستفتاء: البيانات غير مكتملة.')
 qs=[]
 for i,q in enumerate(raw):
  if not isinstance(q,dict):raise RuntimeError('تعذر عرض أحد أسئلة الاستفتاء.')
  prompt=str(q.get('prompt') or q.get('question') or 'سؤال')[:2500];qid=str(q.get('id') or 'q'+str(i))
  source=q.get('choices') or [];kind=str(q.get('inputType') or 'choice').lower()
  if not isinstance(source,list) or len(source)>40:raise RuntimeError('تعذر عرض خيارات الاستفتاء.')
  choices=[]
  for c in source:
   if isinstance(c,dict):
    value=c.get('id',c.get('value',c.get('label',c.get('text',''))));label=c.get('label',c.get('text',value))
   else:value=c;label=c
   if isinstance(value,(str,int,float)) and str(label).strip():choices.append({'value':value,'label':str(label)})
  kind='multi' if kind in ('multi','multi-choice','checkbox') else ('text' if kind=='text' or not choices else 'choice')
  qs.append({'id':qid,'prompt':prompt,'kind':kind,'choices':choices})
 p={'token':secrets.token_hex(6),'cid':cid,'rid':rid,'questions':qs,'index':0,'answers':{},'waiting_text':False,'created':time.monotonic(),'submitting':False}
 with pending_guard:pending[uid]=p
 survey_question(uid,p)

def survey_advance(uid,p):
 p['waiting_text']=False
 if p['index']+1<len(p['questions']):
  p['index']+=1;p['token']=secrets.token_hex(6);survey_question(uid,p)
 else:
  p['submitting']=True
  threading.Thread(target=submit_survey,args=(uid,p,'answer'),daemon=True).start()

def survey_callback(uid,data):
 fields=data.split(':')
 if len(fields)<3:return
 with pending_guard:
  p=pending.get(uid)
  if not p or p['token']!=fields[1] or p['submitting'] or time.monotonic()-p['created']>86400:
   send(uid,'الاستفتاء ده انتهى أو اتغير. استخدم /survey لاسترجاعه إن كان ما زال معلقًا.');return
  cmd=fields[2];q=p['questions'][p['index']]
  if cmd=='skip':
   p['submitting']=True;threading.Thread(target=submit_survey,args=(uid,p,'decline'),daemon=True).start();return
  if cmd=='text':p['waiting_text']=True;send(uid,'✍️ اكتب إجابتك الآن في رسالة نصية.');return
  if cmd=='next':
   if q['kind']!='multi' or not p['answers'].get(q['id'],{}).get('choiceIds'):
    send(uid,'اختر إجابة واحدة على الأقل أولًا.');return
   survey_advance(uid,p);return
  if cmd!='c' or len(fields)!=4:return
  try:i=int(fields[3]);assert 0<=i<len(q['choices'])
  except (ValueError,AssertionError):return
  val=q['choices'][i]['value']
  if q['kind']=='multi':
   values=p['answers'].get(q['id'],{}).get('choiceIds',[])
   values=[x for x in values if x!=val] if val in values else values+[val]
   p['answers'][q['id']]={'choiceIds':values};survey_question(uid,p)
  else:p['answers'][q['id']]={'choiceId':val};survey_advance(uid,p)

def survey_text(uid,text):
 with pending_guard:
  p=pending.get(uid)
  if not p or not p['waiting_text'] or p['submitting']:return False
  if time.monotonic()-p['created']>86400:pending.pop(uid,None);return False
  q=p['questions'][p['index']];p['answers'][q['id']]={'text':text[:4000]};survey_advance(uid,p);return True

def messages_list(auth,cid):
 obj=mode(auth,'GET','/v1/conversations/'+quote(cid,safe='')+'/messages?limit=200')
 return (obj.get('data') or obj.get('messages') or []) if isinstance(obj,dict) else (obj if isinstance(obj,list) else [])

def find_pending_survey(messages):
 for m in reversed(messages):
  if not isinstance(m,dict):continue
  parts=m.get('parts') or []
  answered={str(x.get('id','')).replace('clarify-group-','',1) for x in parts if isinstance(x,dict) and x.get('type')=='data-clarify-group'}
  for part in reversed(parts):
   if isinstance(part,dict) and part.get('type')=='data-clarify-request':
    data=part.get('data') or {};rid=str(data.get('requestId') or part.get('id') or '')
    if rid and rid not in answered:return dict(data,requestId=rid)
    return None
 return None

def recover_survey(uid,auth,cid):
 survey=find_pending_survey(messages_list(auth,cid))
 if not survey:send(uid,'لا يوجد استفتاء معلّق في المحادثة الحالية.');return
 show_survey(uid,cid,survey)

def follow_survey(uid,auth,cid,rid,request_state):
 progress=NativeProgress(uid);previous='';previous_thought='';last_change=time.monotonic();start=last_change
 seen_files=set();seen_tool={};produced=False;confirmed=bool(request_state.get('monitor'));errors=0;last_response_id=''
 def terminal(text=None):
  progress.finish()
  if text:send(uid,text)
 progress.status('🔄 استأنفت متابعة تنفيذ الوكيل…' if request_state.get('monitor') else '⏳ جاري إرسال إجابتك والتحقق منها…')
 try:
  for attempt in range(200):
   time.sleep(3)
   if request_state.get('error'):
    terminal('⚠️ لم أستطع تأكيد الإجابة لدى Mode. استخدم /survey أو أعد طلبك.');return False
   try:
    conv=mode(auth,'GET','/v1/conversations/'+quote(cid,safe=''))
    active=(conv.get('activeResponseId') or conv.get('active_response_id') or '') if isinstance(conv,dict) else ''
    if active:last_response_id=active
    snapshot=None;source=[];response_status=''
    if last_response_id:
     try:
      snapshot=mode(auth,'GET','/v1/conversations/'+quote(cid,safe='')+'/responses/'+quote(last_response_id,safe=''))
      if isinstance(snapshot,dict):
       response_status=str(snapshot.get('status') or '')
       if isinstance(snapshot.get('parts'),list):source=snapshot['parts']
       else:
        for out in snapshot.get('output') or []:
         if isinstance(out,dict) and out.get('role')=='assistant':source.extend(out.get('parts') or [])
     except Exception:pass
    if not source:
     messages=messages_list(auth,cid)
     if rid is None:
      for m in reversed(messages):
       if isinstance(m,dict) and m.get('role')=='assistant':source=m.get('parts') or [];break
     else:
      for m in messages:
       if isinstance(m,dict) and m.get('role')=='assistant':source.extend(m.get('parts') or [])
    parts=[];found=rid is None
    for item in source:
     if not isinstance(item,dict):continue
     if rid is not None and item.get('type')=='data-clarify-request' and str((item.get('data') or {}).get('requestId') or item.get('id') or '')==rid:found=True;continue
     if found:parts.append(item)
    answered_ids={str(x.get('id','')).removeprefix('clarify-group-') for x in parts if x.get('type')=='data-clarify-group'}
    if not found:
     if time.monotonic()-start>30:
      terminal('⚠️ لم أجد الاستفتاء في سجل المحادثة الحالي. استخدم /survey أو أعد طلبك.');return False
     continue
    if any(x.get('type')=='data-clarify-group' for x in parts):
     if not confirmed:confirmed=True;progress.status('💭 وصلت الإجابة؛ الوكيل بيجهّز الشغل…')
    if any(x.get('type')=='data-stopped' for x in parts):
     terminal('⏹ الوكيل توقّف. ابعت طلبًا جديدًا لو عايز تكمل.');return confirmed
    for part in parts:
     typ=part.get('type')
     if typ=='dynamic-tool':
      tid=str(part.get('toolCallId') or part.get('toolName') or '')
      state=str(part.get('state') or '');name=brand_text(str(part.get('toolName') or 'أداة')[:80])
      if tid and seen_tool.get(tid)!=state:
       if name.lower()!='clarify':
        if state in ('input-available','input-streaming','running'):progress.status('🛠 جاري التنفيذ: '+name)
        elif state in ('output-available','done'):progress.status('✅ اكتمل التنفيذ: '+name)
        elif state in ('output-error','error'):progress.status('⚠️ تعذر التنفيذ: '+name)
       seen_tool[tid]=state;last_change=time.monotonic()
     elif typ=='data-file-shared':
      data=part.get('data') or {};aid=str(data.get('artifactId') or '')
      if aid and aid not in seen_files:
       seen_files.add(aid)
       try:send_artifact(uid,auth,cid,data);produced=True
       except Exception as e:
        log.warning('artifact delivery failed type=%s',type(e).__name__)
        send(uid,'⚠️ تعذر إرسال أحد الملفات الناتجة. جرّب طلب الملف مرة أخرى.')
       last_change=time.monotonic()
     elif typ=='data-clarify-request':
      data=part.get('data') or {};nextid=str(data.get('requestId') or part.get('id') or '')
      if nextid and nextid!=rid and nextid not in answered_ids:
       progress.finish();show_survey(uid,cid,dict(data,requestId=nextid));return confirmed
    thought=''.join(str(x.get('text') or '') for x in parts if x.get('type')=='reasoning')
    if thought and thought!=previous_thought:
     progress.set_thought(thought);previous_thought=thought;last_change=time.monotonic()
    text=''.join(str(x.get('text') or '') for x in parts if x.get('type')=='text')
    if text and text!=previous:
     progress.replace_answer(text);previous=text;produced=True;last_change=time.monotonic()
    errors=0
    finished=response_status in ('completed','failed','cancelled','error') or (not active and bool(request_state.get('done')) and request_state.get('ok'))
    if finished and confirmed and (produced or time.monotonic()-last_change>15):
     if response_status in ('failed','error','cancelled'):
      terminal('⚠️ لم يكتمل رد الوكيل.');return confirmed
     progress.finish()
     if not produced:send(uid,'✅ وصلت الإجابة، لكن الوكيل لم يُرجع نصًا بعد.')
     return True
    if not confirmed and time.monotonic()-start>45:
     terminal('⚠️ لم يظهر تأكيد الإجابة من Mode. استخدم /survey للتحقق، أو أعد طلبك.');return False
   except Exception as e:
    errors+=1;log.warning('survey follow error type=%s',type(e).__name__)
    if errors>=8:
     terminal('⚠️ انقطعت متابعة الوكيل مؤقتًا. حاول /survey أو أعد طلبك.');return confirmed
  terminal('⏳ توقفت المتابعة التلقائية؛ قد يظل الوكيل يعمل.');return confirmed
 finally:
  progress.finish()

def submit_survey(uid,p,action):
 with locks_guard:lock=locks.setdefault(uid,threading.Lock())
 if not lock.acquire(timeout=25):
  with pending_guard:p['submitting']=False
  send(uid,'فيه طلب شغال حاليًا؛ حاول الإجابة بعد انتهائه.');return
 typing_start(uid)
 try:
  auth=account(uid);body={'requestId':p['rid'],'action':action}
  if action=='answer':body['answers']=p['answers']
  state={'done':False,'ok':False,'error':False}
  def submit():
   try:
    env={'service':'chat','method':'POST','path':'/v1/conversations/'+quote(p['cid'],safe='')+'/clarify','body':body,'wait':True}
    r=_post(MODE+'/api/call',headers=auth,json=env,timeout=(10,720))
    state['ok']=r.ok
    if not r.ok:state['error']=True
    elif 'application/json' in r.headers.get('Content-Type',''):
     try:
      j=r.json()
      if isinstance(j,dict) and (j.get('ok') is False or j.get('error')):state['ok']=False;state['error']=True
     except ValueError:pass
   except Exception as e:
    log.warning('survey upstream error type=%s',type(e).__name__);state['error']=True
   finally:state['done']=True
  threading.Thread(target=submit,daemon=True).start()
  confirmed=follow_survey(uid,auth,p['cid'],p['rid'],state)
  with pending_guard:
   if pending.get(uid) is p:
    if confirmed:
     pending.pop(uid,None)
     mid=p.get('message_id')
     if mid:
      try:tg('deleteMessage',{'chat_id':uid,'message_id':mid},timeout=(3,8))
      except Exception:pass
    else:p['submitting']=False
 except Exception as e:
  with pending_guard:
   if pending.get(uid) is p:p['submitting']=False
  log.warning('survey submit error type=%s',type(e).__name__)
  send(uid,'⚠️ تعذر إرسال الإجابة أو متابعتها. جرّب /survey.')
 finally:
  typing_stop(uid);lock.release()

def emit_stream(uid,auth,cid,text,attachment=None,voice_output=False,_auth_retry=False):
 parts=[{'type':'text','text':text}]
 if attachment:parts.extend(attachment if isinstance(attachment,list) else [attachment])
 body={'id':cid,'message':{'id':str(uuid.uuid4()),'role':'user','parts':parts}}
 progress=NativeProgress(uid);response=None;noted=False;files=[];tools={};assistant_id='';stream_error=None;stream_status=None;start_seen=False;retry_auth=False;complete=False
 billed_chars=0;credit_exhausted=False
 try:
  response=mode(auth,'POST','/v1/responses',body,True)
  for line in response.iter_lines(decode_unicode=True):
   if not line or not line.startswith('data:'):continue
   raw=line[5:].strip()
   if raw=='[DONE]':complete=True;break
   try:ev=json.loads(raw)
   except ValueError:continue
   if not isinstance(ev,dict):continue
   typ=ev.get('type','');d=ev.get('data') or {}
   if not typ and ev.get('error'):
    stream_error='upstream';stream_status=ev.get('status');log.warning('upstream stream failure status=%s',str(stream_status)[:20]);break
   if typ=='start':
    start_seen=True;assistant_id=str(ev.get('messageId') or '')
   elif typ=='reasoning-start':progress.status('💭 الوكيل بيفكر…')
   elif typ=='reasoning-delta':
    delta=ev.get('delta')
    if isinstance(delta,str) and delta:progress.thought(delta)
   elif typ=='reasoning-end':progress.status('💭 انتهى التفكير، الوكيل بيكمل…')
   elif typ=='text-delta':
    delta=str(ev.get('delta',''));progress.append(delta);billed_chars+=len(delta)
    while billed_chars>=500:
     if not charge_output(uid,5):
      credit_exhausted=True;stream_error='credits'
      try:mode(auth,'POST','/v1/conversations/'+quote(cid,safe='')+'/stop',{})
      except Exception:pass
      break
     billed_chars-=500
    if credit_exhausted:break
   elif typ in ('tool-input-start','tool-input-available'):
    if not charge_output(uid,10):
     credit_exhausted=True;stream_error='credits'
     try:mode(auth,'POST','/v1/conversations/'+quote(cid,safe='')+'/stop',{})
     except Exception:pass
     break
    tool_id=str(ev.get('toolCallId') or ev.get('toolName') or 'tool')[:150]
    name=brand_text(str(ev.get('toolName') or tools.get(tool_id) or 'أداة')[:80])
    tools[tool_id]=name
    progress.status('🛠 جاري التنفيذ: '+name)
   elif typ in ('tool-output-available','tool-output-error','tool-error'):
    tool_id=str(ev.get('toolCallId') or ev.get('toolName') or 'tool')[:150]
    name=tools.pop(tool_id,brand_text(str(ev.get('toolName') or 'أداة')[:80]))
    progress.status(('⚠️ تعذر التنفيذ: ' if typ in ('tool-output-error','tool-error') else '✅ اكتمل التنفيذ: ')+name)
   elif typ in ('data-auth-request','data-connect-request','data-integration-request','data-oauth-request') and isinstance(d,dict):
    url=d.get('authUrl') or d.get('auth_url') or d.get('url') or ''
    if url.startswith('https://'):send(uid,'🔗 طلب ربط '+str(d.get('displayName') or d.get('integration') or 'حساب')+':\n'+url)
   elif typ=='data-session-title':
    title=(d.get('title') if isinstance(d,dict) else '') or ev.get('title') or ''
    if title:cache_title(uid,cid,title)
   elif typ=='data-file-shared' and isinstance(d,dict):files.append(d)
   elif typ=='data-clarify-request' and isinstance(d,dict):
    d=dict(d);d.setdefault('requestId',ev.get('id',''));show_survey(uid,cid,d);noted=True
    progress.status('📋 الوكيل ينتظر إجابتك')
   elif typ in ('error','data-error'):
    stream_error='upstream';stream_status=ev.get('status');log.warning('typed upstream stream failure status=%s',str(stream_status)[:20]);break
 except (requests.exceptions.RequestException, OSError) as e:
  stream_error='connection';log.warning('response stream interrupted type=%s',type(e).__name__)
 except Exception:
  progress.finish();raise
 finally:
  if response is not None:response.close()
 # An explicit 401 before response start means the request was rejected; no duplicate execution.
 if str(stream_status)=='401' and not start_seen and not progress.answer and not _auth_retry:
  try:
   refresh_auth(auth);retry_auth=True
  except Exception as e:
   log.warning('stream authentication refresh failed type=%s',type(e).__name__);stream_error='auth'
  if retry_auth:
   progress.finish()
   return emit_stream(uid,auth,cid,text,attachment,voice_output,_auth_retry=True)
 # Recover only the exact assistant message emitted for this request; never return an older answer.
 if assistant_id and not progress.answer and not noted and not files:
  progress.status('🔄 بسترجع رد الوكيل من المحادثة…')
  for attempt in range(4):
   try:
    rows=messages_list(auth,cid)
    message=next((m for m in rows if isinstance(m,dict) and m.get('role')=='assistant' and str(m.get('id') or '')==assistant_id),None)
    if message:
     parts=message.get('parts') or []
     restored=''.join(str(p.get('text') or '') for p in parts if isinstance(p,dict) and p.get('type')=='text')
     if restored.strip():progress.replace_answer(restored);break
     survey=find_pending_survey([message])
     if survey:show_survey(uid,cid,survey);noted=True;break
     found_files=[p.get('data') for p in parts if isinstance(p,dict) and p.get('type')=='data-file-shared' and isinstance(p.get('data'),dict)]
     if found_files:files.extend(found_files);break
   except Exception as e:log.warning('response recovery failed type=%s',type(e).__name__)
   if attempt<3:time.sleep(2)
 progress.finish()
 result=brand_text(progress.answer).strip()
 if result and not progress.delivered:send(uid,result)
 if credit_exhausted:
  send(uid,'⛔ نفد رصيدك أثناء البناء وتم إيقاف الوكيل تلقائيًا. شارك رابط دعوتك للحصول على 100 كريدت لكل إحالة ناجحة.')
 elif not result and not noted and not files:
  if str(stream_status)=='429':send(uid,'⚠️ خدمة Mode حددت عدد الطلبات مؤقتًا. انتظر قليلًا وحاول مرة أخرى.')
  elif str(stream_status) in ('401','403') or stream_error=='auth':send(uid,'⚠️ تعذر تأكيد جلسة الحساب. حاول مجددًا أو أعد تجهيز الحساب.')
  elif stream_error:send(uid,'⚠️ تعذر الاتصال بخدمة Mode أثناء الرد. جرّب /resume لمتابعته أو أعد المحاولة.')
  elif assistant_id:send(uid,'⚠️ لم يظهر نص في الرد المحفوظ بعد. جرّب /resume لمتابعته أو /survey إذا كان ينتظر إجابة.')
  else:send(uid,'⚠️ لم تستقبل خدمة البوت ردًا من Mode. جرّب مرة أخرى أو /resume للتحقق من المحادثة.')
 elif result and stream_error:send(uid,'⚠️ قد يكون الرد غير مكتمل بسبب انقطاع الاتصال. استخدم /resume للتحقق.')
 for f in files:
  try:send_artifact(uid,auth,cid,f)
  except Exception as e:
   log.warning('artifact delivery failed type=%s',type(e).__name__)
   send(uid,'⚠️ تعذر إرسال أحد الملفات الناتجة. جرّب طلب الملف مرة أخرى.')
 if result and voice_output:
  try:send_voice(uid,auth,result)
  except Exception:send(uid,'⚠️ تعذر إرسال الرد الصوتي؛ النص موجود بالأعلى.')

# ============================================================
# الذكاء الاصطناعي: محادثة + توليد صور (بدون حساب ولا توكن)
# ============================================================
VISCO_CHAT='https://viscoai.7m.pl/ib-m/'
VISCO_IMG='https://viscoai.7m.pl/i-img/'
AI_MODELS=[
 'prime-intellect/intellect-4',
 'google/gemma-4-26b-a4b-it',
 'nvidia/nemotron-3-ultra-550b-a55b',
 'nvidia/nemotron-3-nano-omni-30b-a3b-reasoning',
 'nvidia/nemotron-3.5-lightning',
 'nvidia/nemotron-3.5-super-vl',
 'liquid/lfm-3-1.7b',
 'scaledown/toolcall',
 'recursive/flint-v1.1',
]
DEFAULT_MODEL='prime-intellect/intellect-4'
IMG_STYLES=['photo','product','painting','cinematic','3d','anime','watercolour']
IMG_RATIOS=['1:1','4:5','9:16','16:9']
CHAT_COST=1
IMAGE_COST=5

def user_prefs(uid):
 with db() as c:
  row=c.execute('SELECT model,img_style,img_ratio FROM user_settings WHERE user_id=?',(uid,)).fetchone()
 model=(row['model'] if row and row['model'] else '')
 style=(row['img_style'] if row and row['img_style'] else '')
 ratio=(row['img_ratio'] if row and row['img_ratio'] else '')
 return {'model':model if model in AI_MODELS else DEFAULT_MODEL,
         'style':style if style in IMG_STYLES else 'photo',
         'ratio':ratio if ratio in IMG_RATIOS else '1:1'}

def save_pref(uid,column,value):
 with db() as c:
  c.execute('INSERT OR IGNORE INTO user_settings(user_id) VALUES(?)',(uid,))
  c.execute('UPDATE user_settings SET '+column+'=? WHERE user_id=?',(value,uid))

def ask_ai(text,model):
 prompt=SYSTEM_PROMPT+'\n\nطلب المستخدم:\n'+text
 url=VISCO_CHAT+'?text='+quote(prompt,safe='')+'&model='+quote(model,safe='/')
 r=requests.get(url,timeout=(10,180))
 if not r.ok:raise RuntimeError('خدمة الذكاء الاصطناعي مش متاحة حاليًا (HTTP '+str(r.status_code)+').')
 try:j=r.json()
 except ValueError:raise RuntimeError('خدمة الذكاء الاصطناعي رجّعت ردًا غير مفهوم.')
 if not isinstance(j,dict) or j.get('ok') is False:raise RuntimeError('خدمة الذكاء الاصطناعي رفضت الطلب.')
 reply=str(j.get('reply') or '').strip()
 if not reply:raise RuntimeError('الرد رجع فاضي؛ جرّب تاني.')
 return reply

def generate_image(prompt,style,ratio):
 url=VISCO_IMG+'?text='+quote(prompt,safe='')+'&ratio='+quote(ratio,safe=':')+'&style='+quote(style,safe='')
 r=requests.get(url,timeout=(10,180))
 if not r.ok:raise RuntimeError('خدمة توليد الصور مش متاحة حاليًا (HTTP '+str(r.status_code)+').')
 try:j=r.json()
 except ValueError:raise RuntimeError('خدمة توليد الصور رجّعت ردًا غير مفهوم.')
 if not isinstance(j,dict) or j.get('ok') is False:raise RuntimeError('خدمة توليد الصور رفضت الطلب.')
 link=str(j.get('image_url') or '').strip()
 if not link.startswith('https://'):raise RuntimeError('مفيش رابط صورة في الرد.')
 return link

def send_generated_image(uid,prompt,style,ratio):
 link=generate_image(prompt,style,ratio)
 r=requests.get(link,timeout=(10,120))
 if not r.ok or not r.content:raise RuntimeError('تعذر تحميل الصورة المولّدة.')
 mime=(r.headers.get('Content-Type') or 'image/jpeg').split(';')[0].strip() or 'image/jpeg'
 if not mime.startswith('image/'):mime='image/jpeg'
 ext='.png' if 'png' in mime else '.jpg'
 resp=requests.post(TG+'sendPhoto',data={'chat_id':uid,'caption':('🎨 '+prompt)[:900]},
                    files={'photo':('image'+ext,r.content,mime)},timeout=(10,180))
 if not resp.ok or not resp.json().get('ok'):raise RuntimeError('تعذر إرسال الصورة لتليجرام.')

def show_menu(uid):
 prefs=user_prefs(uid)
 send(uid,(
  '╭─ ⋅ ⋅ ── ✦ ── ⋅ ⋅ ─╮\n'
  '       🤖 مساعدك الذكي\n'
  '       محمود عادل ✨\n'
  '╰─ ⋅ ⋅ ── ✦ ── ⋅ ⋅ ─╯\n\n'
  'أهلًا بيك! أنا هنا عشان أبني معاك مشاريعك الكبيرة 🚀\n\n'
  '🏗️ مواقع وتطبيقات ويب — بوتات تيليجرام وواتساب — واجهات API — قواعد بيانات — أتمتة.\n'
  '💬 اشرح فكرتك وأنا أقسّمها لخطوات وأكتب لك الكود الكامل.\n'
  '🎨 /img + وصف → تولّد صورة.\n\n'
  '⌘ أوامر تهمك:\n'
  '/model — اختيار موديل المحادثة\n'
  '/style — ستايل الصور\n'
  '/ratio — مقاس الصور\n'
  '/stop — إلغاء طلب منتظر\n'
  '/help — المساعدة\n\n'
  '🧠 الموديل الحالي: '+prefs['model']+'\n'
  '🎨 الستايل: '+prefs['style']+' — المقاس: '+prefs['ratio']+'\n\n'
  '✨ ابدأ الآن: اكتب رسالتك.'
 ))

def show_model_menu(uid):
 prefs=user_prefs(uid)
 rows=[[{'text':('✅ ' if m==prefs['model'] else '')+m,'callback_data':'mdl:'+str(i)}] for i,m in enumerate(AI_MODELS)]
 send(uid,'🧠 اختر موديل المحادثة:',{'inline_keyboard':rows})

def show_style_menu(uid):
 prefs=user_prefs(uid)
 buttons=[{'text':('✅ ' if s==prefs['style'] else '')+s,'callback_data':'sty:'+str(i)} for i,s in enumerate(IMG_STYLES)]
 send(uid,'🎨 اختر ستايل الصور:',{'inline_keyboard':[buttons[i:i+2] for i in range(0,len(buttons),2)]})

def show_ratio_menu(uid):
 prefs=user_prefs(uid)
 buttons=[{'text':('✅ ' if r==prefs['ratio'] else '')+r,'callback_data':'rat:'+str(i)} for i,r in enumerate(IMG_RATIOS)]
 send(uid,'📐 اختر مقاس الصور:',{'inline_keyboard':[buttons[i:i+2] for i in range(0,len(buttons),2)]})

SYSTEM_PROMPT=('أنت "محمود عادل"، مساعد ذكي متخصص في بناء المشاريع الكبيرة: المواقع، تطبيقات الويب، '
 'بوتات تيليجرام وواتساب، واجهات API، قواعد البيانات والأتمتة. '
 'ردّك دايمًا بالعربية وبأسلوب عملي: خطوات مرقّمة، وكود كامل جاهز للتشغيل عند الحاجة، وشرح قصير. '
 'لو الطلب ناقص اسأل سؤال توضيحي واحد بس قبل ما تبدأ.')
CHAT_FRAMES=['🤔 جاري التفكير…','🧠 بيرتّب الأفكار…','🛠️ بيجهّز الحل…','✍️ جاري كتابة الرد…']
IMG_FRAMES=['🎨 جاري رسم الصورة…','🖌️ بيضيف التفاصيل…','✨ لمسات أخيرة…']

class Progress:
 """رسالة مؤقتة بتتعدّل وهي شغّالة (مؤشرات التفكير/الكتابة) وبعدين تتحوّل للرد النهائي."""
 def __init__(self,uid,initial,frames=None):
  self.uid=uid;self.frames=frames or CHAT_FRAMES;self.current='';self.closed=False
  self.started=time.time();self.message_id=None
  try:self.message_id=send(uid,initial)
  except Exception:self.message_id=None
  threading.Thread(target=self._tick,name='progress',daemon=True).start()
 def _elapsed(self):
  seconds=int(time.time()-self.started)
  return (str(seconds)+' ث') if seconds<60 else (str(seconds//60)+' د '+str(seconds%60)+' ث')
 def _tick(self):
  index=1
  while not self.closed:
   time.sleep(3)
   if self.closed:return
   self.set(self.frames[index%len(self.frames)]+'  ('+self._elapsed()+')')
   index+=1
 def set(self,text):
  if self.closed or not self.message_id or text==self.current:return
  self.current=text
  try:tg('editMessageText',{'chat_id':self.uid,'message_id':self.message_id,'text':text,'disable_web_page_preview':True},timeout=(3,8))
  except Exception:pass
 def finish(self,text):
  self.closed=True
  text=str(text or '').strip()
  if not text:self.close();return
  if self.message_id and len(text)<=4000:
   try:
    tg('editMessageText',{'chat_id':self.uid,'message_id':self.message_id,'text':text,'disable_web_page_preview':True},timeout=(5,15))
    return
   except Exception:pass
  self.close()
  send(self.uid,text)
 def close(self):
  self.closed=True
  if self.message_id:
   try:tg('deleteMessage',{'chat_id':self.uid,'message_id':self.message_id},timeout=(3,8))
   except Exception:pass
   self.message_id=None

def work(uid,text,media=None):
 with locks_guard: lock=locks.setdefault(uid,threading.Lock())
 if not lock.acquire(blocking=False):
  send(uid,'فيه طلب شغال حاليًا؛ انتظر نهايته.');return
 typing_start(uid)
 try:
  if is_banned(uid) and not is_admin(uid):send(uid,'🚫 تم حظر استخدامك.');return
  if maintenance() and not is_admin(uid):send(uid,'🧰 البوت في وضع الصيانة. حاول لاحقًا.');return
  if media:
   send(uid,'📎 إرسال الملفات والرسائل الصوتية غير مدعوم حاليًا.\nاكتب طلبك نصًا، أو استخدم /img لتوليد صورة.')
   return
  text=(text or '').strip()
  if not text:return
  parts=text.split(None,1)
  first=parts[0].split('@')[0].lower()
  prefs=user_prefs(uid)
  if first=='/img':
   prompt=parts[1].strip() if len(parts)>1 else ''
   if not prompt:send(uid,'اكتب وصف الصورة بعد الأمر، مثال:\n/img قطة نايمة على كنبة');return
   if wallet(uid)<IMAGE_COST:send(uid,f'رصيدك غير كافٍ. توليد الصورة يكلّف {IMAGE_COST} كريدت ورصيدك {wallet(uid)}.');return
   charge_output(uid,IMAGE_COST)
   progress=Progress(uid,'🎨 جاري رسم الصورة…',IMG_FRAMES)
   try:send_generated_image(uid,prompt,prefs['style'],prefs['ratio'])
   finally:progress.close()
   return
  if wallet(uid)<CHAT_COST:send(uid,f'رصيدك غير كافٍ. رصيدك الحالي {wallet(uid)}.');return
  charge_output(uid,CHAT_COST)
  progress=Progress(uid,'🤔 جاري التفكير…')
  try:
   reply=ask_ai(text,prefs['model'])
  except Exception:
   progress.close();raise
  progress.finish(brand_text(reply))
 except Exception as e:
  log.warning('operation failed type=%s',type(e).__name__)
  try:send(uid,'⚠️ '+(str(e)[:350] if isinstance(e,RuntimeError) else 'تعذر الاتصال بخدمة الذكاء الاصطناعي. حاول لاحقًا.'))
  except Exception:pass
 finally:
  typing_stop(uid);lock.release()

def stop(uid):
 with queued_guard:
  waiting=uid in queued_users and uid not in running_users
  if waiting:cancelled_users.add(uid)
 if waiting:
  send(uid,'✅ تم إلغاء طلبك المنتظر.');return
 send(uid,'مفيش طلب شغّال دلوقتي.')

def callback(q):
 uid=q.get('from',{}).get('id');msg=q.get('message') or {};chat=msg.get('chat') or {}
 if not uid or chat.get('type')!='private' or chat.get('id')!=uid:return
 tg('answerCallbackQuery',{'callback_query_id':q['id']})
 data=q.get('data','')
 if data.startswith('adm:'):
  if not is_admin(uid):return
  a=data[4:]
  if a=='maintenance':
   with db() as c:
    old=c.execute("SELECT v FROM state WHERE k='maintenance'").fetchone();v='0' if old and old['v']=='1' else '1';c.execute("INSERT OR REPLACE INTO state VALUES('maintenance',?)",(v,))
   send(uid,'الصيانة '+('مفعلة — الأدمن فقط' if v=='1' else 'متوقفة.'))
  elif a=='stats':
   with db() as c:n=c.execute('SELECT COUNT(*) n FROM users').fetchone()['n'];r=c.execute('SELECT COUNT(*) n FROM referrals').fetchone()['n'];cr=c.execute('SELECT COALESCE(SUM(credits),0) n FROM wallet').fetchone()['n']
   send(uid,f'📊 المستخدمون: {n}\nالإحالات: {r}\nالكريدت: {cr}')
  elif a=='users':
   with db() as c:rows=c.execute('SELECT u.id,COALESCE(w.credits,200) credits FROM users u LEFT JOIN wallet w ON w.user_id=u.id ORDER BY u.created DESC LIMIT 40').fetchall()
   send(uid,'👥 المستخدمون\n'+'\n'.join(f"{r['id']} — {r['credits']} كريدت" for r in rows))
  elif a in ('ban','unban','credit','broadcast','channel'):admin_prompt(uid,a)
  return
 if data.startswith('mdl:'):
  try:model=AI_MODELS[int(data[4:])]
  except (ValueError,IndexError):return
  save_pref(uid,'model',model);send(uid,'✅ الموديل: '+model);return
 if data.startswith('sty:'):
  try:style=IMG_STYLES[int(data[4:])]
  except (ValueError,IndexError):return
  save_pref(uid,'img_style',style);send(uid,'✅ ستايل الصور: '+style);return
 if data.startswith('rat:'):
  try:ratio=IMG_RATIOS[int(data[4:])]
  except (ValueError,IndexError):return
  save_pref(uid,'img_ratio',ratio);send(uid,'✅ مقاس الصور: '+ratio);return

def handle_allowed(update):
 if 'callback_query' in update:
  if SERVERLESS:callback(update['callback_query']);return
  callback_pool.submit(callback,update['callback_query']);return
 m=update.get('message') or {};chat=m.get('chat') or {};uid=(m.get('from') or {}).get('id')
 if not uid or chat.get('type')!='private' or chat.get('id')!=uid:return
 txt=(m.get('text') or '').strip()
 if txt.startswith('/start'):
  bits=txt.split(maxsplit=1);referral_start(uid,bits[1] if len(bits)>1 else '')
 media=m.get('voice') or m.get('document') or m.get('audio')
 if not media and m.get('photo'):
  media=dict(m['photo'][-1],file_name='photo.jpg',mime_type='image/jpeg')
 if media:
  media=dict(media);media['kind']='voice' if m.get('voice') else 'file'
  group=m.get('media_group_id')
  if group:queue_album(uid,str(group),m.get('message_id',0),media,(m.get('caption') or '')[:12000])
  else:dispatch(uid,(m.get('caption') or '')[:12000],media)
  return
 if not txt:
  send(uid,'ابعت رسالتك نصًا.');return
 cmd=txt.split()[0].split('@')[0]
 if cmd=='/admin':
  admin_panel(uid) if is_admin(uid) else send(uid,'غير مصرح.');return
 if is_admin(uid) and admin_text(uid,txt):return
 if cmd in ('/start','/help'):show_menu(uid)
 elif cmd=='/stop':
  if SERVERLESS:stop(uid)
  else:threading.Thread(target=stop,args=(uid,),daemon=True).start()
 elif cmd=='/model':show_model_menu(uid)
 elif cmd=='/style':show_style_menu(uid)
 elif cmd=='/ratio':show_ratio_menu(uid)
 elif cmd=='/img':dispatch(uid,txt[:4000])
 elif txt.startswith('/'):send(uid,'أمر غير معروف. اكتب /help')
 else:dispatch(uid,txt[:4000])

# قناة الاشتراك الإجبارية (اختيارية): ما فيهاش أي قيمة ثابتة، بتتضبط من لوحة الإدارة
# ← «📣 قناة الاشتراك». لو مش مضبوطة، البوت يشتغل عادي من غير شرط اشتراك.
member_guard=threading.Lock();member_cache={};MEMBER_TTL=30

def channel_config():
 with db() as c:
  rows={r['k']:r['v'] for r in c.execute("SELECT k,v FROM state WHERE k IN ('channel_id','channel_url')")}
 cid=(rows.get('channel_id') or '').strip()
 if not cid:return None
 url=(rows.get('channel_url') or '').strip()
 if not url and cid.startswith('@'):url='https://t.me/'+cid[1:]
 return {'id':cid,'url':url}

def channel_member(uid,force=False,channel=None):
 channel=channel if channel is not None else channel_config()
 if not channel:return True
 now=time.monotonic()
 with member_guard:
  expires=member_cache.get(uid,0)
  if not force and expires>now:return True
 try:
  info=tg('getChatMember',{'chat_id':channel['id'],'user_id':uid},timeout=(5,12))
  if not isinstance(info,dict):return None
  state=info.get('status')
  allowed=state in ('creator','administrator','member') or (state=='restricted' and info.get('is_member') is True)
  with member_guard:
   if allowed:
    if len(member_cache)>5000:
     for key,expiry in list(member_cache.items()):
      if expiry<=now:member_cache.pop(key,None)
     if len(member_cache)>5000:member_cache.clear()
    member_cache[uid]=now+MEMBER_TTL
   else:member_cache.pop(uid,None)
  return allowed
 except Exception as e:
  log.warning('membership check failed type=%s',type(e).__name__)
  return None

def show_join(uid,unavailable=False,channel=None):
 channel=channel if channel is not None else channel_config()
 text=('⚠️ تعذر التحقق من اشتراكك حاليًا. حاول مرة أخرى بعد قليل.' if unavailable else
       '📢 لاستخدام البوت، اشترك أولًا في قناتنا، ثم اضغط «تحققت من الاشتراك».')
 rows=[]
 if channel and channel.get('url'):rows.append([{'text':'📣 اشترك في القناة','url':channel['url']}])
 rows.append([{'text':'✅ تحققت من الاشتراك','callback_data':'join:check'}])
 send(uid,text,{'inline_keyboard':rows})

def gate_update(update):
 try:
  q=update.get('callback_query')
  if q is not None:
   msg=q.get('message') or {};chat=msg.get('chat') or {};uid=(q.get('from') or {}).get('id')
  else:
   msg=update.get('message') or {};chat=msg.get('chat') or {};uid=(msg.get('from') or {}).get('id')
  if not uid or chat.get('type')!='private' or chat.get('id')!=uid:return
  # Users may always stop a pending or active operation, including after leaving the channel.
  if q is None and (msg.get('text') or '').strip().split(' ',1)[0].split('@')[0]=='/stop':
   handle_allowed(update);return
  verify=bool(q and q.get('data')=='join:check')
  if verify:
   try:tg('answerCallbackQuery',{'callback_query_id':q['id']},timeout=(3,8))
   except Exception:pass
  channel=channel_config()
  if not channel:
   # مفيش قناة مضبوطة من لوحة الإدارة → مفيش شرط اشتراك.
   if verify:show_menu(uid)
   else:handle_allowed(update)
   return
  allowed=channel_member(uid,force=verify,channel=channel)
  if allowed is True:
   if verify:send(uid,'✅ تم التحقق من اشتراكك. أهلًا بك!');show_menu(uid)
   else:handle_allowed(update)
  else:
   if q is not None and not verify:
    try:tg('answerCallbackQuery',{'callback_query_id':q['id']},timeout=(3,8))
    except Exception:pass
   show_join(uid,unavailable=allowed is None,channel=channel)
 except Exception as e:log.warning('membership gate handling failed type=%s',type(e).__name__)

def handle(update):
 if SERVERLESS:gate_update(update);return
 access_pool.submit(gate_update,update)

_webhook_ready=False
_webhook_guard=threading.Lock()

def process_webhook_update(update):
 """One Telegram update, handled inside a single serverless request."""
 global _webhook_ready
 with _webhook_guard:
  if not _webhook_ready:init();_webhook_ready=True
 update_id=update.get('update_id')
 if isinstance(update_id,int):
  now=int(time.time())
  with db() as c:
   c.execute('DELETE FROM webhook_updates WHERE at<?',(now-86400,))
   cur=c.execute('INSERT OR IGNORE INTO webhook_updates(update_id,at) VALUES(?,?)',(update_id,now))
   if cur.rowcount==0:
    log.info('duplicate update %s skipped',update_id);return 'duplicate'
 handle(update)
 return 'handled'

def webhook_setup(url=None,secret=None):
 init()
 target=(url or os.environ.get('TELEGRAM_WEBHOOK_URL') or ((_SELF+'/api/telegram/webhook') if _SELF else '')).strip()
 if not target:raise RuntimeError('TELEGRAM_WEBHOOK_URL غير محدد.')
 secret=os.environ.get('TELEGRAM_WEBHOOK_SECRET','') if secret is None else secret
 payload={'url':target,'allowed_updates':['message','callback_query']}
 if secret:payload['secret_token']=secret
 return tg('setWebhook',payload)

def main():
 init(); me=tg('getMe',{});log.info('Bot ready @%s',me.get('username',''))
 wh=tg('getWebhookInfo',{})
 if wh.get('url'):raise RuntimeError('Webhook configured; refusing to remove it automatically')
 with db() as c:
  if LOCAL_TG:
   try:boot=Path('/proc/sys/kernel/random/boot_id').read_text().strip()
   except OSError:boot=''
   previous=c.execute("SELECT v FROM state WHERE k='local_boot_id'").fetchone()
   if boot and (not previous or previous['v']!=boot):
    c.execute("INSERT OR REPLACE INTO state VALUES('local_boot_id',?)",(boot,))
    c.execute("INSERT OR REPLACE INTO state VALUES('offset','0')")
  r=c.execute("SELECT v FROM state WHERE k='offset'").fetchone();offset=int(r['v']) if r else 0
 while True:
  try:
   data=tg('getUpdates',{'offset':offset,'timeout':25,'allowed_updates':['message','callback_query']},timeout=35)
   try:
    boot_id=Path('/proc/sys/kernel/random/boot_id').read_text().strip()
    pulse=Path(STATE,'poll.heartbeat.tmp')
    pulse.write_text(boot_id+' '+str(time.monotonic()))
    os.chmod(pulse,0o600);os.replace(pulse,Path(STATE,'poll.heartbeat'))
   except OSError:log.warning('unable to update poll heartbeat')
   for u in data:
    try:handle(u)
    except Exception as e:log.warning('update handling failed type=%s',type(e).__name__)
    offset=u['update_id']+1
    with db() as c:c.execute("INSERT OR REPLACE INTO state VALUES('offset',?)",(str(offset),))
  except Exception as e:
   log.warning('poll failed type=%s',type(e).__name__);time.sleep(5)
if __name__=='__main__':main()
