import json, sqlite3, os, secrets, hashlib, csv, io, re
from pathlib import Path
from contextlib import contextmanager
from datetime import datetime, date, timezone
from http.server import ThreadingHTTPServer, SimpleHTTPRequestHandler

ROOT = Path(__file__).parent
DB = Path(os.environ.get('INSUMOS_DB', ROOT / 'data' / 'insumos.sqlite3'))
SESSIONS = {}

@contextmanager
def connect():
    db = sqlite3.connect(DB, timeout=15)
    db.row_factory = sqlite3.Row
    db.execute('PRAGMA foreign_keys=ON')
    try:
        with db:
            yield db
    finally:
        db.close()

def init():
    DB.parent.mkdir(parents=True, exist_ok=True)
    with connect() as db:
        db.executescript('''
        CREATE TABLE IF NOT EXISTS sites(id INTEGER PRIMARY KEY,name TEXT NOT NULL);
        CREATE TABLE IF NOT EXISTS users(id INTEGER PRIMARY KEY,username TEXT UNIQUE,password TEXT,role TEXT,name TEXT);
        CREATE TABLE IF NOT EXISTS patients(id INTEGER PRIMARY KEY,name TEXT,document TEXT UNIQUE);
        CREATE TABLE IF NOT EXISTS lots(id INTEGER PRIMARY KEY,site_id INTEGER REFERENCES sites(id),product TEXT,unit TEXT,code TEXT,expires TEXT,stock INTEGER CHECK(stock>=0),minimum INTEGER);
        CREATE TABLE IF NOT EXISTS movements(id INTEGER PRIMARY KEY,site_id INTEGER REFERENCES sites(id),lot_id INTEGER REFERENCES lots(id),patient_id INTEGER REFERENCES patients(id),user_id INTEGER REFERENCES users(id),kind TEXT,quantity INTEGER,created TEXT,request_id TEXT UNIQUE);
        ''')
        db.executescript("""
        CREATE TABLE IF NOT EXISTS prescriptions(id INTEGER PRIMARY KEY,patient_id INTEGER NOT NULL REFERENCES patients(id),site_id INTEGER NOT NULL REFERENCES sites(id),user_id INTEGER NOT NULL REFERENCES users(id),created TEXT NOT NULL,notes TEXT NOT NULL,status TEXT NOT NULL DEFAULT 'pending',request_id TEXT UNIQUE NOT NULL,payload TEXT NOT NULL);
        CREATE TABLE IF NOT EXISTS prescription_items(id INTEGER PRIMARY KEY,prescription_id INTEGER NOT NULL REFERENCES prescriptions(id),lot_id INTEGER NOT NULL REFERENCES lots(id),product TEXT NOT NULL,quantity INTEGER NOT NULL CHECK(quantity>0),instructions TEXT NOT NULL);
        """)
        columns=[r['name'] for r in db.execute('PRAGMA table_info(movements)')]
        if 'prescription_id' not in columns:
            db.execute('ALTER TABLE movements ADD COLUMN prescription_id INTEGER REFERENCES prescriptions(id)')
        if not db.execute('SELECT 1 FROM users').fetchone():
            db.executemany('INSERT INTO sites VALUES (?,?)', [(1,'Sede Central'),(2,'Sede Norte')])
            for uid, username, role, name in [(1,'admin','admin','Andrea · Administración'),(2,'despacho','dispatcher','Daniel · Almacén')]:
                db.execute('INSERT INTO users VALUES (?,?,?,?,?)',(uid,username,hashlib.sha256(b'demo2026').hexdigest(),role,name))
            db.executemany('INSERT INTO patients VALUES (?,?,?)',[(1,'Lucía Mendoza','DEMO-001'),(2,'Carlos Rivas','DEMO-002'),(3,'Elena Torres','DEMO-003')])
            db.executemany('INSERT INTO lots VALUES (?,?,?,?,?,?,?,?)',[(1,1,'Guantes de examen · talla M','unidad','GUA-2601','2028-06-30',240,50),(2,1,'Solución fisiológica 0,9% · 500 ml','frasco','SOL-2608','2027-08-31',18,20),(3,1,'Gasas estériles · 10 × 10 cm','sobre','GAS-2610','2028-10-31',96,30),(4,1,'Jeringa desechable · 5 ml','unidad','JER-2604','2028-04-30',150,40),(5,2,'Guantes de examen · talla M','unidad','GUA-N01','2028-06-30',80,30),(6,1,'Material de demostración vencido','unidad','VENC-001','2020-01-01',5,5)])

        db.executemany('INSERT OR IGNORE INTO lots VALUES (?,?,?,?,?,?,?,?)',[(7,1,'Medicamento de demostración A · tabletas','tableta','MED-A01','2028-06-30',60,15),(8,1,'Medicamento de demostración B · jarabe','frasco','MED-B01','2028-06-30',24,5)])
        db.execute('INSERT OR IGNORE INTO users(username,password,role,name) VALUES (?,?,?,?)',('medico',hashlib.sha256(b'demo2026').hexdigest(),'doctor','María · Médico (demo)'))


def document_key(value):
    if not isinstance(value,str): raise ValueError('Cédula o documento inválido.')
    value=re.sub(r'[\s.\-]', '', value).upper()
    if not 3<=len(value)<=40 or not value.isalnum():raise ValueError('Introduce un documento de 3 a 40 letras o números.')
    return value


def request_key(data):
    key=data.get('request_id','')
    if not isinstance(key,str) or not 8<=len(key)<=100:raise ValueError('Identificador de operación inválido.')
    return key

class Handler(SimpleHTTPRequestHandler):
    def __init__(self,*a,**kw): super().__init__(*a,directory=str(ROOT/'web'),**kw)
    def reply(self,status,data):
        body=json.dumps(data,ensure_ascii=False).encode()
        self.send_response(status); self.send_header('Content-Type','application/json; charset=utf-8'); self.send_header('Cache-Control','no-store'); self.end_headers(); self.wfile.write(body)
    def user(self):
        token=self.headers.get('Cookie','').split('session=')[-1].split(';')[0]
        uid=SESSIONS.get(token)
        if not uid: raise PermissionError('Inicia sesión para continuar.')
        with connect() as db: return dict(db.execute('SELECT id,name,role FROM users WHERE id=?',(uid,)).fetchone())
    def do_GET(self):
        if not self.path.startswith('/api/'): return super().do_GET()
        try:
            user=self.user()
            if self.path=='/api/state':
                with connect() as db:
                    data={'user':user}
                    for table in ['sites','lots','patients']:
                        data[table]=[dict(r) for r in db.execute('SELECT * FROM '+table)]
                    data['prescriptions']=[dict(r) for r in db.execute('SELECT r.*,u.name prescriber FROM prescriptions r JOIN users u ON u.id=r.user_id ORDER BY r.id DESC')]
                    for prescription in data['prescriptions']:
                        prescription.pop('payload',None)
                        prescription['items']=[dict(r) for r in db.execute('SELECT i.*,l.unit,l.code,l.stock,l.expires FROM prescription_items i JOIN lots l ON l.id=i.lot_id WHERE i.prescription_id=?',(prescription['id'],))]
                    data['movements']=[dict(r) for r in db.execute('SELECT m.*,l.product,l.unit,l.code,p.name patient,u.name responsible FROM movements m JOIN lots l ON l.id=m.lot_id LEFT JOIN patients p ON p.id=m.patient_id JOIN users u ON u.id=m.user_id ORDER BY m.id DESC')]
                self.reply(200,data)
            elif self.path.startswith('/api/report?'):
                from urllib.parse import parse_qs,urlparse
                q=parse_qs(urlparse(self.path).query); site=int(q.get('site',['1'])[0]); period=q.get('period',[''])[0]
                if len(period) not in (7,10): raise ValueError('Selecciona un día o mes.')
                with connect() as db:
                    rows=db.execute('SELECT m.created,l.product,l.unit,l.code,m.quantity,p.name,u.name FROM movements m JOIN lots l ON l.id=m.lot_id JOIN patients p ON p.id=m.patient_id JOIN users u ON u.id=m.user_id WHERE m.kind=? AND m.site_id=? AND substr(m.created,1,?)=? ORDER BY m.id',('dispatch',site,len(period),period)).fetchall()
                stream=io.StringIO(); writer=csv.writer(stream); writer.writerow(['Fecha UTC','Producto','Unidad','Lote','Cantidad','Paciente ficticio','Responsable']); writer.writerows([tuple(r) for r in rows]); body=('\ufeff'+stream.getvalue()).encode()
                self.send_response(200);self.send_header('Content-Type','text/csv; charset=utf-8');self.send_header('Content-Disposition','attachment; filename="consumo-'+period+'.csv"');self.send_header('Cache-Control','no-store');self.end_headers();self.wfile.write(body)
            else:self.reply(404,{'error':'Ruta desconocida.'})
        except PermissionError as e:self.reply(401,{'error':str(e)})
        except (ValueError,KeyError) as e:self.reply(400,{'error':str(e)})
    def do_POST(self):
        try:
            data=json.loads(self.rfile.read(int(self.headers.get('Content-Length',0))))
            if self.path=='/api/login':
                with connect() as db: row=db.execute('SELECT id FROM users WHERE username=? AND password=?',(data.get('username'),hashlib.sha256(data.get('password','').encode()).hexdigest())).fetchone()
                if not row:raise PermissionError('Usuario o contraseña incorrectos.')
                token=secrets.token_hex(32);SESSIONS[token]=row['id']
                self.send_response(200);self.send_header('Set-Cookie',f'session={token}; HttpOnly; SameSite=Strict; Path=/');self.send_header('Content-Type','application/json');self.end_headers();self.wfile.write(b'{}');return
            user=self.user()
            if self.path=='/api/logout':
                token=self.headers.get('Cookie','').split('session=')[-1].split(';')[0];SESSIONS.pop(token,None);self.reply(200,{});return
            if self.path=='/api/patients':
                name=data.get('name','')
                if not isinstance(name,str) or not 2<=len(name.strip())<=120:raise ValueError('Introduce un nombre de 2 a 120 caracteres.')
                document=document_key(data.get('document'))
                with connect() as db:
                    db.execute('BEGIN IMMEDIATE')
                    for row in db.execute('SELECT id,document FROM patients'):
                        if document_key(row['document'])==document:raise ValueError('Ya existe un paciente con esa cédula o documento. Búscalo en Pacientes.')
                    cur=db.execute('INSERT INTO patients(name,document) VALUES (?,?)',(name.strip(),document))
                    patient_id=cur.lastrowid
                self.reply(201,{'ok':True,'id':patient_id});return
            if self.path=='/api/prescriptions':
                if user['role']!='doctor':self.reply(403,{'error':'Solo el médico puede registrar recetas.'});return
                req=request_key(data);items=data.get('items');notes=data.get('notes','')
                if not isinstance(notes,str) or len(notes)>2000:raise ValueError('Observaciones inválidas (máximo 2000 caracteres).')
                if not isinstance(items,list) or not 1<=len(items)<=30:raise ValueError('La receta debe tener entre 1 y 30 productos.')
                payload=json.dumps(data,sort_keys=True,ensure_ascii=False)
                with connect() as db:
                    db.execute('BEGIN IMMEDIATE')
                    old=db.execute('SELECT * FROM prescriptions WHERE request_id=?',(req,)).fetchone()
                    if old:
                        if old['payload']!=payload or old['user_id']!=user['id']:raise ValueError('El identificador pertenece a otra receta.')
                        result={'ok':True,'id':old['id'],'duplicate':True}
                    else:
                        if not db.execute('SELECT 1 FROM patients WHERE id=?',(data.get('patient_id'),)).fetchone():raise ValueError('Paciente inexistente.')
                        if not db.execute('SELECT 1 FROM sites WHERE id=?',(data.get('site_id'),)).fetchone():raise ValueError('Sede inexistente.')
                        seen=set();validated=[]
                        for item in items:
                            if not isinstance(item,dict):raise ValueError('Producto de receta inválido.')
                            quantity=item.get('quantity');instructions=item.get('instructions','')
                            if type(quantity) is not int or quantity<=0:raise ValueError('Cada cantidad debe ser un entero mayor que cero.')
                            if not isinstance(instructions,str) or not instructions.strip() or len(instructions)>1000:raise ValueError('Completa las indicaciones de cada producto (máximo 1000 caracteres).')
                            lot=db.execute('SELECT * FROM lots WHERE id=?',(item.get('lot_id'),)).fetchone()
                            if not lot or lot['site_id']!=data['site_id']:raise ValueError('Todos los productos deben pertenecer a la sede activa.')
                            if lot['id'] in seen:raise ValueError('No repitas un lote en la misma receta.')
                            seen.add(lot['id']);validated.append((lot,quantity,instructions.strip()))
                        cur=db.execute('INSERT INTO prescriptions(patient_id,site_id,user_id,created,notes,request_id,payload) VALUES (?,?,?,?,?,?,?)',(data['patient_id'],data['site_id'],user['id'],datetime.now(timezone.utc).isoformat(),notes.strip(),req,payload))
                        pid=cur.lastrowid
                        for lot,quantity,instructions in validated:
                            db.execute('INSERT INTO prescription_items(prescription_id,lot_id,product,quantity,instructions) VALUES (?,?,?,?,?)',(pid,lot['id'],lot['product'],quantity,instructions))
                        result={'ok':True,'id':pid}
                self.reply(200,result);return
            if self.path=='/api/prescriptions/dispatch':
                if user['role'] not in ('admin','dispatcher'):self.reply(403,{'error':'Solo almacén o administración pueden confirmar entregas.'});return
                with connect() as db:
                    db.execute('BEGIN IMMEDIATE')
                    prescription=db.execute('SELECT * FROM prescriptions WHERE id=?',(data.get('prescription_id'),)).fetchone()
                    if not prescription:raise ValueError('Receta inexistente.')
                    if prescription['status']=='delivered':
                        result={'ok':True,'duplicate':True}
                    else:
                        items=db.execute('SELECT i.*,l.stock,l.expires FROM prescription_items i JOIN lots l ON l.id=i.lot_id WHERE prescription_id=?',(prescription['id'],)).fetchall()
                        for item in items:
                            if item['expires']<date.today().isoformat():raise ValueError('Un lote está vencido. No se entregó ningún producto.')
                            if item['quantity']>item['stock']:raise ValueError('Existencia insuficiente para '+item['product']+'. No se entregó ningún producto.')
                        for item in items:
                            db.execute('UPDATE lots SET stock=stock-? WHERE id=?',(item['quantity'],item['lot_id']))
                            db.execute('INSERT INTO movements(site_id,lot_id,patient_id,user_id,kind,quantity,created,request_id,prescription_id) VALUES (?,?,?,?,?,?,?,?,?)',(prescription['site_id'],item['lot_id'],prescription['patient_id'],user['id'],'dispatch',item['quantity'],datetime.now(timezone.utc).isoformat(),f"rx-{prescription['id']}-{item['id']}",prescription['id']))
                        db.execute("UPDATE prescriptions SET status='delivered' WHERE id=?",(prescription['id'],));result={'ok':True}
                self.reply(200,result);return
            if self.path=='/api/dispatch' and user['role'] not in ('admin','dispatcher'):
                self.reply(403,{'error':'Solo almacén o administración pueden confirmar entregas.'});return
            if self.path not in ['/api/receive','/api/dispatch']:self.reply(404,{'error':'Ruta desconocida.'});return
            if self.path=='/api/receive' and user['role']!='admin':self.reply(403,{'error':'Solo administración puede recibir en esta demostración.'});return
            quantity=data.get('quantity')
            if type(quantity) is not int or quantity<=0:raise ValueError('La cantidad debe ser un entero mayor que cero.')
            req=data.get('request_id','')
            if not isinstance(req,str) or not 8<=len(req)<=100:raise ValueError('Identificador de operación inválido.')
            with connect() as db:
                db.execute('BEGIN IMMEDIATE')
                old=db.execute('SELECT * FROM movements WHERE request_id=?',(req,)).fetchone()
                kind='dispatch' if self.path.endswith('dispatch') else 'receive'
                lot=db.execute('SELECT * FROM lots WHERE id=?',(data['lot_id'],)).fetchone()
                if not lot:raise ValueError('Lote inexistente.')
                patient=data.get('patient_id') if kind=='dispatch' else None
                if old:
                    if (old['user_id'],old['lot_id'],old['patient_id'],old['quantity'],old['kind'])!=(user['id'],lot['id'],patient,quantity,kind):raise ValueError('El identificador pertenece a otra operación.')
                    self.reply(200,{'ok':True,'duplicate':True});return
                if lot['expires']<date.today().isoformat():raise ValueError('El lote está vencido. Selecciona otro lote.')
                if kind=='dispatch':
                    if not db.execute('SELECT 1 FROM patients WHERE id=?',(patient,)).fetchone():raise ValueError('Selecciona un paciente válido.')
                    if quantity>lot['stock']:raise ValueError(f"Existencia insuficiente. Disponible: {lot['stock']} {lot['unit']}.")
                db.execute('UPDATE lots SET stock=stock+? WHERE id=?',(-quantity if kind=='dispatch' else quantity,lot['id']))
                db.execute('INSERT INTO movements(site_id,lot_id,patient_id,user_id,kind,quantity,created,request_id) VALUES (?,?,?,?,?,?,?,?)',(lot['site_id'],lot['id'],patient,user['id'],kind,quantity,datetime.now(timezone.utc).isoformat(),req))
            self.reply(200,{'ok':True})
        except PermissionError as e:self.reply(401,{'error':str(e)})
        except (ValueError,KeyError,TypeError,sqlite3.IntegrityError) as e:self.reply(400,{'error':str(e)})

if __name__=='__main__':
    init();ThreadingHTTPServer((os.environ.get('INSUMOS_HOST','127.0.0.1'),int(os.environ.get('PORT','8765'))),Handler).serve_forever()
