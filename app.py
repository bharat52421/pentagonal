#!/usr/bin/env python3
from flask import Flask, g, jsonify, request, render_template_string, send_file
import sqlite3
from datetime import datetime
import os

DB_PATH = os.path.join(os.path.dirname(__file__), 'data.db')
app = Flask(__name__)

INDEX_HTML = """<!doctype html>
<html>
<head>
  <meta charset="utf-8">
  <title>Hospital Billing SPA</title>
  <style>
    :root{--muted:#666}
    body{font-family:system-ui,Segoe UI,Arial;margin:20px;background:#fafafa}
    .container{max-width:1100px;margin:0 auto}
    table{border-collapse:collapse;width:100%;margin-top:10px;background:#fff}
    th,td{border:1px solid #e6e6e6;padding:8px}
    th{background:#f4f4f4;text-align:left}
    .row{display:flex;gap:8px;margin-top:8px}
    input[type=date], input[type=number], input, select{padding:6px;border:1px solid #ccc;border-radius:4px}
    button{padding:6px 10px;border-radius:4px;border:1px solid #2d7;cursor:pointer;background:#2d7; color:#fff}
    .btn-danger{background:#d9534f;border-color:#d43}
    .muted{color:var(--muted)}
    .flex{display:flex;gap:16px}
    .col{flex:1}
    .small{font-size:0.9rem}
    .toolbar{display:flex;gap:8px;align-items:center}
  </style>
</head>
<body>
  <div class="container">
    <h1>Hospital Billing (Interactive SPA)</h1>
    <div class="flex">
      <div class="col">
        <h2>Patients</h2>
        <div class="toolbar">
          <input id="filter" placeholder="Search patient..." oninput="loadPatients()">
          <button onclick="openAddPatient()">+ New Patient</button>
        </div>
        <table id="patients"><thead><tr><th>Name</th><th>Admitted</th><th>Discharge</th><th>Actions</th></tr></thead><tbody></tbody></table>
      </div>
      <div class="col" id="detailColumn">
        <h2>Details</h2>
        <div id="detail" class="small muted">Select a patient to view charges, deposits, and final bill.</div>
      </div>
    </div>
  </div>

  <!-- Modal-like simple form area -->
  <div id="modal" style="display:none;position:fixed;left:0;top:0;right:0;bottom:0;background:rgba(0,0,0,0.4);align-items:center;justify-content:center">
    <div style="background:#fff;padding:16px;border-radius:6px;max-width:600px;margin:80px auto;">
      <div id="modalContent"></div>
      <div style="text-align:right;margin-top:8px"><button onclick="closeModal()">Close</button></div>
    </div>
  </div>

<script>
const presets = ['ICU','Oxygen','Nursing','Medicine','Other'];
async function getJSON(url, opts){const r=await fetch(url, opts);if(r.status>=400){const t=await r.text();throw new Error(t)};return r.json();}
async function loadPatients(){const q=document.getElementById('filter').value || '';const res=await getJSON('/api/patients');const tb=document.querySelector('#patients tbody');tb.innerHTML='';res.filter(p=>p.name.toLowerCase().includes(q.toLowerCase())).forEach(p=>{const tr=document.createElement('tr');tr.innerHTML=`<td>${escapeHtml(p.name)}</td><td>${p.admitted_date||''}</td><td>${p.discharge_date||''}</td><td><button onclick="showDetail(${p.id})">Open</button> <button onclick="editPatientForm(${p.id})">Edit</button> <button class=\"btn-danger\" onclick="deletePatient(${p.id})">Delete</button></td>`;tb.appendChild(tr);});}
function openAddPatient(){showModal(`<h3>New patient</h3><div class=\"row\"><input id=\"pname\" placeholder=\"Patient name\"> <input id=\"padmit\" type=\"date\"> <input id=\"pdis\" type=\"date\"> <button onclick=\"submitAddPatient()\">Add</button></div>`)}
async function submitAddPatient(){const name=document.getElementById('pname').value;const admitted=document.getElementById('padmit').value;const discharge=document.getElementById('pdis').value;await fetch('/api/patients',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({name,admitted_date:admitted,discharge_date:discharge})});closeModal();loadPatients();}
function showModal(html){document.getElementById('modalContent').innerHTML=html;document.getElementById('modal').style.display='flex'}
function closeModal(){document.getElementById('modal').style.display='none';document.getElementById('modalContent').innerHTML=''}

async function editPatientForm(id){const p=await getJSON('/api/patients/'+id);showModal(`<h3>Edit patient</h3><div class=\"row\"><input id=\"epname\" value=\"${escapeHtml(p.name)}\"> <input id=\"epadmit\" type=\"date\" value=\"${p.admitted_date||''}\"> <input id=\"epdis\" type=\"date\" value=\"${p.discharge_date||''}\"> <button onclick=\"submitEditPatient(${id})\">Save</button></div>`)}
async function submitEditPatient(id){const name=document.getElementById('epname').value;const admitted=document.getElementById('epadmit').value;const discharge=document.getElementById('epdis').value;await fetch('/api/patients/'+id,{method:'PUT',headers:{'Content-Type':'application/json'},body:JSON.stringify({name,admitted_date:admitted,discharge_date:discharge})});closeModal();loadPatients();if(window.currentPatient===id) showDetail(id);}
async function deletePatient(id){if(!confirm('Delete patient and all related charges/deposits?')) return;await fetch('/api/patients/'+id,{method:'DELETE'});if(window.currentPatient===id) {document.getElementById('detail').innerHTML='';window.currentPatient=null}loadPatients();}

async function showDetail(id){window.currentPatient=id;const p = await getJSON('/api/patients/'+id);const charges = await getJSON(`/api/patients/${id}/charges`);const deposits = await getJSON(`/api/patients/${id}/deposits`);const bill = await getJSON(`/api/patients/${id}/bill`);
 const rows = charges.map(c=>`<tr><td>${escapeHtml(c.item)}</td><td>${c.qty}</td><td>${c.unit_price.toFixed(2)}</td><td>${c.subtotal.toFixed(2)}</td><td><button onclick="editCharge(${c.id},${id})">Edit</button> <button class=\"btn-danger\" onclick=\"deleteCharge(${c.id},${id})\">Delete</button></td></tr>`).join('');
 const deps = deposits.map(d=>`<tr><td>${d.date}</td><td>${d.amount.toFixed(2)}</td><td>${escapeHtml(d.notes||'')}</td><td><button onclick=\"editDeposit(${d.id},${id})\">Edit</button> <button class=\"btn-danger\" onclick=\"deleteDeposit(${d.id},${id})\">Delete</button></td></tr>`).join('');
 document.getElementById('detail').innerHTML = `
   <h3>${escapeHtml(p.name)}</h3>
   <div class=\"flex\">
     <div class=\"col\">
       <h4>Charges</h4>
       <table><thead><tr><th>Item</th><th>Qty</th><th>Unit</th><th>Subtotal</th><th></th></tr></thead><tbody>${rows}</tbody></table>
       <div class=\"row\" style=\"margin-top:8px\"><select id=\"item\">${presets.map(it=>`<option>${it}</option>`).join('')}</select> <input id=\"qty\" type=\"number\" placeholder=\"qty\" value=\"1\"> <input id=\"unit\" type=\"number\" placeholder=\"unit price\"> <button onclick=\"addCharge(${id})\">Add charge</button></div>
       <div class=\"summary\">\n         <h4>Category quick totals</h4>\n         <div class=\"row\"><input id=\"room_amt\" type=\"number\" placeholder=\"Room charges\" value=\"${(bill.room_total||0).toFixed(2)}\"> <input id=\"icu_amt\" type=\"number\" placeholder=\"ICU charges\" value=\"${(bill.icu_total||0).toFixed(2)}\"> </div>\n         <div class=\"row\"><input id=\"nursing_amt\" type=\"number\" placeholder=\"Nursing charges\" value=\"${(bill.nursing_total||0).toFixed(2)}\"> <input id=\"med_amt\" type=\"number\" placeholder=\"Medicine charges\" value=\"${(bill.medicine_total||0).toFixed(2)}\"></div>\n         <div class=\"row\" style=\"margin-top:8px\"><button onclick=\"setCategoryTotals(${id})\">Apply category totals</button></div>\n       </div>
     </div>
     <div class=\"col\">
       <h4>Deposits</h4>
       <table><thead><tr><th>Date</th><th>Amount</th><th>Notes</th><th></th></tr></thead><tbody>${deps}</tbody></table>
       <div class=\"row\" style=\"margin-top:8px\"><input id=\"damount\" type=\"number\" placeholder=\"amount\"> <input id=\"dnotes\" placeholder=\"notes\"> <button onclick=\"addDeposit(${id})\">Add deposit</button></div>
       <h4>Final Bill</h4>
       <div>Total charges: <b>${bill.total_charges.toFixed(2)}</b></div>
       <div>Total deposits: <b>${bill.total_deposits.toFixed(2)}</b></div>
       <div>${bill.total_deposits>bill.total_charges?'<b style=\"color:green\">Overpayment: '+(bill.total_deposits-bill.total_charges).toFixed(2)+'</b>':'Amount pending: <b>'+bill.amount_pending.toFixed(2)+'</b>'}</div>
       <div style=\"margin-top:8px\"><button onclick=\"window.print()\">Print</button> <button onclick=\"exportCSV(${id})\">Export CSV</button></div>
     </div>
   </div>
 `}

async function addCharge(pid){const item=document.getElementById('item').value;const qty=parseFloat(document.getElementById('qty').value)||1;const unit=parseFloat(document.getElementById('unit').value)||0;await fetch(`/api/patients/${pid}/charges`,{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({item,qty,unit_price:unit})});showDetail(pid);} 
async function editCharge(cid,pid){try{const c = await getJSON(`/api/charges/${cid}`);const newItem = prompt('Item', c.item); if(newItem===null) return; const newQty = prompt('Qty', c.qty); if(newQty===null) return; const newUnit = prompt('Unit price', c.unit_price); if(newUnit===null) return; await fetch(`/api/charges/${cid}`,{method:'PUT',headers:{'Content-Type':'application/json'},body:JSON.stringify({item:newItem,qty:parseFloat(newQty)||0,unit_price:parseFloat(newUnit)||0})}); showDetail(pid);}catch(e){alert('Error:'+e.message)} }
async function deleteCharge(cid,pid){if(!confirm('Delete charge?')) return; await fetch(`/api/charges/${cid}`,{method:'DELETE'}); showDetail(pid)}

async function addDeposit(pid){const amount=parseFloat(document.getElementById('damount').value)||0;const notes=document.getElementById('dnotes').value;await fetch(`/api/patients/${pid}/deposits`,{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({amount,notes})});showDetail(pid)}
async function editDeposit(did,pid){try{const d=await getJSON(`/api/deposits/${did}`);const newAmount=prompt('Amount', d.amount); if(newAmount===null) return; const newNotes=prompt('Notes', d.notes||''); if(newNotes===null) return; await fetch(`/api/deposits/${did}`,{method:'PUT',headers:{'Content-Type':'application/json'},body:JSON.stringify({amount:parseFloat(newAmount)||0,notes:newNotes})}); showDetail(pid);}catch(e){alert('Error:'+e.message)}}
async function deleteDeposit(did,pid){if(!confirm('Delete deposit?')) return; await fetch(`/api/deposits/${did}`,{method:'DELETE'}); showDetail(pid)}

async function setCategoryTotals(pid){
  const room=parseFloat(document.getElementById('room_amt').value)||0;
  const icu=parseFloat(document.getElementById('icu_amt').value)||0;
  const nursing=parseFloat(document.getElementById('nursing_amt').value)||0;
  const med=parseFloat(document.getElementById('med_amt').value)||0;
  await fetch(`/api/patients/${pid}/category-charges`,{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({room,icu,nursing,medicine:med})});
  showDetail(pid);
}

function escapeHtml(s){return String(s||'').replace(/[&<>"']/g,function(c){return {'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;','\'":"&#39;'}[c]});}

async function editPatientInline(id){/* kept for future */}

async function exportCSV(pid){const charges = await getJSON(`/api/patients/${pid}/charges`); const deposits = await getJSON(`/api/patients/${pid}/deposits`); let csv='Charges\nitem,qty,unit,subtotal\n'+charges.map(c=>`${c.item},${c.qty},${c.unit_price},${c.subtotal}`).join('\n')+'\n\nDeposits\ndate,amount,notes\n'+deposits.map(d=>`${d.date},${d.amount},${(d.notes||'').replace(/,/g,' ')}`).join('\n'); const blob=new Blob([csv],{type:'text/csv'}); const url=URL.createObjectURL(blob); const a=document.createElement('a'); a.href=url; a.download='billing-'+pid+'.csv'; a.click(); URL.revokeObjectURL(url);
}

// fetch single endpoints used by edit prompts
async function getCharge(id){return getJSON(`/api/charges/${id}`)}

// simple getters
window.currentPatient=null
loadPatients();
</script>
</body>
</html>
"""

SQL_INIT = '''
CREATE TABLE IF NOT EXISTS patients (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  name TEXT NOT NULL,
  admitted_date TEXT,
  discharge_date TEXT
);
CREATE TABLE IF NOT EXISTS charges (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  patient_id INTEGER,
  item TEXT,
  qty REAL,
  unit_price REAL,
  created_at TEXT,
  FOREIGN KEY(patient_id) REFERENCES patients(id)
);
CREATE TABLE IF NOT EXISTS deposits (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  patient_id INTEGER,
  amount REAL,
  date TEXT,
  notes TEXT,
  FOREIGN KEY(patient_id) REFERENCES patients(id)
);
'''

def get_db():
    db = getattr(g, '_database', None)
    if db is None:
        db = g._database = sqlite3.connect(DB_PATH)
        db.row_factory = sqlite3.Row
    return db

@app.teardown_appcontext
def close_connection(exception):
    db = getattr(g, '_database', None)
    if db is not None:
        db.close()

def init_db():
    first = not os.path.exists(DB_PATH)
    db = get_db()
    db.executescript(SQL_INIT)
    db.commit()
    if first:
        seed(db)

def seed(db):
    now = datetime.utcnow().strftime('%Y-%m-%d')
    db.execute('INSERT INTO patients (name,admitted_date,discharge_date) VALUES (?,?,?)', ("John Doe", now, now))
    pid = db.execute('SELECT id FROM patients WHERE name=?', ("John Doe",)).fetchone()['id']
    db.execute('INSERT INTO charges (patient_id,item,qty,unit_price,created_at) VALUES (?,?,?,?,?)', (pid,'ICU',1,500.0,now))
    db.execute('INSERT INTO charges (patient_id,item,qty,unit_price,created_at) VALUES (?,?,?,?,?)', (pid,'Oxygen',2,50.0,now))
    db.execute('INSERT INTO deposits (patient_id,amount,date,notes) VALUES (?,?,?,?)', (pid,200.0,now,'Initial'))
    db.commit()

@app.route('/')
def index():
    return render_template_string(INDEX_HTML)

@app.route('/api/patients', methods=['GET','POST'])
def patients():
    db = get_db()
    if request.method == 'POST':
        data = request.get_json() or {}
        name = data.get('name','Untitled')
        admitted = data.get('admitted_date')
        discharge = data.get('discharge_date')
        cur = db.execute('INSERT INTO patients (name,admitted_date,discharge_date) VALUES (?,?,?)', (name,admitted,discharge))
        db.commit()
        pid = cur.lastrowid
        return jsonify({'id':pid,'name':name,'admitted_date':admitted,'discharge_date':discharge})
    rows = db.execute('SELECT id,name,admitted_date,discharge_date FROM patients').fetchall()
    return jsonify([dict(r) for r in rows])

@app.route('/api/patients/<int:pid>', methods=['GET'])
def get_patient(pid):
    db=get_db()
    r = db.execute('SELECT id,name,admitted_date,discharge_date FROM patients WHERE id=?',(pid,)).fetchone()
    if not r: return jsonify({'error':'not found'}),404
    return jsonify(dict(r))

@app.route('/api/patients/<int:pid>/charges', methods=['GET','POST'])
def charges(pid):
    db=get_db()
    if request.method=='POST':
        d = request.get_json() or {}
        item = d.get('item','Other')
        qty = float(d.get('qty',1))
        unit = float(d.get('unit_price',0))
        db.execute('INSERT INTO charges (patient_id,item,qty,unit_price,created_at) VALUES (?,?,?,?,?)', (pid,item,qty,unit,datetime.utcnow().isoformat()))
        db.commit()
    rows = db.execute('SELECT id, item, qty, unit_price, qty*unit_price AS subtotal FROM charges WHERE patient_id=?',(pid,)).fetchall()
    return jsonify([{'id':r['id'],'item':r['item'],'qty':r['qty'],'unit_price':r['unit_price'],'subtotal':r['subtotal']} for r in rows])

@app.route('/api/patients/<int:pid>/deposits', methods=['GET','POST'])
def deposits(pid):
    db=get_db()
    if request.method=='POST':
        d=request.get_json() or {}
        amount = float(d.get('amount',0))
        notes = d.get('notes')
        date = datetime.utcnow().strftime('%Y-%m-%d')
        db.execute('INSERT INTO deposits (patient_id,amount,date,notes) VALUES (?,?,?,?)',(pid,amount,date,notes))
        db.commit()
    rows = db.execute('SELECT id, amount, date, notes FROM deposits WHERE patient_id=?',(pid,)).fetchall()
    return jsonify([dict(r) for r in rows])

@app.route('/api/patients/<int:pid>/bill', methods=['GET'])
def bill(pid):
    db=get_db()
    r = db.execute(\
        "SELECT COALESCE(SUM(CASE WHEN item='Room' THEN qty*unit_price ELSE 0 END),0) AS room_total,"
        "COALESCE(SUM(CASE WHEN item='ICU' THEN qty*unit_price ELSE 0 END),0) AS icu_total,"
        "COALESCE(SUM(CASE WHEN item='Nursing' THEN qty*unit_price ELSE 0 END),0) AS nursing_total,"
        "COALESCE(SUM(CASE WHEN item='Medicine' THEN qty*unit_price ELSE 0 END),0) AS medicine_total,"
        "COALESCE(SUM(qty*unit_price),0) AS total_charges "
        "FROM charges WHERE patient_id=?", (pid,)).fetchone()
    room_total = float(r['room_total'] or 0.0)
    icu_total = float(r['icu_total'] or 0.0)
    nursing_total = float(r['nursing_total'] or 0.0)
    medicine_total = float(r['medicine_total'] or 0.0)
    total_charges = float(r['total_charges'] or 0.0)
    deposits_sum = db.execute('SELECT COALESCE(SUM(amount),0) as d FROM deposits WHERE patient_id=?',(pid,)).fetchone()['d']
    deposits_f = float(deposits_sum or 0.0)
    amount_pending = max(0.0, total_charges - deposits_f)
    return jsonify({
        'room_total': room_total,
        'icu_total': icu_total,
        'nursing_total': nursing_total,
        'medicine_total': medicine_total,
        'total_charges': total_charges,
        'total_deposits': deposits_f,
        'amount_pending': amount_pending
    })

@app.route('/api/patients/<int:pid>/category-charges', methods=['POST'])
def set_category_charges(pid):
    db = get_db()
    d = request.get_json() or {}
    mapping = [('Room','room'),('ICU','icu'),('Nursing','nursing'),('Medicine','medicine')]
    for item_name, key in mapping:
        try:
            val = float(d.get(key,0) or 0)
        except Exception:
            val = 0.0
        # remove existing category charges
        db.execute('DELETE FROM charges WHERE patient_id=? AND item=?', (pid, item_name))
        if val>0:
            db.execute('INSERT INTO charges (patient_id,item,qty,unit_price,created_at) VALUES (?,?,?,?,?)', (pid, item_name, 1, val, datetime.utcnow().isoformat()))
    db.commit()
    return jsonify({'ok':True})

# Patient update & delete
@app.route('/api/patients/<int:pid>', methods=['PUT','DELETE','GET'])
def patient_modify(pid):
    db = get_db()
    if request.method == 'GET':
        r = db.execute('SELECT id,name,admitted_date,discharge_date FROM patients WHERE id=?',(pid,)).fetchone()
        if not r: return jsonify({'error':'not found'}),404
        return jsonify(dict(r))
    if request.method == 'PUT':
        data = request.get_json() or {}
        name = data.get('name')
        admitted = data.get('admitted_date')
        discharge = data.get('discharge_date')
        db.execute('UPDATE patients SET name=?, admitted_date=?, discharge_date=? WHERE id=?',(name,admitted,discharge,pid))
        db.commit()
        return jsonify({'ok':True})
    if request.method == 'DELETE':
        # delete related charges and deposits first
        db.execute('DELETE FROM charges WHERE patient_id=?',(pid,))
        db.execute('DELETE FROM deposits WHERE patient_id=?',(pid,))
        db.execute('DELETE FROM patients WHERE id=?',(pid,))
        db.commit()
        return jsonify({'ok':True})

# Charge endpoints (single)
@app.route('/api/charges/<int:cid>', methods=['GET','PUT','DELETE'])
def charge_single(cid):
    db = get_db()
    if request.method == 'GET':
        r = db.execute('SELECT id, patient_id, item, qty, unit_price FROM charges WHERE id=?',(cid,)).fetchone()
        if not r: return jsonify({'error':'not found'}),404
        return jsonify(dict(r))
    if request.method == 'PUT':
        d = request.get_json() or {}
        item = d.get('item')
        qty = float(d.get('qty',0))
        unit = float(d.get('unit_price',0))
        db.execute('UPDATE charges SET item=?, qty=?, unit_price=? WHERE id=?',(item,qty,unit,cid))
        db.commit()
        return jsonify({'ok':True})
    if request.method == 'DELETE':
        db.execute('DELETE FROM charges WHERE id=?',(cid,))
        db.commit()
        return jsonify({'ok':True})

# Deposit endpoints (single)
@app.route('/api/deposits/<int:did>', methods=['GET','PUT','DELETE'])
def deposit_single(did):
    db = get_db()
    if request.method == 'GET':
        r = db.execute('SELECT id, patient_id, amount, date, notes FROM deposits WHERE id=?',(did,)).fetchone()
        if not r: return jsonify({'error':'not found'}),404
        return jsonify(dict(r))
    if request.method == 'PUT':
        d = request.get_json() or {}
        amount = float(d.get('amount',0))
        notes = d.get('notes')
        db.execute('UPDATE deposits SET amount=?, notes=? WHERE id=?',(amount,notes,did))
        db.commit()
        return jsonify({'ok':True})
    if request.method == 'DELETE':
        db.execute('DELETE FROM deposits WHERE id=?',(did,))
        db.commit()
        return jsonify({'ok':True})

if __name__=='__main__':
    # Ensure DB and seed
    if not os.path.exists(DB_PATH):
        open(DB_PATH,'a').close()
    with app.app_context():
        init_db()
    # Run app
    app.run(host='0.0.0.0', port=8080)
