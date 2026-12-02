function fmtMoney(v){return '₹'+Number(v||0).toFixed(2)}
function rowGst(row){const g=row.querySelector('[name="gst_percent[]"]');if(g)return Number(g.value||0);return Number(row.querySelector('.product-select')?.selectedOptions[0]?.dataset.gst||0)}
function recalcRow(row){const q=Number(row.querySelector('[name="quantity[]"]')?.value||0),r=Number(row.querySelector('[name="rate[]"]')?.value||0),g=rowGst(row);const cell=row.querySelector('.gst-cell');if(cell)cell.textContent=g+'%';const total=row.querySelector('.line-total');if(total)total.textContent=fmtMoney(q*r*(1+g/100));updateInvoiceTotal()}
function updateInvoiceTotal(){let total=0;document.querySelectorAll('.entry-row').forEach(row=>{total+=Number(row.querySelector('[name="quantity[]"]')?.value||0)*Number(row.querySelector('[name="rate[]"]')?.value||0)*(1+rowGst(row)/100)});const target=document.getElementById('invoice-total');if(target)target.textContent=fmtMoney(total)}
function bindRow(row){row.querySelectorAll('input').forEach(i=>i.addEventListener('input',()=>recalcRow(row)));row.querySelector('.product-select')?.addEventListener('change',()=>{const opt=row.querySelector('.product-select').selectedOptions[0],avail=row.querySelector('.available-cell'),gst=row.querySelector('[name="gst_percent[]"]');if(avail)avail.textContent=opt?.dataset.qty||'—';if(gst&&opt?.dataset.gst!==undefined)gst.value=opt.dataset.gst;recalcRow(row)});row.querySelector('[name="gst_percent[]"]')?.addEventListener('change',()=>recalcRow(row));recalcRow(row)}
function addInvoiceLine(id){const body=document.getElementById(id);if(!body)return;const row=body.querySelector('.entry-row').cloneNode(true);row.querySelector('.product-select').selectedIndex=0;row.querySelectorAll('input').forEach(i=>i.value=i.name==='quantity[]'?'1':'0');const gst=row.querySelector('[name="gst_percent[]"]');if(gst)gst.value='0';const av=row.querySelector('.available-cell');if(av)av.textContent='—';body.appendChild(row);bindRow(row)}
function removeInvoiceLine(button){const body=button.closest('tbody');if(body.querySelectorAll('.entry-row').length>1){button.closest('tr').remove();updateInvoiceTotal()}}
document.querySelectorAll('.entry-row').forEach(bindRow);
function showQuickAdd(){document.getElementById('quick-add-modal')?.classList.add('open')}function hideQuickAdd(){document.getElementById('quick-add-modal')?.classList.remove('open')}
async function quickAddItem(){const name=document.getElementById('quick-name').value.trim(),error=document.getElementById('quick-error');error.textContent='';if(!name){error.textContent='Enter an item name.';return}try{const res=await fetch('/items/quick-add',{method:'POST',headers:{'Content-Type':'application/x-www-form-urlencoded'},body:new URLSearchParams({name})});const data=await res.json();if(!res.ok||!data.ok){error.textContent=data.error||'Could not add item.';return}document.querySelectorAll('.product-select').forEach(sel=>{if(![...sel.options].some(o=>o.value===data.product.product_id)){const opt=new Option(data.product.name,data.product.product_id);opt.dataset.gst=data.product.gst||'0';sel.add(opt)}});const first=document.querySelector('#purchase-lines .product-select');if(first&&!first.value)first.value=data.product.product_id;if(first)bindRow(first.closest('.entry-row'));document.getElementById('quick-name').value='';hideQuickAdd()}catch(e){error.textContent='Could not connect to the application.'}}


/* Exchange workflow */
let exchangeOriginalItems=[];
function exchangeMoney(v){return '₹'+Number(v||0).toFixed(2)}
function escapeExchangeHtml(value){return String(value??'').replace(/[&<>"']/g,ch=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[ch]));}
function exchangeReturnOptions(selected=''){
 return '<option value="">Select returned product</option>'+exchangeOriginalItems.map(p=>`<option value="${escapeExchangeHtml(p.product_id)}" data-qty="${Number(p.available_qty)||0}" data-rate="${Number(p.rate)||0}" data-gst="${Number(p.gst_percent)||0}" ${String(p.product_id)===String(selected)?'selected':''}>${escapeExchangeHtml(p.product_name)}</option>`).join('');
}
function bindReturnExchangeRow(row){
 const select=row.querySelector('.return-product-select');
 select?.addEventListener('change',()=>{
  const o=select.selectedOptions[0];
  row.querySelector('.return-available').textContent=o?.dataset.qty||'—';
  row.querySelector('.return-rate').textContent=o?.dataset.rate?exchangeMoney(o.dataset.rate):'—';
  row.querySelector('.return-gst').textContent=o?.dataset.gst?o.dataset.gst+'%':'—';
 });
}
function bindReplacementExchangeRow(row){
 const select=row.querySelector('.replacement-product-select');
 const update=()=>{
  const o=select?.selectedOptions[0],q=Number(row.querySelector('[name="replacement_quantity[]"]')?.value||0),rate=Number(row.querySelector('[name="replacement_rate[]"]')?.value||0),gst=Number(o?.dataset.gst||0);
  row.querySelector('.replacement-available').textContent=o?.dataset.qty||'—';
  row.querySelector('.replacement-gst').textContent=o?gst+'%':'—';
  row.querySelector('.replacement-total').textContent=exchangeMoney(q*rate*(1+gst/100));
 };
 select?.addEventListener('change',update);
 row.querySelectorAll('input').forEach(i=>i.addEventListener('input',update));
 update();
}
function addExchangeLine(id,direction){
 const body=document.getElementById(id);if(!body)return;
 const row=body.querySelector('.entry-row').cloneNode(true);
 row.querySelectorAll('input').forEach(i=>i.value=i.name==='return_quantity[]'||i.name==='replacement_quantity[]'?'1':'0');
 const select=row.querySelector('select');if(select)select.selectedIndex=0;
 row.querySelectorAll('td').forEach((td,i)=>{if(i>0 && (td.classList.contains('return-available')||td.classList.contains('return-rate')||td.classList.contains('return-gst')||td.classList.contains('replacement-available')||td.classList.contains('replacement-gst')))td.textContent='—';if(td.classList.contains('replacement-total'))td.textContent='₹0.00'});
 body.appendChild(row);
 if(direction==='return'){select.disabled=false;row.querySelector('[name="return_quantity[]"]').disabled=false;row.querySelector('.icon-btn').disabled=false;select.innerHTML=exchangeReturnOptions();bindReturnExchangeRow(row)}else bindReplacementExchangeRow(row);
}
function removeExchangeLine(button){
 const body=button.closest('tbody');if(body.querySelectorAll('.entry-row').length>1)button.closest('tr').remove();
}
async function loadOriginalExchangeInvoice(){
 const invoice=document.getElementById('original-invoice-no')?.value.trim(),message=document.getElementById('original-invoice-message'),customer=document.getElementById('exchange-customer');
 if(!invoice){message.textContent='Enter the original invoice number first.';return}
 message.textContent='Loading original invoice…';
 try{
  const response=await fetch('/exchange/original-invoice?invoice_no='+encodeURIComponent(invoice));
  const data=await response.json();
  if(!response.ok||!data.ok){message.textContent=data.error||'Could not load invoice.';customer.value='';return}
  exchangeOriginalItems=data.invoice.items;customer.value=data.invoice.customer;
  document.querySelectorAll('#return-lines .entry-row').forEach((row,index)=>{
   const select=row.querySelector('.return-product-select');select.disabled=false;select.required=true;select.innerHTML=exchangeReturnOptions('');
   row.querySelector('[name="return_quantity[]"]').disabled=false;
   row.querySelector('.icon-btn').disabled=false;
   bindReturnExchangeRow(row);select.dispatchEvent(new Event('change'));
  });
  document.getElementById('add-return-line').disabled=false;
  message.textContent='Bill loaded: '+data.invoice.invoice_no+' · '+data.invoice.customer+' · '+data.invoice.items.length+' returnable product(s).';
 }catch(e){message.textContent='Could not connect to the application.'}
}
document.getElementById('load-original-invoice')?.addEventListener('click',loadOriginalExchangeInvoice);
document.getElementById('add-return-line')?.addEventListener('click',()=>addExchangeLine('return-lines','return'));
document.querySelectorAll('#replacement-lines .entry-row').forEach(bindReplacementExchangeRow);

const exchangeExtraInput=document.querySelector('[name="extra_amount"]');
const exchangeModeSelect=document.getElementById('exchange-payment-mode');
exchangeExtraInput?.addEventListener('input',()=>{
 if(Number(exchangeExtraInput.value)>0 && exchangeModeSelect?.value==='None')exchangeModeSelect.value='Cash';
 if(Number(exchangeExtraInput.value)===0 && exchangeModeSelect)exchangeModeSelect.value='None';
});
