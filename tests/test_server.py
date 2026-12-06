import unittest, tempfile, threading, json, urllib.request, urllib.error, http.cookiejar, sys, csv, io
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
import server

class FlowTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.temp=tempfile.TemporaryDirectory();server.DB=Path(cls.temp.name)/'test.sqlite3';server.init()
        server.Handler.log_message=lambda *args:None
        cls.http=server.ThreadingHTTPServer(('127.0.0.1',0),server.Handler)
        cls.base=f'http://127.0.0.1:{cls.http.server_port}/api/'
        threading.Thread(target=cls.http.serve_forever,daemon=True).start()
    @classmethod
    def tearDownClass(cls):cls.http.shutdown();cls.http.server_close();cls.temp.cleanup()
    def setUp(self):
        with server.connect() as db:
            db.execute('DELETE FROM movements');db.execute('DELETE FROM prescription_items');db.execute('DELETE FROM prescriptions');db.execute('DELETE FROM patients WHERE id>3');db.execute('UPDATE lots SET stock=10 WHERE id=1');db.execute('UPDATE lots SET stock=18 WHERE id=2')
        self.admin=self.client('admin');self.dispatch=self.client('despacho');self.doctor=self.client('medico')
    def client(self,name):
        client=urllib.request.build_opener(urllib.request.HTTPCookieProcessor(http.cookiejar.CookieJar()))
        self.request(client,'login',{'username':name,'password':'demo2026'});return client
    def request(self,client,path,data=None):
        req=urllib.request.Request(self.base+path,data=json.dumps(data).encode() if data is not None else None,headers={'Content-Type':'application/json'})
        try:
            with client.open(req) as r:return r.status,json.loads(r.read())
        except urllib.error.HTTPError as e:
            with e:return e.code,json.loads(e.read())
    def stock(self):
        with server.connect() as db:return db.execute('SELECT stock FROM lots WHERE id=1').fetchone()[0]
    def payload(self,**kw):return dict(lot_id=1,patient_id=1,quantity=2,request_id='test-unique-001',**kw)
    def test_receive_dispatch_history(self):
        self.assertEqual(self.request(self.admin,'receive',{'lot_id':1,'quantity':5,'request_id':'receive-0001'})[0],200)
        self.assertEqual(self.request(self.dispatch,'dispatch',self.payload())[0],200);self.assertEqual(self.stock(),13)
        state=self.request(self.admin,'state')[1];self.assertEqual(state['movements'][0]['patient'],'Lucía Mendoza');self.assertEqual(state['movements'][0]['responsible'],'Daniel · Almacén')
    def test_insufficient_no_movement(self):
        p=self.payload();p['quantity']=11;self.assertEqual(self.request(self.dispatch,'dispatch',p)[0],400);self.assertEqual(self.stock(),10)
        self.assertEqual(self.request(self.admin,'state')[1]['movements'],[])
    def test_expired_lot(self):
        p=self.payload();p['lot_id']=6;self.assertEqual(self.request(self.dispatch,'dispatch',p)[0],400)
    def test_receive_permission_enforced(self):self.assertEqual(self.request(self.dispatch,'receive',self.payload())[0],403)
    def test_retry_does_not_duplicate(self):
        p=self.payload();self.request(self.dispatch,'dispatch',p);status,body=self.request(self.dispatch,'dispatch',p);self.assertEqual(status,200);self.assertTrue(body['duplicate']);self.assertEqual(self.stock(),8)
    def test_request_id_cannot_be_reused_for_other_payload(self):
        p=self.payload();self.request(self.dispatch,'dispatch',p);p['quantity']=3;self.assertEqual(self.request(self.dispatch,'dispatch',p)[0],400);self.assertEqual(self.stock(),8)
    def test_concurrent_last_units(self):
        clients=[self.client('despacho'),self.client('despacho')]
        def run(i):
            p=self.payload();p.update(quantity=10,request_id=f'concurrent-{i}');return self.request(clients[i],'dispatch',p)[0]
        with ThreadPoolExecutor(2) as pool:results=list(pool.map(run,range(2)))
        self.assertEqual(sorted(results),[200,400]);self.assertEqual(self.stock(),0)
    def test_invalid_quantities(self):
        for n in [0,-1,1.5,True,'2']:
            p=self.payload();p['quantity']=n;self.assertEqual(self.request(self.dispatch,'dispatch',p)[0],400)
        self.assertEqual(self.stock(),10)
    def test_authentication(self):self.assertEqual(self.request(urllib.request.build_opener(),'state')[0],401)
    def test_daily_monthly_csv_and_site_filter(self):
        self.request(self.dispatch,'dispatch',self.payload())
        period=server.datetime.now(server.timezone.utc).date().isoformat()
        for value in [period,period[:7]]:
            with self.admin.open(self.base+f'report?site=1&period={value}') as r:rows=list(csv.reader(io.StringIO(r.read().decode('utf-8-sig'))))
            self.assertEqual(len(rows),2);self.assertEqual(rows[1][4],'2')
        with self.admin.open(self.base+f'report?site=2&period={period}') as r:rows=list(csv.reader(io.StringIO(r.read().decode('utf-8-sig'))))
        self.assertEqual(len(rows),1)

    def recipe(self,**kw):
        payload={'patient_id':1,'site_id':1,'request_id':'recipe-test-001','notes':'Prueba ficticia','items':[{'lot_id':1,'quantity':2,'instructions':'Indicación ficticia A'},{'lot_id':2,'quantity':1,'instructions':'Indicación ficticia B'}]}
        payload.update(kw);return payload
    def test_register_patient_and_reject_normalized_duplicate(self):
        status,result=self.request(self.dispatch,'patients',{'name':'Paciente Ficticio','document':'demo-004'})
        self.assertEqual(status,201)
        self.assertEqual(self.request(self.admin,'patients',{'name':'Duplicado','document':'DEMO 004'})[0],400)
        state=self.request(self.admin,'state')[1];self.assertTrue(any(p['document']=='DEMO004' for p in state['patients']))
    def test_recipe_pending_then_complete_delivery(self):
        status,result=self.request(self.doctor,'prescriptions',self.recipe());self.assertEqual(status,200);self.assertEqual(self.stock(),10)
        state=self.request(self.dispatch,'state')[1];self.assertEqual(state['prescriptions'][0]['status'],'pending');self.assertEqual(len(state['prescriptions'][0]['items']),2)
        self.assertEqual(self.request(self.dispatch,'prescriptions/dispatch',{'prescription_id':result['id']})[0],200)
        self.assertEqual(self.stock(),8)
        state=self.request(self.admin,'state')[1];self.assertEqual(state['prescriptions'][0]['status'],'delivered');self.assertEqual(len(state['movements']),2)
        self.assertTrue(all(m['prescription_id']==result['id'] and m['patient_id']==1 for m in state['movements']))
    def test_recipe_retry_and_delivery_retry(self):
        first=self.request(self.doctor,'prescriptions',self.recipe())[1]
        second=self.request(self.doctor,'prescriptions',self.recipe())[1];self.assertEqual(first['id'],second['id'])
        for _ in range(2):self.assertEqual(self.request(self.dispatch,'prescriptions/dispatch',{'prescription_id':first['id']})[0],200)
        self.assertEqual(self.stock(),8);self.assertEqual(len(self.request(self.admin,'state')[1]['movements']),2)
    def test_recipe_delivery_atomic_when_one_item_unavailable(self):
        payload=self.recipe();payload['items'][1]['quantity']=999
        result=self.request(self.doctor,'prescriptions',payload)[1]
        self.assertEqual(self.request(self.dispatch,'prescriptions/dispatch',{'prescription_id':result['id']})[0],400)
        self.assertEqual(self.stock(),10)
        state=self.request(self.admin,'state')[1];self.assertEqual(state['movements'],[]);self.assertEqual(state['prescriptions'][0]['status'],'pending')
    def test_only_doctor_can_prescribe_and_cannot_dispatch(self):
        for client in [self.admin,self.dispatch]:self.assertEqual(self.request(client,'prescriptions',self.recipe())[0],403)
        self.assertEqual(self.request(self.doctor,'dispatch',self.payload())[0],403)
        result=self.request(self.doctor,'prescriptions',self.recipe())[1]
        self.assertEqual(self.request(self.doctor,'prescriptions/dispatch',{'prescription_id':result['id']})[0],403)
    def test_recipe_rejects_duplicate_lot_and_cross_site(self):
        for lot_id in [1,5]:
            payload=self.recipe();payload['items'][1]['lot_id']=lot_id
            self.assertEqual(self.request(self.doctor,'prescriptions',payload)[0],400)
        self.assertEqual(self.request(self.admin,'state')[1]['prescriptions'],[])
    def test_concurrent_recipe_delivery_once(self):
        result=self.request(self.doctor,'prescriptions',self.recipe())[1]
        clients=[self.client('despacho'),self.client('despacho')]
        with ThreadPoolExecutor(2) as pool:
            results=list(pool.map(lambda i:self.request(clients[i],'prescriptions/dispatch',{'prescription_id':result['id']})[0],range(2)))
        self.assertEqual(results,[200,200]);self.assertEqual(self.stock(),8)
        self.assertEqual(len(self.request(self.admin,'state')[1]['movements']),2)
    def test_recipe_expired_at_delivery(self):
        payload=self.recipe();payload['items'][1]['lot_id']=6
        result=self.request(self.doctor,'prescriptions',payload)[1]
        self.assertEqual(self.request(self.dispatch,'prescriptions/dispatch',{'prescription_id':result['id']})[0],400);self.assertEqual(self.stock(),10)

if __name__=='__main__':unittest.main()
