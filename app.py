from __future__ import annotations
import csv, os, sys, threading, time, webbrowser
from datetime import date, datetime
from pathlib import Path
from tempfile import NamedTemporaryFile
from flask import Flask, flash, jsonify, redirect, render_template, request, url_for

APP_DIR = Path(sys.executable).resolve().parent if getattr(sys, 'frozen', False) else Path(__file__).resolve().parent
DATA_DIR = APP_DIR / 'data'; DATA_DIR.mkdir(parents=True, exist_ok=True)
FILES = {k: DATA_DIR / f'{k}.csv' for k in ['products','purchases','purchase_lines','sales','sale_lines','payments','exchanges','exchange_lines']}
FIELDS = {
 'products':['product_id','name','gst_percent','minimum_threshold','created_at'],
 'purchases':['invoice_no','party','invoice_date','remarks','created_at'],
 'purchase_lines':['line_id','invoice_no','product_id','product_name','quantity','rate','gst_percent','amount','gst_amount','total_amount'],
 'sales':['invoice_no','party','invoice_date','remarks','created_at'],
 'sale_lines':['line_id','invoice_no','product_id','product_name','quantity','rate','gst_percent','amount','gst_amount','total_amount'],
 'payments':['payment_id','kind','invoice_no','party','invoice_date','amount','payment_mode','status','pending_at','completed_at','settlement_mode','completion_remark'],
 'exchanges':['exchange_no','original_invoice_no','party','exchange_date','extra_amount','payment_mode','remarks','created_at'],
 'exchange_lines':['line_id','exchange_no','direction','product_id','product_name','quantity','rate','gst_percent','amount','gst_amount','total_amount']}
GST_OPTIONS={0.0,5.0,12.0,18.0}; PAYMENT_MODES={'Cash','UPI','Credit'}
app=Flask(__name__); app.secret_key=os.environ.get('INVENTORY_SECRET','local-development-secret-change-before-release')

def write_rows(key, rows):
 path=FILES[key]; path.parent.mkdir(parents=True,exist_ok=True)
 with NamedTemporaryFile('w',newline='',encoding='utf-8-sig',dir=path.parent,delete=False,suffix='.tmp') as f:
  w=csv.DictWriter(f,fieldnames=FIELDS[key],extrasaction='ignore'); w.writeheader(); w.writerows(rows); tmp=f.name
 os.replace(tmp,path)
def read_rows(key):
 if not FILES[key].exists(): write_rows(key,[])
 with FILES[key].open('r',newline='',encoding='utf-8-sig') as f:
  reader=csv.DictReader(f); old_fields=reader.fieldnames or []; rows=list(reader)
 # Migrate both populated and header-only CSVs when new columns are introduced.
 missing=[name for name in FIELDS[key] if name not in old_fields]
 if missing:
  rows=[{**{k:'' for k in FIELDS[key]},**r} for r in rows]
  write_rows(key,rows)
 return rows
def ensure_files():
 for key in FILES:
  if not FILES[key].exists(): write_rows(key,[])
  else: read_rows(key)
def num(v,default=0.0):
 try:return float(v)
 except (TypeError,ValueError):return default
def money(v):return round(float(v)+1e-9,2)
def next_id(rows,field):return str(max([int(x[field]) for x in rows if str(x.get(field,'')).isdigit()] or [0])+1)
def all_products():return read_rows('products')
def product_by_id(pid):return next((p for p in all_products() if p['product_id']==str(pid)),None)
def create_product(name,threshold=0):
 name=name.strip()
 if not name: raise ValueError('Enter an item name.')
 if any(p['name'].casefold()==name.casefold() for p in all_products()): raise ValueError('An item with that name already exists.')
 rows=all_products(); item={'product_id':next_id(rows,'product_id'),'name':name,'gst_percent':'0','minimum_threshold':str(max(0,threshold)),'created_at':datetime.now().isoformat(timespec='seconds')}; rows.append(item); write_rows('products',rows); return item
def stock_data():
 products=all_products(); buys=read_rows('purchase_lines'); sells=read_rows('sale_lines'); exchange_lines=read_rows('exchange_lines'); out=[]
 for i,p in enumerate(products,1):
  pid=p['product_id']; b=[x for x in buys if x['product_id']==pid]; s=[x for x in sells if x['product_id']==pid]
  returned=[x for x in exchange_lines if x['product_id']==pid and x['direction']=='return']; replaced=[x for x in exchange_lines if x['product_id']==pid and x['direction']=='replacement']
  qty_in=sum(num(x['quantity']) for x in b); qty_out=sum(num(x['quantity']) for x in s)
  qty=qty_in-qty_out+sum(num(x['quantity']) for x in returned)-sum(num(x['quantity']) for x in replaced)
  avg=sum(num(x['quantity'])*num(x['rate']) for x in b)/qty_in if qty_in else 0
  gst=num(p.get('gst_percent')); threshold=num(p.get('minimum_threshold')); rate_gst=avg*(1+gst/100)
  out.append({'serial':i,'product_id':pid,'product':p['name'],'quantity':money(qty),'rate':money(avg),'gst':gst,'rate_with_gst':money(rate_gst),'total_before_gst':money(qty*avg),'total_with_gst':money(qty*rate_gst),'minimum_threshold':money(threshold),'low':qty<=threshold})
 return out
def invoice_amounts(lines):
 before=money(sum(num(x['amount']) for x in lines)); gst=money(sum(num(x['gst_amount']) for x in lines)); return {'subtotal':before,'gst_total':gst,'grand_total':money(before+gst)}
def payment_for(kind, invoice_no):
 return next((p for p in read_rows('payments') if p['kind']==kind and p['invoice_no']==invoice_no),None)
def build_invoice_log(kind,filters):
 hk='sales' if kind=='sell' else 'purchases'; lk='sale_lines' if kind=='sell' else 'purchase_lines'; headers=read_rows(hk); lines=read_rows(lk); result=[]
 start,end=filters.get('start',''),filters.get('end',''); iq=filters.get('invoice','').casefold(); pq=filters.get('product','').casefold(); partyq=filters.get('party','').casefold()
 for h in headers:
  ls=[x for x in lines if x['invoice_no']==h['invoice_no']]; d=h['invoice_date']
  if (start and d<start) or (end and d>end):continue
  if iq and iq not in h['invoice_no'].casefold():continue
  if partyq and partyq not in h['party'].casefold():continue
  if pq and not any(pq in x['product_name'].casefold() for x in ls):continue
  pay=payment_for(kind,h['invoice_no']) or {'payment_mode':'Cash','status':'completed','amount':'0','completed_at':'','completion_remark':''}
  result.append({**h,'lines':ls,**invoice_amounts(ls),'payment':pay})
 sort=filters.get('sort','date_desc'); field,_,direction=sort.partition('_')
 key={'date':lambda x:x['invoice_date'],'invoice':lambda x:x['invoice_no'].casefold(),'party':lambda x:x['party'].casefold(),'product':lambda x:', '.join(l['product_name'] for l in x['lines']).casefold(),'total':lambda x:x['grand_total']}.get(field,lambda x:x['invoice_date'])
 result.sort(key=key,reverse=direction=='desc'); return result

def save_invoice(kind):
 sale=kind=='sell'; hk='sales' if sale else 'purchases'; lk='sale_lines' if sale else 'purchase_lines'; partyfield='customer' if sale else 'vendor'
 invoice=request.form.get('invoice_no','').strip(); party=request.form.get(partyfield,'').strip(); invdate=request.form.get('invoice_date','').strip(); remarks=request.form.get('remarks','').strip()[:500]; mode=request.form.get('payment_mode','')
 if not invoice or not party or not invdate: flash(f'Invoice number, {partyfield}, and date are required.','error'); return redirect(url_for(kind))
 if mode not in PAYMENT_MODES: flash('Choose Cash, UPI or Credit as the payment mode.','error'); return redirect(url_for(kind))
 try:datetime.strptime(invdate,'%Y-%m-%d')
 except ValueError:flash('Enter a valid invoice date.','error'); return redirect(url_for(kind))
 headers=read_rows(hk)
 if any(h['invoice_no'].casefold()==invoice.casefold() for h in headers):flash('That invoice number already exists in this register.','error'); return redirect(url_for(kind))
 ids=request.form.getlist('product_id[]'); qs=request.form.getlist('quantity[]'); rates=request.form.getlist('rate[]'); gstvals=request.form.getlist('gst_percent[]') if not sale else []
 p_rows=all_products(); pmap={p['product_id']:p for p in p_rows}; smap={p['product_id']:p for p in stock_data()}; staged=[]; seen=set()
 for i,(pid,qraw,rraw) in enumerate(zip(ids,qs,rates)):
  if not pid and not qraw and not rraw:continue
  p=pmap.get(pid); q=num(qraw,-1); rate=num(rraw,-1)
  if p is None or q<=0 or rate<0:flash('Each line needs a valid product, positive quantity and non-negative rate.','error'); return redirect(url_for(kind))
  if pid in seen:flash('Add each product only once per invoice; combine its quantity into one line.','error'); return redirect(url_for(kind))
  seen.add(pid)
  if sale:
   available=num(smap.get(pid,{}).get('quantity'))
   if q>available:flash(f'Insufficient stock for {p["name"]}. Available: {available:g}.','error'); return redirect(url_for(kind))
   gst=num(p.get('gst_percent'))
  else:
   gst=num(gstvals[i] if i<len(gstvals) else -1,-1)
   if gst not in GST_OPTIONS:flash(f'Choose a valid GST rate for {p["name"]}.','error'); return redirect(url_for(kind))
  base=money(q*rate); tax=money(base*gst/100)
  staged.append({'line_id':'','invoice_no':invoice,'product_id':pid,'product_name':p['name'],'quantity':str(q),'rate':str(rate),'gst_percent':str(gst),'amount':str(base),'gst_amount':str(tax),'total_amount':str(money(base+tax))})
 if not staged:flash('Add at least one valid product line.','error'); return redirect(url_for(kind))
 total=invoice_amounts(staged)['grand_total']; line_rows=read_rows(lk); lid=int(next_id(line_rows,'line_id'))
 for line in staged:line['line_id']=str(lid); lid+=1; line_rows.append(line)
 headers.append({'invoice_no':invoice,'party':party,'invoice_date':invdate,'remarks':remarks,'created_at':datetime.now().isoformat(timespec='seconds')})
 if not sale:
  for line in staged:pmap[line['product_id']]['gst_percent']=line['gst_percent']
 payments=read_rows('payments'); now=datetime.now().isoformat(timespec='seconds')
 payments.append({'payment_id':next_id(payments,'payment_id'),'kind':kind,'invoice_no':invoice,'party':party,'invoice_date':invdate,'amount':str(total),'payment_mode':mode,'status':'pending' if mode=='Credit' else 'completed','pending_at':now if mode=='Credit' else '', 'completed_at':now if mode!='Credit' else '', 'settlement_mode':mode if mode!='Credit' else '', 'completion_remark':''})
 write_rows(lk,line_rows); write_rows(hk,headers); write_rows('payments',payments)
 if not sale:write_rows('products',p_rows)
 flash('Invoice saved successfully. Credit invoices have been added to Pending Payments.','success'); return redirect(url_for(kind))


def original_invoice_exchange_data(invoice_no):
 invoice_no=(invoice_no or '').strip()
 header=next((h for h in read_rows('sales') if h['invoice_no'].casefold()==invoice_no.casefold()),None)
 if not header:return None
 sold=[x for x in read_rows('sale_lines') if x['invoice_no']==header['invoice_no']]
 exchanges=read_rows('exchanges'); exchange_nos={e['exchange_no'] for e in exchanges if e['original_invoice_no'].casefold()==header['invoice_no'].casefold()}
 already=read_rows('exchange_lines')
 result=[]
 for line in sold:
  returned=sum(num(x['quantity']) for x in already if x['exchange_no'] in exchange_nos and x['direction']=='return' and x['product_id']==line['product_id'])
  available=max(0,money(num(line['quantity'])-returned))
  if available>0:
   result.append({'product_id':line['product_id'],'product_name':line['product_name'],'available_qty':available,'rate':num(line['rate']),'gst_percent':num(line['gst_percent'])})
 return {'invoice_no':header['invoice_no'],'customer':header['party'],'invoice_date':header['invoice_date'],'items':result}

@app.route('/exchange/original-invoice')
def exchange_original_invoice():
 data=original_invoice_exchange_data(request.args.get('invoice_no',''))
 if not data:return jsonify(ok=False,error='Original sales invoice was not found.'),404
 if not data['items']:return jsonify(ok=False,error='All quantities from this invoice have already been returned.'),400
 return jsonify(ok=True,invoice=data)

def save_exchange():
 original_invoice=request.form.get('original_invoice_no','').strip()
 exchange_date=request.form.get('exchange_date','').strip()
 extra_raw=request.form.get('extra_amount','0').strip()
 mode=request.form.get('payment_mode','None')
 remarks=request.form.get('remarks','').strip()[:500]
 try:
  datetime.strptime(exchange_date,'%Y-%m-%d')
  extra_amount=money(float(extra_raw))
 except (ValueError,TypeError):
  flash('Enter a valid exchange date and extra amount.','error'); return redirect(url_for('exchange'))
 if extra_amount<0:
  flash('Extra amount cannot be negative.','error'); return redirect(url_for('exchange'))
 if extra_amount>0 and mode not in PAYMENT_MODES:
  flash('Choose Cash, UPI or Credit for the extra amount.','error'); return redirect(url_for('exchange'))
 if extra_amount==0: mode='None'
 original=original_invoice_exchange_data(original_invoice)
 if not original:
  flash('Enter a valid original sales invoice number.','error'); return redirect(url_for('exchange'))
 if not original['items']:
  flash('No returnable quantities remain on this original invoice.','error'); return redirect(url_for('exchange'))
 allowed_returns={x['product_id']:x for x in original['items']}
 return_ids=request.form.getlist('return_product_id[]')
 return_qs=request.form.getlist('return_quantity[]')
 replacement_ids=request.form.getlist('replacement_product_id[]')
 replacement_qs=request.form.getlist('replacement_quantity[]')
 replacement_rates=request.form.getlist('replacement_rate[]')
 products={p['product_id']:p for p in all_products()}
 stock={p['product_id']:p for p in stock_data()}
 staged=[]; return_totals={}; replacement_totals={}
 for pid,qraw in zip(return_ids,return_qs):
  if not pid and not qraw: continue
  item=allowed_returns.get(pid); qty=num(qraw,-1)
  if not item or qty<=0:
   flash('Returned products must belong to the original invoice and have a positive quantity.','error'); return redirect(url_for('exchange'))
  return_totals[pid]=return_totals.get(pid,0)+qty
  if return_totals[pid]>num(item['available_qty']):
   flash(f"Return quantity for {item['product_name']} exceeds the quantity remaining from the original invoice.",'error'); return redirect(url_for('exchange'))
  rate=num(item['rate']); gst=num(item['gst_percent']); base=money(qty*rate); tax=money(base*gst/100)
  staged.append({'direction':'return','product_id':pid,'product_name':item['product_name'],'quantity':str(qty),'rate':str(rate),'gst_percent':str(gst),'amount':str(base),'gst_amount':str(tax),'total_amount':str(money(base+tax))})
 if not staged:
  flash('Add at least one returned product.','error'); return redirect(url_for('exchange'))
 replacement_staged=[]
 for pid,qraw,rraw in zip(replacement_ids,replacement_qs,replacement_rates):
  if not pid and not qraw and not rraw: continue
  product=products.get(pid); qty=num(qraw,-1); rate=num(rraw,-1)
  if not product or qty<=0 or rate<0:
   flash('Each replacement line needs a valid product, positive quantity and non-negative selling rate.','error'); return redirect(url_for('exchange'))
  replacement_totals[pid]=replacement_totals.get(pid,0)+qty
  available=num(stock.get(pid,{}).get('quantity'))+return_totals.get(pid,0)
  if replacement_totals[pid]>available:
   flash(f"Insufficient stock for replacement product {product['name']}. Available including returned items: {available:g}.",'error'); return redirect(url_for('exchange'))
  gst=num(product.get('gst_percent')); base=money(qty*rate); tax=money(base*gst/100)
  replacement_staged.append({'direction':'replacement','product_id':pid,'product_name':product['name'],'quantity':str(qty),'rate':str(rate),'gst_percent':str(gst),'amount':str(base),'gst_amount':str(tax),'total_amount':str(money(base+tax))})
 if not replacement_staged:
  flash('Add at least one replacement product.','error'); return redirect(url_for('exchange'))
 staged.extend(replacement_staged)
 exchanges=read_rows('exchanges')
 exchange_no='EX-'+str(max([int(e['exchange_no'].split('-')[-1]) for e in exchanges if e['exchange_no'].startswith('EX-') and e['exchange_no'].split('-')[-1].isdigit()] or [0])+1).zfill(5)
 line_rows=read_rows('exchange_lines'); line_id=int(next_id(line_rows,'line_id'))
 for line in staged:
  line_rows.append({'line_id':str(line_id),'exchange_no':exchange_no,**line}); line_id+=1
 exchanges.append({'exchange_no':exchange_no,'original_invoice_no':original['invoice_no'],'party':original['customer'],'exchange_date':exchange_date,'extra_amount':str(extra_amount),'payment_mode':mode,'remarks':remarks,'created_at':datetime.now().isoformat(timespec='seconds')})
 write_rows('exchange_lines',line_rows); write_rows('exchanges',exchanges)
 if extra_amount>0:
  payments=read_rows('payments'); now=datetime.now().isoformat(timespec='seconds')
  payments.append({'payment_id':next_id(payments,'payment_id'),'kind':'exchange','invoice_no':exchange_no,'party':original['customer'],'invoice_date':exchange_date,'amount':str(extra_amount),'payment_mode':mode,'status':'pending' if mode=='Credit' else 'completed','pending_at':now if mode=='Credit' else '', 'completed_at':now if mode!='Credit' else '', 'settlement_mode':mode if mode!='Credit' else '', 'completion_remark':''})
  write_rows('payments',payments)
 flash(f'Exchange {exchange_no} saved and stock updated.','success')
 return redirect(url_for('exchange_logs'))

@app.route('/exchange',methods=['GET','POST'])
def exchange():
 if request.method=='POST': return save_exchange()
 available=stock_data()
 return render_template('exchange.html',available=available)

@app.route('/exchanges')
def exchange_logs():
 filters={k:request.args.get(k,'') for k in ['start','end','exchange_no','original_invoice','product','party','sort']}
 filters['sort']=filters['sort'] or 'date_desc'
 allowed={'date_asc','date_desc','exchange_asc','exchange_desc','original_asc','original_desc','party_asc','party_desc','amount_asc','amount_desc','product_asc','product_desc'}
 if filters['sort'] not in allowed: filters['sort']='date_desc'
 rows=[]
 lines=read_rows('exchange_lines')
 for h in read_rows('exchanges'):
  ls=[x for x in lines if x['exchange_no']==h['exchange_no']]
  if filters['start'] and h['exchange_date']<filters['start']: continue
  if filters['end'] and h['exchange_date']>filters['end']: continue
  if filters['exchange_no'] and filters['exchange_no'].casefold() not in h['exchange_no'].casefold(): continue
  if filters['original_invoice'] and filters['original_invoice'].casefold() not in h['original_invoice_no'].casefold(): continue
  if filters['party'] and filters['party'].casefold() not in h['party'].casefold(): continue
  if filters['product'] and not any(filters['product'].casefold() in x['product_name'].casefold() for x in ls): continue
  rows.append({**h,'lines':ls})
 field,_,direction=filters['sort'].partition('_')
 key={'date':lambda x:x['exchange_date'],'exchange':lambda x:x['exchange_no'].casefold(),'original':lambda x:x['original_invoice_no'].casefold(),'party':lambda x:x['party'].casefold(),'amount':lambda x:num(x['extra_amount']),'product':lambda x:', '.join(l['product_name'] for l in x['lines']).casefold()}[field]
 rows.sort(key=key,reverse=direction=='desc')
 return render_template('exchange_logs.html',rows=rows,filters=filters,total_exchanges=len(rows),extra_total=money(sum(num(x['extra_amount']) for x in rows)))

@app.context_processor
def globals_for_templates():return {'today':date.today().isoformat()}
@app.route('/')
def home():return redirect(url_for('stock'))
@app.route('/stock')
def stock():
 filters={k:request.args.get(k,'') for k in ['search','status','sort']}
 filters['sort']=filters['sort'] or 'product_asc'
 allowed={'product_asc','product_desc','quantity_asc','quantity_desc','rate_asc','rate_desc','value_asc','value_desc','gst_asc','gst_desc','threshold_asc','threshold_desc'}
 if filters['sort'] not in allowed: filters['sort']='product_asc'
 rows=stock_data()
 q=filters['search'].strip().casefold()
 if q: rows=[r for r in rows if q in r['product'].casefold()]
 if filters['status']=='low': rows=[r for r in rows if r['low']]
 elif filters['status']=='available': rows=[r for r in rows if not r['low']]
 sort_field,_,sort_dir=filters['sort'].partition('_')
 sort_key={'product':lambda r:r['product'].casefold(),'quantity':lambda r:r['quantity'],'rate':lambda r:r['rate'],'value':lambda r:r['total_with_gst'],'gst':lambda r:r['gst'],'threshold':lambda r:r['minimum_threshold']}[sort_field]
 rows.sort(key=sort_key,reverse=sort_dir=='desc')
 for i,r in enumerate(rows,1): r['serial']=i
 return render_template('stock.html',rows=rows,filters=filters,total_before=money(sum(x['total_before_gst'] for x in rows)),total_after=money(sum(x['total_with_gst'] for x in rows)),low_count=sum(x['low'] for x in rows),total_items=len(rows))
@app.route('/items')
def items():
 filters={k:request.args.get(k,'') for k in ['search','sort']}
 filters['sort']=filters['sort'] or 'name_asc'
 allowed={'name_asc','name_desc','gst_asc','gst_desc','threshold_asc','threshold_desc'}
 if filters['sort'] not in allowed: filters['sort']='name_asc'
 products=all_products()
 q=filters['search'].strip().casefold()
 if q: products=[p for p in products if q in p['name'].casefold()]
 field,_,direction=filters['sort'].partition('_')
 key={'name':lambda p:p['name'].casefold(),'gst':lambda p:num(p['gst_percent']),'threshold':lambda p:num(p['minimum_threshold'])}[field]
 products.sort(key=key,reverse=direction=='desc')
 return render_template('items.html',products=products,filters=filters,total_items=len(products))
@app.route('/items/add',methods=['POST'])
def add_item():
 try:create_product(request.form.get('name',''),max(0,num(request.form.get('minimum_threshold')))); flash('Item added. GST is selected when its purchase is recorded.','success')
 except ValueError as e:flash(str(e),'error')
 return redirect(url_for('items'))
@app.route('/items/quick-add',methods=['POST'])
def quick_add_item():
 name=request.form.get('name','').strip()
 try:item=create_product(name); return jsonify(ok=True,product={'product_id':item['product_id'],'name':item['name'],'gst':'0'})
 except ValueError as e:
  old=next((p for p in all_products() if p['name'].casefold()==name.casefold()),None)
  if old:return jsonify(ok=True,product={'product_id':old['product_id'],'name':old['name'],'gst':old['gst_percent']})
  return jsonify(ok=False,error=str(e)),400
@app.route('/sell',methods=['GET','POST'])
def sell():
 if request.method=='POST':return save_invoice('sell')
 return render_template('sell.html',available=[p for p in stock_data() if p['quantity']>0])
@app.route('/purchase',methods=['GET','POST'])
def purchase():
 if request.method=='POST':return save_invoice('purchase')
 return render_template('purchase.html',products=all_products())
@app.route('/logs/<kind>')
def logs(kind):
 if kind not in {'sell','purchase'}:return redirect(url_for('stock'))
 filters={k:request.args.get(k,'') for k in ['start','end','invoice','product','party','sort']}; filters['sort']=filters['sort'] or 'date_desc'
 allowed={'date_asc','date_desc','invoice_asc','invoice_desc','party_asc','party_desc','product_asc','product_desc','total_asc','total_desc'}
 if filters['sort'] not in allowed:filters['sort']='date_desc'
 rows=build_invoice_log(kind,filters); gross=money(sum(x['grand_total'] for x in rows)); credit=money(sum(x['grand_total'] for x in rows if x['payment']['payment_mode']=='Credit')); immediate=money(gross-credit)
 matching_invoices=build_invoice_log(kind,{**filters,'start':'','end':''})
 matching_ids={x['invoice_no'] for x in matching_invoices}
 completed_credit=money(sum(num(p['amount']) for p in read_rows('payments') if p['kind']==kind and p['payment_mode']=='Credit' and p['status']=='completed' and (not filters['start'] or (p.get('completed_at','')[:10]>=filters['start'])) and (not filters['end'] or (p.get('completed_at','')[:10]<=filters['end'])) and p['invoice_no'] in matching_ids))
 actual_flow=money(immediate+completed_credit)
 return render_template('logs.html',kind=kind,rows=rows,filters=filters,total=gross,invoice_count=len(rows),credit_total=credit,immediate_total=immediate,completed_credit=completed_credit,actual_flow=actual_flow)
@app.route('/payments/<kind>')
def payments(kind):
 if kind not in {'sell','purchase','exchange'}:return redirect(url_for('stock'))
 f={k:request.args.get(k,'') for k in ['start','end','invoice','party','status','sort']}; f['sort']=f['sort'] or 'pending_desc'
 rows=[]
 for p in read_rows('payments'):
  if p['kind']!=kind or p.get('payment_mode')!='Credit':continue
  if f['start'] and (p.get('pending_at','')[:10] or p.get('invoice_date',''))<f['start']:continue
  if f['end'] and (p.get('pending_at','')[:10] or p.get('invoice_date',''))>f['end']:continue
  if f['invoice'] and f['invoice'].casefold() not in p['invoice_no'].casefold():continue
  if f['party'] and f['party'].casefold() not in p['party'].casefold():continue
  if f['status'] and f['status']!=p['status']:continue
  rows.append(p)
 key={'pending':lambda x:x['pending_at'],'completed':lambda x:x['completed_at'],'amount':lambda x:num(x['amount']),'party':lambda x:x['party'].casefold(),'invoice':lambda x:x['invoice_no'].casefold()}.get(f['sort'].split('_')[0],lambda x:x['pending_at']); rows.sort(key=key,reverse=f['sort'].endswith('desc'))
 outstanding=money(sum(num(x['amount']) for x in rows if x['status']=='pending')); complete=money(sum(num(x['amount']) for x in rows if x['status']=='completed'))
 return render_template('payments.html',kind=kind,rows=rows,filters=f,outstanding=outstanding,complete=complete)
@app.route('/payments/<kind>/<payment_id>/complete',methods=['POST'])
def complete_payment(kind,payment_id):
 if kind not in {'sell','purchase','exchange'}:return redirect(url_for('stock'))
 rows=read_rows('payments'); target=next((p for p in rows if p['kind']==kind and p['payment_id']==payment_id),None)
 if not target:flash('Payment record not found.','error')
 elif target.get('payment_mode')!='Credit':flash('Only Credit invoices appear in Pending Payments.','error')
 elif target['status']=='completed':flash('This payment is already complete.','error')
 else:
  settlement_mode=request.form.get('settlement_mode','')
  if settlement_mode not in {'Cash','UPI'}:
   flash('Choose whether the credit payment was settled by Cash or UPI.','error'); return redirect(url_for('payments',kind=kind))
  target['status']='completed'; target['completed_at']=datetime.now().isoformat(timespec='seconds'); target['settlement_mode']=settlement_mode; target['completion_remark']=request.form.get('completion_remark','').strip()[:500]; write_rows('payments',rows); flash('Full payment marked complete. The original invoice and stock were not changed.','success')
 return redirect(url_for('payments',kind=kind))
@app.route('/health')
def health():return jsonify(status='ok')
ensure_files()
if __name__=='__main__':
 threading.Thread(target=lambda:(time.sleep(1.1),webbrowser.open('http://127.0.0.1:5000/')),daemon=True).start()
 app.run(host='127.0.0.1',port=5000,debug=False,use_reloader=False,threaded=False)
