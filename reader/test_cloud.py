import os,unittest
os.environ.pop('SETUP_SECRET',None)
os.environ['VA_ENV']='sandbox'
os.environ['RENDER_EXTERNAL_URL']='https://example.org'
from starlette.testclient import TestClient
from cloud import app
class Cloud(unittest.TestCase):
 def test_public(self):
    with TestClient(app,base_url='https://example.org') as c:
        self.assertEqual(c.get('/health').json()['mode'],'sandbox')
        self.assertEqual(c.post('/mcp').status_code,503)
        self.assertEqual(c.get('/callback?code=fake').status_code,400)
        self.assertEqual(c.get('/setup').status_code,503)
        r=c.post('/demo/mcp',headers={'Accept':'application/json, text/event-stream'},json=dict(jsonrpc='2.0',id=1,method='tools/call',params=dict(name='medications',arguments={})))
        self.assertIn('Synthetic example',r.text)

 def test_setup_without_private_mcp(self):
    from unittest.mock import patch
    import cloud
    from importlib import reload
    reload(cloud)
    with patch.object(cloud,'ready',True),patch.dict(os.environ,SETUP_SECRET='x'*48,VA_CLIENT_ID='example'),TestClient(cloud.app,base_url='https://example.org') as c:
        self.assertEqual(c.post('/setup',data={'secret':'wrong'},headers={'Origin':'https://example.org'}).status_code,403)
        self.assertEqual(c.get('/setup').headers['referrer-policy'],'same-origin')
        self.assertIn('Reopen the setup page',c.post('/setup',data={'secret':'x'*48},headers={'Origin':'null'}).text)
        self.assertIn('Setup secret did not match',c.post('/setup',data={'secret':'wrong'},headers={'Origin':'https://example.org'}).text)
        r=c.post('/setup',data={'secret':' '+('x'*48)+' '},headers={'Origin':'https://example.org'})
        self.assertIn('code_challenge_method=S256',r.text)
        self.assertEqual(c.post('/mcp').status_code,503)
        self.assertEqual(c.get('/callback?state=wrong&code=x').status_code,400)
