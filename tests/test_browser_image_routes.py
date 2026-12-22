import unittest
from unittest.mock import patch
from test_nexora import app,TestClient,AUTH,HEAD
from nexora import image_intent,cloud_image,image_studio
class BrowserImageRoutes(unittest.TestCase):
    def test_rejects_non_owner_provider(self):
        with TestClient(app) as c:
            r=c.post('/api/browser-image',auth=AUTH,headers=HEAD,json={'question':'tree','provider':'cloudflare','confirmed':True})
            self.assertEqual(r.status_code,422)
    def test_no_unconfirmed_or_changed_provider(self):
        with TestClient(app) as c, patch.object(image_intent,'provider_status',return_value={'available':True,'provider':'cloudflare'}),patch.object(image_studio,'start') as start:
            for confirmed,code in [(False,400),(True,409)]:
                r=c.post('/api/browser-image',auth=AUTH,headers=HEAD,json={'question':'tree','provider':'independent','confirmed':confirmed})
                self.assertEqual(r.status_code,code)
            start.assert_not_called()
    def test_independent_engine_explicit(self):
        with TestClient(app) as c, patch.object(image_intent,'provider_status',return_value={'available':True,'provider':'independent'}),patch.object(cloud_image,'provider',return_value='independent'),patch('main.start_cloud_image',return_value={'id':'mock'}) as start:
            r=c.post('/api/browser-image',auth=AUTH,headers=HEAD,json={'question':'tree','provider':'independent','confirmed':True})
            self.assertEqual(r.status_code,200,r.text)
            self.assertTrue(start.call_args.args[0].confirm_cloud)
