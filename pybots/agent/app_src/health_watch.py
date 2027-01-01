#!/usr/bin/env python3
"""Recover Mode services after sustained failures. Never log credentials or messages."""
import json, os, subprocess, time, urllib.request
from pathlib import Path

STATE=Path('/run/mode-agent-health-watch.json')
SERVICES=['mode-agent-accounts','mode-agent-api','mode-agent-stream','mode-telegram-local','mode-agent-telegram']

def active(service):
 return subprocess.run(['systemctl','is-active','--quiet',service],timeout=10).returncode==0

def restart(service):
 print('recovering service:',service,flush=True)
 subprocess.run(['systemctl','reset-failed',service],timeout=10,check=False)
 subprocess.run(['systemctl','restart',service],timeout=50,check=False)

def healthy(port):
 try:
  with urllib.request.urlopen('http://127.0.0.1:'+str(port)+'/health',timeout=8) as response:return response.status==200
 except Exception:return False

def local_telegram():
 try:
  token=Path('/etc/mode-agent/telegram-token').read_text().strip()
  request=urllib.request.Request('http://127.0.0.1:8810/bot'+token+'/getMe',data=b'{}',headers={'Content-Type':'application/json'},method='POST')
  with urllib.request.urlopen(request,timeout=8) as response:return response.status==200 and bool(json.load(response).get('ok'))
 except Exception:return False

def main():
 try:counts=json.loads(STATE.read_text())
 except Exception:counts={}
 for service in SERVICES:
  if not active(service):restart(service)
 checks={'mode-agent-accounts':healthy(8801),'mode-agent-api':healthy(8802),'mode-agent-stream':healthy(8803),'mode-telegram-local':local_telegram()}
 try:
  heartbeat=Path('/var/lib/mode-agent/bot/poll.heartbeat')
  parts=heartbeat.read_text().split()
  boot=Path('/proc/sys/kernel/random/boot_id').read_text().strip()
  if len(parts)==2 and parts[0]==boot:
   heartbeat_age=max(0.0,time.monotonic()-float(parts[1]))
  else:heartbeat_age=time.time()-heartbeat.stat().st_mtime
 except (OSError,ValueError):heartbeat_age=float('inf')
 # Do not restart the bot while its Telegram API is unreachable; fix that first.
 checks['mode-agent-telegram']=heartbeat_age<240 or not checks['mode-telegram-local']
 for service,ok in checks.items():
  counts[service]=0 if ok else int(counts.get(service,0))+1
  if counts[service]>=3:
   restart(service);counts[service]=0
 tmp=STATE.with_suffix('.tmp')
 tmp.write_text(json.dumps(counts));os.chmod(tmp,0o600);os.replace(tmp,STATE)

if __name__=='__main__':main()
