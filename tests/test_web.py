import http.client,json,threading,unittest
from patchproof.web import Server
class WebTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.server=Server(0);cls.thread=threading.Thread(target=cls.server.serve_forever,daemon=True);cls.thread.start()
    @classmethod
    def tearDownClass(cls):
        cls.server.shutdown();cls.server.server_close();cls.thread.join()
    def get(self,path,headers=None):
        c=http.client.HTTPConnection("127.0.0.1",self.server.server_port,timeout=10)
        try:
            c.request("GET",path,headers=headers or {});r=c.getresponse();return r.status,r.read()
        finally:c.close()
    def test_html(self):
        code,body=self.get("/");self.assertEqual(code,200);self.assertIn(b"PatchProof",body)
    def test_scenarios(self):
        code,body=self.get("/api/scenarios");self.assertEqual(code,200);self.assertEqual(len(json.loads(body)["scenarios"]),14)
    def test_real_run(self):
        code,body=self.get("/api/case?id=garden-offset");self.assertEqual(code,200);r=json.loads(body);self.assertEqual(r["conservative"]["detected"],2)
    def test_reject_unknown(self):
        self.assertEqual(self.get("/api/case?id=..%2Foutside")[0],400)
    def test_reject_cross_origin(self):
        self.assertEqual(self.get("/api/scenarios",{"Origin":"https://outside.example"})[0],403)
    def test_reject_cross_site_navigation(self):
        self.assertEqual(self.get("/api/case?id=garden-offset",{"Sec-Fetch-Site":"cross-site"})[0],403)
    def test_reject_host(self):
        self.assertEqual(self.get("/api/scenarios",{"Host":"outside.example"})[0],403)
