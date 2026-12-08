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
