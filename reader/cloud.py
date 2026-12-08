"""Free sandbox deployment. No production credentials or patient uploads."""
import os, secrets, time, hashlib, threading
from urllib.parse import urlencode,parse_qs
import bridge as b
from starlette.applications import Starlette
from starlette.responses import HTMLResponse,JSONResponse,RedirectResponse
from starlette.routing import Route,Mount
from starlette.concurrency import run_in_threadpool
from contextlib import asynccontextmanager
from mcp.server.fastmcp import FastMCP
from mcp.types import ToolAnnotations
from mcp.server.transport_security import TransportSecuritySettings

if b.mode!='sandbox':raise RuntimeError('Sandbox only')
env=os.environ
origin=env.get('RENDER_EXTERNAL_URL','http://127.0.0.1:8000').rstrip('/')
domain=b.urlsplit(origin).netloc
ready=all(env.get(k) for k in ['VA_CLIENT_ID','VA_CLIENT_SECRET','VA_KEY']) and len(env.get('SETUP_SECRET',''))>=32
configured=ready and all(env.get(k) for k in ['OIDC_ISSUER','MCP_URL','OWNER_SUB','JWKS_URL','CHAT_CLIENT_ID'])
private=b.server(True).streamable_http_app() if configured else None
demo=FastMCP('Synthetic records demo',stateless_http=True,json_response=True,streamable_http_path='/mcp',transport_security=TransportSecuritySettings(enable_dns_rebinding_protection=True,allowed_hosts=[domain,'127.0.0.1:*','localhost:*'],allowed_origins=['https://chatgpt.com',origin]))
sample=[dict(id='example-1',category='MedicationRequest',text='Synthetic example only. Example medicine A, expired.'),dict(id='example-2',category='Observation',text='Synthetic example only. Example measurement B.')]
ro=ToolAnnotations(readOnlyHint=True,destructiveHint=False,openWorldHint=False)
@demo.tool(annotations=ro)
def inventory():
    """Count fictional examples only."""
    return dict(synthetic=True,count=len(sample))
@demo.tool(annotations=ro)
def search(query:str):
    """Search fictional examples only. Do not enter private data."""
    return [r for r in sample if query.lower() in r['text'].lower()]
@demo.tool(annotations=ro)
def medications():
    """Return a fictional prescription."""
    return sample[:1]
@demo.tool(annotations=ro)
def record(id:str):
    """Return the requested fictional example."""
    return [r for r in sample if r['id']==id]
demoapp=demo.streamable_http_app()
pending={};lock=threading.Lock()
def page(body,status=200,referrer='no-referrer'):
    return HTMLResponse('<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>Record reader</title><style>body{max-width:650px;margin:8vh auto;padding:20px;font:18px/1.6 system-ui;color:#123041}h1{line-height:1.2}small{color:#08675e}code{overflow-wrap:anywhere}button,input{padding:10px}</style><main>'+body+'</main></html>',status_code=status,headers={'Cache-Control':'no-store','Referrer-Policy':referrer,'Content-Security-Policy':"default-src 'none'; style-src 'unsafe-inline'; form-action 'self' https://sandbox-api.va.gov; frame-ancestors 'none'"})
async def home(req):
    return page('<small>READ ONLY &nbsp; / &nbsp; SANDBOX</small><h1>VA record reader</h1><p>This test service contains fictional examples only. Do not submit personal information or production credentials.</p><h2>Try the public MCP demo</h2><code>'+origin+'/demo/mcp</code><p>Ask for the example medication or search for “measurement”.</p><h2>Private sandbox</h2><p>'+('Configured. Owner authentication required.' if configured else ('VA test sign-in is ready. Private MCP still needs OAuth.' if ready else 'Waiting for sandbox settings.'))+'</p><p>VA application callback</p><code>'+origin+'/callback</code><p>Authenticated MCP endpoint</p><code>'+origin+'/mcp</code><p><a href="/setup">Owner setup</a> · <a href="https://developer.va.gov/explore/api/patient-health">VA developer portal</a></p>')
async def health(req):return JSONResponse(dict(status='ok',mode='sandbox',demo='synthetic',va_setup_ready=ready,private_configured=configured))
async def setup(req):
    if not ready:return page('<h1>Setup locked</h1><p>Add sandbox and OAuth settings in the hosting dashboard first.</p>',503)
    if req.method=='GET':return page('<h1>Connect a VA test patient</h1><form method="post"><label>Setup secret <input name="secret" type="password" required></label><button>Authorize sandbox</button></form>',referrer='same-origin')
    if req.headers.get('origin')!=origin:
        return page('<h1>Reopen the setup page</h1><p>The browser did not send the expected site address. Open the setup page directly in Chrome or Safari and reload before continuing.</p>',403)
    secret=parse_qs((await req.body()).decode()).get('secret',[''])[0].strip()
    if not secrets.compare_digest(secret.encode(),env['SETUP_SECRET'].encode()):
        return page('<h1>Setup secret did not match</h1><p>Copy the value of SETUP_SECRET from this service in Render. Keep it private. The VA client secret is a different credential.</p>',403)
    state=secrets.token_urlsafe(32);cookie=secrets.token_urlsafe(32);v=secrets.token_urlsafe(64)
    pending.clear();pending[state]=(cookie,v,time.time()+600)
    scope='openid profile offline_access launch/patient '+' '.join('patient/'+s+'.read' for s in b.types+['Binary','Patient','Medication'])
    url=b.auth+'authorization?'+urlencode(dict(client_id=env['VA_CLIENT_ID'],redirect_uri=origin+'/callback',response_type='code',scope=scope,state=state,code_challenge_method='S256',code_challenge=b.b64(hashlib.sha256(v.encode()).digest())))
    from html import escape
    r=page('<h1>Continue to VA</h1><p>Use only a fictional VA test account.</p><a rel="noreferrer" href="'+escape(url)+'">Continue to sandbox sign-in</a>');r.set_cookie('__Host-bind',cookie,secure=True,httponly=True,samesite='lax',max_age=600);return r
async def callback(req):
    state=req.query_params.get('state','');p=pending.get(state)
    if not ready or not p or time.time()>p[2] or not secrets.compare_digest(req.cookies.get('__Host-bind',''),p[0]) or not req.query_params.get('code'):return page('Invalid or expired test authorization.',400)
    pending.pop(state)
    def exchange():
        with lock:
            b.token(dict(grant_type='authorization_code',code=req.query_params['code'],redirect_uri=origin+'/callback',code_verifier=p[1]))
            return b.sync()
    try:s=await run_in_threadpool(exchange)
    except Exception:return page('Sandbox authorization or sync failed. Check configuration.',502)
    return page('Test authorization received. Categories successfully synced: '+str(sum(x['state']=='ok' for x in s.values()))+' of '+str(len(s))+'. '+', '.join(k+' '+v['state'] for k,v in s.items()))
async def locked(req):return JSONResponse({'error':'private endpoint not configured'},503)
@asynccontextmanager
async def life(app):
    async with demoapp.router.lifespan_context(demoapp):
        if private:
            async with private.router.lifespan_context(private):yield
        else:yield
app=Starlette(routes=[Route('/',home),Route('/health',health),Route('/setup',setup,methods=['GET','POST']),Route('/callback',callback),Mount('/demo',app=demoapp),Mount('/',app=private) if private else Route('/mcp',locked,methods=['GET','POST'])],lifespan=life)
