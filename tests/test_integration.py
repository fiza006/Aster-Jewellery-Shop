"""Run only against a new, disposable MySQL jewellery_shop_test database."""
import os
from pathlib import Path
import re
import unittest
import mysql.connector
from app import create_app

HOST=os.environ.get("TEST_MYSQL_HOST","127.0.0.1")
PORT=int(os.environ.get("TEST_MYSQL_PORT","3306"))
USER=os.environ.get("TEST_MYSQL_USER","root")
PASSWORD=os.environ.get("TEST_MYSQL_PASSWORD","")
SQL=Path(__file__).resolve().parents[1]/"sql"
NAME="jewellery_shop_test"
CFG=dict(host=HOST,port=PORT,user=USER,password=PASSWORD,database=NAME)

class ShopIntegration(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        with mysql.connector.connect(host=HOST,port=PORT,user=USER,password=PASSWORD,autocommit=True) as conn:
            with conn.cursor() as sql:
                sql.execute("SELECT schema_name FROM information_schema.schemata WHERE schema_name=%s",(NAME,))
                if sql.fetchall():
                    raise RuntimeError(f"{NAME} already exists. Refusing to reuse or delete it.")
                for name in ["setup.sql","demo-data.sql"]:
                    script=(SQL/name).read_text(encoding="utf-8").replace("jewellery_shop",NAME)
                    sql.execute(script)
                    while True:
                        if sql.with_rows:
                            sql.fetchall()
                        if not sql.nextset():
                            break
        cls.app=create_app({"TESTING":True,"SECRET_KEY":"temporary-tested-key","MYSQL":CFG})

    def setUp(self):
        self.client=self.app.test_client()

    def post(self, path, payload, csrf_from=None, follow=True):
        page=self.client.get(csrf_from or path)
        token=re.search(rb'name="_csrf" value="([^"]+)"',page.data).group(1).decode()
        return self.client.post(path,data={"_csrf":token,**payload},follow_redirects=follow)

    def query(self, sql, params=()):
        with mysql.connector.connect(**CFG) as db:
            with db.cursor() as cur:
                cur.execute(sql,params)
                return cur.fetchall()

    def test_01_unauthenticated_and_csrf(self):
        self.assertEqual(self.client.get("/jewellery").status_code,302)
        self.assertEqual(self.client.post("/login",data={}).status_code,400)
        self.assertIn(b"Create administrator",self.client.get("/login").data)

    def test_02_demo_workflow_and_transaction(self):
        account={"username":"classdemo","password":"F1ctionalOnly!","confirm":"F1ctionalOnly!"}
        self.assertIn(b"Overview",self.post("/login",account).data)
        self.assertIn(b"Aster Ring",self.client.get("/jewellery?q=aster").data)
        item={"sku":"DEMO-101","name":"Demo Silver Ring","category":"Ring","metal":"Silver 925",
              "weight_grams":"2.500","price_pkr":"12500","stock":"5"}
        self.assertIn(b"Jewellery saved",self.post("/jewellery/new",item).data)
        self.assertIn(b"already exists",self.post("/jewellery/new",item).data)
        self.assertIn(b"No matching records",self.client.get("/jewellery?q=%27+OR+1%3D1").data)
        self.assertIn(b"Customer saved",self.post("/customers/new",{"name":"Class Demo","phone":"0300-555-0198","email":""}).data)
        iid=self.query("SELECT id FROM jewellery WHERE sku='DEMO-101'")[0][0]
        other=self.query("SELECT id FROM jewellery WHERE sku='RNG-101'")[0][0]
        cid=self.query("SELECT id FROM customers WHERE name='Class Demo'")[0][0]
        bad=self.post("/orders/new",{"customer_id":cid,"item_id":[other,iid],"quantity":[1,6]})
        self.assertIn(b"Not enough stock",bad.data)
        self.assertEqual(self.query("SELECT stock FROM jewellery WHERE id IN (%s,%s) ORDER BY id",(other,iid)),[(8,),(5,)])
        self.assertEqual(self.query("SELECT COUNT(*) FROM shop_orders"),[(0,)])
        placed=self.post("/orders/new",{"customer_id":cid,"item_id":[iid,iid],"quantity":[1,1]})
        self.assertIn(b"Order saved",placed.data)
        self.assertIn(b"PKR 25,000.00",placed.data)
        self.assertEqual(self.query("SELECT stock FROM jewellery WHERE id=%s",(iid,)),[(3,)])
        oid=self.query("SELECT id FROM shop_orders")[0][0]
        self.assertIn(b"Jewellery saved",self.post(f"/jewellery/{iid}/edit",{**item,"price_pkr":"15000","stock":"3"}).data)
        self.assertIn(b"PKR 25,000.00",self.client.get(f"/orders/{oid}").data)
        self.assertIn(b"stock restored",self.post(f"/orders/{oid}/cancel",{},f"/orders/{oid}").data)
        self.post(f"/orders/{oid}/cancel",{},f"/orders/{oid}")
        self.assertEqual(self.query("SELECT stock FROM jewellery WHERE id=%s",(iid,)),[(5,)])
        self.assertEqual(self.query("SELECT status FROM shop_orders WHERE id=%s",(oid,)),[("Cancelled",)])
        self.post("/logout",{},"/")
        self.assertEqual(self.client.get("/orders").status_code,302)
        self.assertIn(b"incorrect",self.post("/login",{"username":"classdemo","password":"WrongPassword!"}).data)
        self.assertIn(b"Cancelled",self.post("/login",account).data)
        self.assertEqual(self.client.get("/orders/99999999").status_code,404)

if __name__=="__main__":
    unittest.main(verbosity=2)
