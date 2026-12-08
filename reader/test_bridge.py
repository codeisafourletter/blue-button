import os,tempfile,unittest,asyncio,time
from unittest.mock import patch,Mock
from pathlib import Path
tmp=tempfile.TemporaryDirectory()
os.environ.update(VA_DIR=tmp.name,VA_ENV='sandbox',VA_CLIENT_ID='test',VA_CLIENT_SECRET='fake',OIDC_ISSUER='https://issuer.example/',MCP_URL='https://reader.example/mcp',OWNER_SUB='owner',JWKS_URL='https://issuer.example/keys',CHAT_CLIENT_ID='reader')
os.environ.pop('VA_KEY',None)
import bridge as b
b.init()
class Tests(unittest.TestCase):
 def setUp(self):
    b.save(bound='p',grant=dict(patient='p',access='expired',refresh='sensitive-token',until=0),archives={},live={},status={})
 def test_encrypted(self):
    self.assertNotIn(b'sensitive-token',(b.root/'sandbox.db').read_bytes())
    self.assertEqual(b.read('grant')['patient'],'p')
 def test_origin(self):
    for x in ['https://evil.example/',b.base+'../outside',b.base+'%2e%2e/test','//evil.example/a']:
        with self.assertRaises(ValueError):b.safe(x)
 def test_archive(self):
    p=b.root/'test.txt';p.write_text('example 000-00-0000')
    b.ingest(str(p));r=b.record(b.search('example')[0]['id'])
    self.assertNotIn('000-00',r['text'])
 def test_refresh_pagination(self):
    def page(i):
        return Mock(json=lambda:dict(resourceType='Bundle',entry=[dict(resource=dict(resourceType='Observation',id=str(i),subject=dict(reference='Patient/p')))],link=[dict(relation='next',url=b.base+'Observation?page=2')] if i==1 else []),status_code=200)
    with patch.object(b.httpx,'post',return_value=Mock(json=lambda:dict(access_token='new',refresh_token='rotated',expires_in=300))),patch.object(b.httpx,'get',side_effect=[page(1),page(2)]):
        self.assertEqual(len(b.fetch('Observation','p')[0]),2)
        self.assertEqual(b.read('grant')['refresh'],'rotated')
 def test_wrong_patient(self):
    with patch.object(b,'get',return_value=dict(resourceType='Bundle',entry=[dict(resource=dict(resourceType='Condition',id='1',subject=dict(reference='Patient/q')))])):
        with self.assertRaises(ValueError):b.fetch('Condition','p')
 def test_stale(self):
    b.save(live={'Condition':[['Condition','1','old']]})
    with patch.object(b,'fetch',side_effect=ValueError()):
        self.assertIn('failed',b.sync()['Condition']['state']);self.assertTrue(b.search('old'))
 def test_attachment(self):
    self.assertEqual(b.attachment(dict(data='bm90ZQ==',contentType='text/plain')),'note')
 def test_mcp(self):
    from starlette.testclient import TestClient
    import jwt
    from cryptography.hazmat.primitives.asymmetric import rsa
    key=rsa.generate_private_key(public_exponent=65537,key_size=2048)
    app=b.server(True).streamable_http_app()
    with TestClient(app,base_url='https://reader.example') as c,patch.object(jwt.PyJWKClient,'get_signing_key_from_jwt',return_value=Mock(key=key.public_key())):
        def call(**over):
            d=dict(iss=b.env['OIDC_ISSUER'],aud=b.env['MCP_URL'],sub='owner',azp='reader',scope='records.read',iat=int(time.time()),exp=int(time.time())+120);d.update(over)
            return c.post('/mcp',headers={'Authorization':'Bearer '+jwt.encode(d,key,algorithm='RS256'),'Accept':'application/json, text/event-stream'},json=dict(jsonrpc='2.0',id=1,method='tools/list',params={}))
        self.assertEqual(c.post('/mcp').status_code,401)
        self.assertEqual(c.get('/.well-known/oauth-protected-resource/mcp').status_code,200)
        for bad in [dict(sub='other'),dict(aud='wrong'),dict(scope=''),dict(exp=1),dict(azp='wrong')]:self.assertEqual(call(**bad).status_code,401)
        self.assertEqual(len(call().json()['result']['tools']),4)
if __name__=='__main__':unittest.main()
