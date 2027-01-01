#!/usr/bin/env python3
"""Small local process supervisor for the Mode bot on a container without systemd."""
import os, pwd, signal, subprocess, sys, time, urllib.request
from pathlib import Path

os.umask(0o077)
BASE='/opt/mode-agent'
STATE='/var/lib/mode-agent'
LOGDIR=Path('/tmp/mode-agent-logs'); LOGDIR.mkdir(mode=0o700,exist_ok=True)
env_base={k:v for k,v in os.environ.items() if k not in ('HTTP_PROXY','HTTPS_PROXY','ALL_PROXY','http_proxy','https_proxy','all_proxy','CREDENTIALS_DIRECTORY')}
env_base.update({'PYTHONUNBUFFERED':'1','PYTHONDONTWRITEBYTECODE':'1','NO_PROXY':'127.0.0.1,localhost,::1','no_proxy':'127.0.0.1,localhost,::1'})
def envfile(path):
 result={}
 for line in Path(path).read_text().splitlines():
  line=line.strip()
  if not line or line.startswith('#') or '=' not in line: continue
  key,value=line.split('=',1)
  if not key.replace('_','').isalnum(): continue
  if len(value)>=2 and value[0] == value[-1] and value[0] in "\"'": value=value[1:-1]
  result[key]=value
 return result

def demote(user):
 u=pwd.getpwnam(user)
 def run():
  os.setgroups([]);os.setgid(u.pw_gid);os.setuid(u.pw_uid)
 return run

venv=BASE+'/venv/bin/'
accounts_env=envfile('/etc/mode-agent/accounts.env')
internal_secret=Path('/etc/mode-agent/bot-internal-secret').read_text().strip()
accounts_env['MODE_BOT_INTERNAL_SECRET']=internal_secret
telegram_env=envfile('/etc/mode-agent/telegram-api.env')
bot_env={'STATE_DIR':STATE+'/bot','TELEGRAM_LOCAL_API':'1','MODE_STREAM_URL':'http://127.0.0.1:8803','TELEGRAM_BOT_TOKEN':os.environ.get('TELEGRAM_BOT_TOKEN') or Path('/etc/mode-agent/telegram-token').read_text().strip(),'ADMIN_IDS':os.environ.get('ADMIN_IDS','8945731220'),'MODE_SHARED_PASSWORD':Path('/etc/mode-agent/shared-password').read_text().strip(),'MODE_BOT_INTERNAL_SECRET':internal_secret}
gun=[venv+'gunicorn','--workers','1','--timeout','1200','--graceful-timeout','30','--error-logfile','-']
services={
 'accounts':('mode-accounts',gun+['--bind','127.0.0.1:8801','--threads','20','sarvam_api:app'],accounts_env),
 'api':('mode-api',gun+['--bind','127.0.0.1:8802','--threads','32','mode_api_server:app'],{'MODE_ACCOUNTS_URL':'http://127.0.0.1:8801','MODE_MEM_SOFT_MB':'220'}),
 'stream':('mode-api',gun+['--bind','127.0.0.1:8803','--threads','112','mode_api_server:app'],{'MODE_ACCOUNTS_URL':'http://127.0.0.1:8801','MODE_MEM_SOFT_MB':'220'}),
 'telegram':('mode-bot',[BASE+'/telegram-api/bin/telegram-bot-api','--local','--http-ip-address=127.0.0.1','--http-port=8810','--dir='+STATE+'/telegram-session','--temp-dir=/run/mode-telegram-local','--verbosity=0'],telegram_env),
 'bot':('mode-bot',[venv+'python',BASE+'/bot.py'],bot_env),
}
processes={};last_start={};counts={};stopping=False;start_time=time.monotonic();next_check=start_time+120

def start(name):
 user,args,extra=services[name];env=env_base.copy();env.update(extra)
 log=open(LOGDIR/(name+'.log'),'ab',buffering=0)
 try: processes[name]=subprocess.Popen(args,cwd=BASE,env=env,stdin=subprocess.DEVNULL,stdout=log,stderr=subprocess.STDOUT,preexec_fn=demote(user),start_new_session=True)
 finally:log.close()
 last_start[name]=time.monotonic(); print('started',name,flush=True)

def stop(name):
 p=processes.get(name)
 if not p or p.poll() is not None:return
 try:os.killpg(p.pid,signal.SIGTERM)
 except ProcessLookupError:pass

def on_signal(*_):
 global stopping;stopping=True
signal.signal(signal.SIGTERM,on_signal);signal.signal(signal.SIGINT,on_signal)
def health(port):
 try:
  with urllib.request.urlopen('http://127.0.0.1:'+str(port)+'/health',timeout=5) as r:return r.status==200
 except Exception:return False
try:
 while not stopping:
  now=time.monotonic()
  for name in services:
   p=processes.get(name)
   if (p is None or p.poll() is not None) and now-last_start.get(name,0)>8:
    if p is not None:print('restarting exited',name,'status',p.returncode,flush=True)
    start(name)
  if now>=next_check:
   next_check=now+60
   for name,port in [('accounts',8801),('api',8802),('stream',8803)]:
    counts[name]=0 if health(port) else counts.get(name,0)+1
    if counts[name]>=3:print('restarting unhealthy',name,flush=True);stop(name);counts[name]=0
   try:age=time.time()-os.stat(STATE+'/bot/poll.heartbeat').st_mtime
   except OSError:age=9999
   if age>240 and now-last_start.get('bot',now)>240:print('restarting stale bot',flush=True);stop('bot')
   for log in LOGDIR.glob('*.log'):
    try:
     if log.stat().st_size>5*1024*1024:
      with log.open('wb'):pass
    except OSError:pass
  time.sleep(3)
finally:
 for name in reversed(list(services)):stop(name)
 for p in processes.values():
  try:p.wait(timeout=10)
  except subprocess.TimeoutExpired:
   try:os.killpg(p.pid,signal.SIGKILL)
   except ProcessLookupError:pass
