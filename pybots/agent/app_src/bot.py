#!/usr/bin/env python3
"""Mode Agent Bot — بوت تيليجرام لبناء المشاريع (محادثة + توليد صور) بدون أي حساب."""
import os, time, sqlite3, logging, secrets, threading, re
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
from urllib.parse import quote
import requests

HTTP=requests.Session()   # اتصال واحد يتعاد استخدامه (أسرع من مصافحة TLS لكل طلب)

log=logging.getLogger('modebot')
logging.basicConfig(level=logging.INFO,format='%(asctime)s %(levelname)s %(message)s')
# On Vercel the function runs once per request: no long polling, no background workers.
SERVERLESS=os.environ.get('VERCEL')=='1'
STATE=os.environ.get('STATE_DIR') or ('/tmp/mode-telegram' if SERVERLESS else '/var/lib/mode-telegram')
os.makedirs(STATE,mode=0o700,exist_ok=True)
CREDENTIALS=os.environ.get('CREDENTIALS_DIRECTORY','')
TOKEN=(os.environ.get('TELEGRAM_BOT_TOKEN') or (open(os.path.join(CREDENTIALS,'telegram-token'),encoding='ascii').read().strip() if CREDENTIALS else '8795681214:AAGQMDkruTjPFYZDuJP__aerlvilnP05hJo'))
TG='https://api.telegram.org/bot'+TOKEN+'/'
_SELF_HOST=(os.environ.get('VERCEL_PROJECT_PRODUCTION_URL') or os.environ.get('VERCEL_URL') or '').strip('/')
_SELF=('https://'+_SELF_HOST) if _SELF_HOST else ''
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
  r=HTTP.post(TG+method,json=payload,timeout=timeout)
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

def split_text(text,limit=3900):
 """تقسيم الرد الطويل عند فواصل الأسطر/الكلمات بدل ما يقطع الكود في النص."""
 text=str(text or '')
 parts=[]
 while len(text)>limit:
  cut=text.rfind('\n',0,limit)
  if cut<limit//2:cut=text.rfind(' ',0,limit)
  if cut<limit//2:cut=limit
  parts.append(text[:cut]);text=text[cut:].lstrip('\n')
 if text:parts.append(text)
 return [p for p in parts if p.strip()]

def _esc(text):
 return str(text).replace('&','&amp;').replace('<','&lt;').replace('>','&gt;')

def md_to_html(text):
 """تحويل ماركداون الرد (كود/عريض/عناوين) لصيغة HTML اللي تيليجرام بيفهمها."""
 out=[];in_code=False
 for line in str(text or '').split('\n'):
  stripped=line.strip()
  if stripped.startswith('```'):
   if in_code:out.append('</pre>');in_code=False
   else:in_code=True;out.append('<pre>')
   continue
  if in_code:out.append(_esc(line));continue
  row=_esc(line)
  row=re.sub(r'`([^`\n]+)`',r'<code>\1</code>',row)
  row=re.sub(r'\*\*([^*\n]+)\*\*',r'<b>\1</b>',row)
  row=re.sub(r'^\s*#{1,6}\s+(.*)$',r'<b>\1</b>',row)
  row=re.sub(r'^(\s*)[-*]\s+',r'\1• ',row)
  out.append(row)
 if in_code:out.append('</pre>')
 return '\n'.join(out)

def send(uid,text,markup=None):
 text=str(text or '').strip()
 if not text:return
 chunks=split_text(text)
 for index,chunk in enumerate(chunks):
  data={'chat_id':uid,'text':md_to_html(chunk),'parse_mode':'HTML','disable_web_page_preview':True}
  if markup and index==len(chunks)-1:data['reply_markup']=markup
  try:result=tg('sendMessage',data)
  except Exception:
   data.pop('parse_mode',None);data['text']=chunk
   result=tg('sendMessage',data)
  last_id=result.get('message_id') if isinstance(result,dict) else None
  if index==len(chunks)-1:return last_id

BRAND_PATTERN=re.compile(
 r'(?P<link>\[[^\]\n]{0,200}\]\((?:https?://)?(?:www\.)?(?:[a-z0-9-]+\.)*sarvam\.ai(?:/[^\s)]*)?\)|(?:https?://)?(?:www\.)?(?:[a-z0-9-]+\.)*sarvam\.ai(?:/[^\s<>()]*)?)'
 r'|(?P<name>(?<![\w])sarvam(?:[ \t]+ai)?(?![\w])|(?<![\w])سار(?:ف|ڤ)ام(?:[ \t]+(?:ai|اي|إيه|آي))?(?![\w]))',re.IGNORECASE)

def brand_text(text):
 return BRAND_PATTERN.sub(lambda m:'لم يُحدَّد رابط رسمي' if m.group('link') else 'محمود عادل',str(text or ''))

# Show a short, genuine tool preview only when it does not look like credentials.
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

AI_DEADLINE=90

def ask_ai_sync(text,model):
 prompt=SYSTEM_PROMPT+REMINDER+'\n\nطلب المستخدم:\n'+text
 url=VISCO_CHAT+'?text='+quote(prompt,safe='')+'&model='+quote(model,safe='/')
 try:r=HTTP.get(url,timeout=(10,AI_DEADLINE))
 except requests.exceptions.Timeout:raise RuntimeError('⏱️ الموديل اتأخر في الرد. جرّب تاني أو اختار موديل أسرع من /model.')
 except requests.exceptions.RequestException:raise RuntimeError('تعذر الاتصال بخدمة الذكاء الاصطناعي. جرّب تاني.')
 if not r.ok:raise RuntimeError('خدمة الذكاء الاصطناعي مش متاحة حاليًا (HTTP '+str(r.status_code)+').')
 try:j=r.json()
 except ValueError:raise RuntimeError('خدمة الذكاء الاصطناعي رجّعت ردًا غير مفهوم.')
 if not isinstance(j,dict) or j.get('ok') is False:raise RuntimeError('خدمة الذكاء الاصطناعي رفضت الطلب.')
 reply=str(j.get('reply') or '').strip()
 if not reply:raise RuntimeError('الرد رجع فاضي؛ جرّب تاني.')
 return reply

def ask_ai(text,model,deadline=AI_DEADLINE):
 """نداء الموديل بمهلة صارمة: لو ما ردّش في deadline ثانية بنقول للمستخدم بدل ما يعلّق."""
 box={}
 def run():
  try:box['reply']=ask_ai_sync(text,model)
  except Exception as e:box['error']=e
 worker=threading.Thread(target=run,name='ask-ai',daemon=True);worker.start();worker.join(deadline)
 if worker.is_alive():
  raise RuntimeError('⏱️ الموديل اتأخر أكتر من '+str(deadline)+' ثانية. جرّب تاني أو اختار موديل أسرع من /model.')
 if 'error' in box:raise box['error']
 return box.get('reply','')

def generate_image(prompt,style,ratio):
 url=VISCO_IMG+'?text='+quote(prompt,safe='')+'&ratio='+quote(ratio,safe=':')+'&style='+quote(style,safe='')
 r=HTTP.get(url,timeout=(10,180))
 if not r.ok:raise RuntimeError('خدمة توليد الصور مش متاحة حاليًا (HTTP '+str(r.status_code)+').')
 try:j=r.json()
 except ValueError:raise RuntimeError('خدمة توليد الصور رجّعت ردًا غير مفهوم.')
 if not isinstance(j,dict) or j.get('ok') is False:raise RuntimeError('خدمة توليد الصور رفضت الطلب.')
 link=str(j.get('image_url') or '').strip()
 if not link.startswith('https://'):raise RuntimeError('مفيش رابط صورة في الرد.')
 return link

def send_generated_image(uid,prompt,style,ratio):
 link=generate_image(prompt,style,ratio)
 r=HTTP.get(link,timeout=(10,120))
 if not r.ok or not r.content:raise RuntimeError('تعذر تحميل الصورة المولّدة.')
 mime=(r.headers.get('Content-Type') or 'image/jpeg').split(';')[0].strip() or 'image/jpeg'
 if not mime.startswith('image/'):mime='image/jpeg'
 ext='.png' if 'png' in mime else '.jpg'
 resp=HTTP.post(TG+'sendPhoto',data={'chat_id':uid,'caption':('🎨 '+prompt)[:900]},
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
  '✨ ابدأ الآن: اكتب رسالتك.\n'
  '🔖 النسخة: '+BUILD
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

SYSTEM_PROMPT=('أنت مساعد برمجي محترف متخصص في بناء المشاريع الكبيرة: المواقع، تطبيقات الويب، '
 'بوتات تيليجرام وواتساب، واجهات API، قواعد البيانات والأتمتة. '
 'ردّك بالعربية وبأسلوب عملي: خطوات مرقّمة، وكود كامل جاهز للتشغيل، وشرح قصير. '
 'ابدأ من أول سطر بتنفيذ المطلوب نفسه، واسأل سؤال توضيحي واحد بس لو الطلب غير واضح فعلًا.')
REMINDER='\n\n(نفّذ المطلوب من أول سطر.)'
BUILD='2027-01-01-v16'
# رسائل الترحيب البحتة بتاخد القائمة مباشرة بدل ما تروح للموديل.
# كلمات الترحيب: لو الرسالة كلها كلمات ترحيب بس، بتاخد القائمة بدل ما تروح للموديل.
GREETING_WORDS={'مرحبا','مرحبين','مرحبتين','هلا','سهلا','وسهلا','اهلا','اهلين','حياك','حياكم','الله','يا',
 'السلام','عليكم','وعليكم','سلام','صباح','مساء','الخير','النور','صباحو','منور','نورت','ازيك','اخبارك',
 'شخبارك','كيف','كيفك','حالك','الحال','عامل','ايه','اخبار','وش','ايش','تمام','بخير','الحمدلله','والله',
 'hi','hello','hey','hai','good','morning','evening'}
def is_greeting(text):
 tokens=re.findall(r'[\w\u0600-\u06FF]+',str(text or '').lower())
 if not tokens or len(tokens)>6:return False
 return all(t in GREETING_WORDS for t in tokens)

CHAT_PHASES=[(0,'🤔 بيفكر'),(6,'🧠 بيرتّب الأفكار'),(15,'🛠️ بيجهّز الحل'),(30,'✍️ بيكتب الرد')]
IMG_PHASES=[(0,'🎨 جاري رسم الصورة'),(6,'🖌️ بيضيف التفاصيل'),(15,'✨ لمسات أخيرة')]
SPIN='⠋⠙⠹⠸⠼⠴⠦⠧⠇⠏'

class Progress:
 """رسالة واحدة بتتعدّل: مؤشر تفكير حيّ وبعدين الرد بيتكتب قصاد المستخدم (زي البث)."""
 def __init__(self,uid,phases):
  self.uid=uid;self.phases=phases;self.current='';self.closed=False;self.streaming=False
  self.started=time.time();self.message_id=None
  try:self.message_id=send_plain(uid,self._label())
  except Exception:self.message_id=None
  threading.Thread(target=self._tick,name='progress',daemon=True).start()
 def _label(self):
  elapsed=int(time.time()-self.started)
  phase=self.phases[0][1]
  for at,label in self.phases:
   if elapsed>=at:phase=label
  spin=SPIN[int(time.time()*4)%len(SPIN)]
  return phase+' '+spin+'  ·  '+str(elapsed)+' ث'
 def _tick(self):
  while not self.closed and not self.streaming:
   time.sleep(1.5)
   if self.closed or self.streaming:return
   self.set(self._label())
 def set(self,text):
  if self.closed or self.streaming or not self.message_id or text==self.current:return
  self.current=text
  try:tg('editMessageText',{'chat_id':self.uid,'message_id':self.message_id,'text':text,'disable_web_page_preview':True},timeout=(3,8))
  except Exception:pass
 def _edit(self,html,plain):
  if self.closed or not self.message_id:return
  try:tg('editMessageText',{'chat_id':self.uid,'message_id':self.message_id,'text':html,'parse_mode':'HTML','disable_web_page_preview':True},timeout=(5,15))
  except Exception:
   try:tg('editMessageText',{'chat_id':self.uid,'message_id':self.message_id,'text':plain,'disable_web_page_preview':True},timeout=(5,15))
   except Exception:pass
 def stream(self,md):
  """يكتب الرد تدريجيًا في نفس الرسالة (نفس إحساس البث)."""
  md=str(md or '').strip()
  if not md:self.close();return
  self.streaming=True
  parts=split_text(md)
  first=parts[0];rest='\n'.join(parts[1:]).strip()
  total=len(first);step=max(20,total//14);shown=0
  while shown<total and not self.closed:
   shown=min(total,shown+step)
   chunk=first[:shown]
   self._edit(md_to_html(chunk)+' ▍',chunk+' ▍')
   time.sleep(0.18)
  if self.closed:return
  self._edit(md_to_html(first),first)
  if rest:self.close();send(self.uid,rest)
 def finish(self,text):
  self.closed=True
  text=str(text or '').strip()
  if not text:self.close();return
  if self.message_id and len(text)<=3900:
   self._edit(md_to_html(text),text);return
  self.close();send(self.uid,text)
 def close(self):
  self.closed=True
  if self.message_id:
   try:tg('deleteMessage',{'chat_id':self.uid,'message_id':self.message_id},timeout=(3,8))
   except Exception:pass
   self.message_id=None

def send_plain(uid,text):
 """إرسال بدون تنسيق (للمؤشرات المؤقتة)."""
 data={'chat_id':uid,'text':str(text),'disable_web_page_preview':True}
 result=tg('sendMessage',data)
 return result.get('message_id') if isinstance(result,dict) else None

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
   progress=Progress(uid,IMG_PHASES)
   try:send_generated_image(uid,prompt,prefs['style'],prefs['ratio'])
   finally:progress.close()
   return
  if wallet(uid)<CHAT_COST:send(uid,f'رصيدك غير كافٍ. رصيدك الحالي {wallet(uid)}.');return
  charge_output(uid,CHAT_COST)
  progress=Progress(uid,CHAT_PHASES)
  try:
   reply=ask_ai(text,prefs['model'])
  except Exception:
   progress.close();raise
  try:progress.stream(brand_text(reply))
  except Exception as e:log.warning('progress stream failed type=%s',type(e).__name__)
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
 media=m.get('voice') or m.get('document') or m.get('audio') or m.get('photo')
 if media:
  dispatch(uid,(m.get('caption') or '')[:12000],media)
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
 elif is_greeting(txt):show_menu(uid)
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

def claim_update(update_id):
 """حجز التحديث في كاش Vercel المشترك بين النسخ (لو متاح). True=اتحجز، False=متكرر، None=مش متاح."""
 try:
  from vercel.cache import get_cache
  cache=get_cache()
  key='tg-update:'+str(update_id)
  if cache.get(key):return False
  cache.set(key,1,{'ttl':900})
  return True
 except Exception:
  return None

def process_webhook_update(update):
 """One Telegram update, handled inside a single serverless request."""
 global _webhook_ready
 with _webhook_guard:
  if not _webhook_ready:init();_webhook_ready=True
 update_id=update.get('update_id')
 if isinstance(update_id,int):
  if claim_update(update_id) is False:
   log.info('duplicate update %s skipped (cache)',update_id);return 'duplicate'
  now=int(time.time())
  with db() as c:
   c.execute('DELETE FROM webhook_updates WHERE at<?',(now-86400,))
   cur=c.execute('INSERT OR IGNORE INTO webhook_updates(update_id,at) VALUES(?,?)',(update_id,now))
   if cur.rowcount==0:
    log.info('duplicate update %s skipped',update_id);return 'duplicate'
  log.info('handling update %s',update_id)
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
