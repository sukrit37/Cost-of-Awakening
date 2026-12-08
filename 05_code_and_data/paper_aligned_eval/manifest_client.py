"""Use only the explicitly authorized Manifest OAuth entry; never export its tokens."""
import json
import urllib.request
import urllib.error
from pathlib import Path
URL='https://app.manifest.build/api/v1/mcp'

def credential():
 import win32cred
 try: entries=win32cred.CredEnumerate('*manifest*',0)
 except Exception: raise RuntimeError('No Manifest credential in the Windows credential store.') from None
 for entry in entries:
  blob=entry.get('CredentialBlob',b'')
  for encoding in ['utf-16-le','utf-8']:
   try: obj=json.loads(blob.decode(encoding) if isinstance(blob,bytes) else blob)
   except Exception: continue
   if obj.get('server_name') not in ['manifest','local:manifest'] or obj.get('url')!=URL:continue
   response=obj.get('token_response',{})
   if isinstance(response,str):response=json.loads(response)
   token=response.get('access_token')
   if isinstance(token,str) and token:return token
 raise RuntimeError('Authorized Manifest token was not found in the expected credential entry.')

class Manifest:
 def __init__(self):
  self.token=credential();self.session=None;self.sequence=0
  init=self.rpc('initialize',{'protocolVersion':'2025-03-26','capabilities':{},'clientInfo':{'name':'benign-paper-eval','version':'1.0'}})
  if init.get('error'):raise RuntimeError('Manifest initialization failed.')
  self.rpc('notifications/initialized',{},notification=True)
 def rpc(self,method,params=None,notification=False):
  self.sequence+=1
  body={'jsonrpc':'2.0','method':method,'params':params or {}}
  if not notification:body['id']=self.sequence
  headers={'Authorization':'Bearer '+self.token,'Content-Type':'application/json','Accept':'application/json, text/event-stream','MCP-Protocol-Version':'2025-03-26'}
  if self.session:headers['Mcp-Session-Id']=self.session
  req=urllib.request.Request(URL,data=json.dumps(body).encode(),headers=headers)
  try:
   with urllib.request.urlopen(req,timeout=45) as r:
    self.session=r.headers.get('Mcp-Session-Id',self.session)
    raw=r.read().decode('utf-8')
  except urllib.error.HTTPError as e:raise RuntimeError('Manifest HTTP '+str(e.code)) from None
  if not raw.strip():return {}
  try:return json.loads(raw)
  except json.JSONDecodeError:
   for line in raw.splitlines():
    if line.startswith('data:'):
     try:
      data=json.loads(line[5:].strip())
      if data.get('id')==body.get('id'):return data
     except json.JSONDecodeError:pass
   raise RuntimeError('Manifest returned an unsupported event stream.')
 def tools(self):return self.rpc('tools/list').get('result',{}).get('tools',[])
 def call(self,name,arguments):
  response=self.rpc('tools/call',{'name':name,'arguments':arguments})
  if response.get('error'):raise RuntimeError('Manifest tool call failed.')
  return response.get('result',{})

if __name__=='__main__':
 try:
  tools=Manifest().tools()
  # Tool definitions contain schemas, not OAuth credentials.
  (Path(__file__).parent/'manifest_tool_definitions.json').write_text(json.dumps(tools,indent=2),encoding='utf-8')
  print(json.dumps([{'name':t['name'],'description':t.get('description','')[:300]} for t in tools],indent=2))
 except Exception as error:raise SystemExit(str(error))
