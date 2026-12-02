import tempfile
import unittest
from pathlib import Path
import app as inventory

class InventoryPaymentTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory()
        self.old_files=inventory.FILES
        inventory.FILES={k:Path(self.tmp.name)/f'{k}.csv' for k in inventory.FIELDS}
        inventory.ensure_files()
        inventory.app.config.update(TESTING=True)
        self.client=inventory.app.test_client()
    def tearDown(self):
        inventory.FILES=self.old_files
        self.tmp.cleanup()
    def post_purchase(self, invoice='P-1', mode='Cash'):
        return self.client.post('/purchase',data={
            'invoice_no':invoice,'vendor':'Vendor A','invoice_date':'2026-11-21','payment_mode':mode,
            'product_id[]':'1','quantity[]':'10','rate[]':'100','gst_percent[]':'5'})
    def test_credit_purchase_and_full_completion(self):
        inventory.create_product('Paper')
        response=self.post_purchase(mode='Credit')
        self.assertEqual(response.status_code,302)
        payments=inventory.read_rows('payments')
        self.assertEqual(payments[0]['status'],'pending')
        self.assertEqual(float(payments[0]['amount']),1050.0)
        response=self.client.post('/payments/purchase/1/complete',data={'settlement_mode':'UPI','completion_remark':'UTR 123456'})
        self.assertEqual(response.status_code,302)
        payment=inventory.read_rows('payments')[0]
        self.assertEqual(payment['status'],'completed')
        self.assertEqual(payment['completion_remark'],'UTR 123456')
        self.assertEqual(payment['settlement_mode'],'UPI')
        self.assertTrue(payment['completed_at'])
        self.assertEqual(float(inventory.stock_data()[0]['quantity']),10.0)
    def test_cash_purchase_is_immediately_completed(self):
        inventory.create_product('Paper')
        self.post_purchase(mode='UPI')
        payment=inventory.read_rows('payments')[0]
        self.assertEqual(payment['status'],'completed')
        self.assertTrue(payment['completed_at'])
    def test_duplicate_completion_does_not_change_record(self):
        inventory.create_product('Paper')
        self.post_purchase(mode='Credit')
        self.client.post('/payments/purchase/1/complete',data={'settlement_mode':'Cash','completion_remark':'paid'})
        first=inventory.read_rows('payments')[0]['completed_at']
        self.client.post('/payments/purchase/1/complete',data={'settlement_mode':'UPI','completion_remark':'again'})
        payment=inventory.read_rows('payments')[0]
        self.assertEqual(payment['completed_at'],first)
        self.assertEqual(payment['completion_remark'],'paid')

    def test_cash_and_upi_invoices_do_not_appear_in_pending_payment_history(self):
        inventory.create_product('Paper')
        self.post_purchase(invoice='P-CASH', mode='Cash')
        self.post_purchase(invoice='P-UPI', mode='UPI')
        response=self.client.get('/payments/purchase')
        self.assertEqual(response.status_code,200)
        self.assertNotIn(b'P-CASH',response.data)
        self.assertNotIn(b'P-UPI',response.data)

    def test_completed_credit_remains_in_payment_history_with_settlement_method(self):
        inventory.create_product('Paper')
        self.post_purchase(mode='Credit')
        self.client.post('/payments/purchase/1/complete',data={'settlement_mode':'Cash','completion_remark':'cash received'})
        response=self.client.get('/payments/purchase?status=completed')
        self.assertIn(b'P-1',response.data)
        self.assertIn(b'Cash',response.data)
        self.assertIn(b'cash received',response.data)

    def test_completion_requires_cash_or_upi(self):
        inventory.create_product('Paper')
        self.post_purchase(mode='Credit')
        self.client.post('/payments/purchase/1/complete',data={'completion_remark':'no method'})
        payment=inventory.read_rows('payments')[0]
        self.assertEqual(payment['status'],'pending')


    def test_sales_pending_list_contains_only_credit_invoices(self):
        inventory.create_product('Paper')
        self.post_purchase(invoice='P-1', mode='Cash')
        response=self.client.post('/sell',data={
            'invoice_no':'S-CASH','customer':'Customer A','invoice_date':'2026-11-21','payment_mode':'Cash',
            'product_id[]':'1','quantity[]':'1','rate[]':'150'})
        self.assertEqual(response.status_code,302)
        self.client.post('/sell',data={
            'invoice_no':'S-CREDIT','customer':'Customer A','invoice_date':'2026-11-21','payment_mode':'Credit',
            'product_id[]':'1','quantity[]':'1','rate[]':'150'})
        response=self.client.get('/payments/sell')
        self.assertIn(b'S-CREDIT',response.data)
        self.assertNotIn(b'S-CASH',response.data)

    def test_items_list_has_print_action(self):
        response=self.client.get('/items')
        self.assertIn(b'Print Item List',response.data)

    def test_pending_page_and_logs_render(self):
        inventory.create_product('Paper')
        self.post_purchase(mode='Credit')
        self.assertEqual(self.client.get('/payments/purchase').status_code,200)
        self.assertEqual(self.client.get('/logs/purchase').status_code,200)


    def test_exchange_returns_and_replacements_update_stock_and_manual_amount(self):
        inventory.create_product('Paper')
        self.post_purchase(mode='Cash')
        self.client.post('/sell',data={
            'invoice_no':'S-ORIG','customer':'Customer A','invoice_date':'2026-11-21','payment_mode':'Cash',
            'product_id[]':'1','quantity[]':'3','rate[]':'150'})
        inventory.create_product('Notebook')
        self.client.post('/purchase',data={
            'invoice_no':'P-2','vendor':'Vendor A','invoice_date':'2026-11-21','payment_mode':'Cash',
            'product_id[]':'2','quantity[]':'5','rate[]':'50','gst_percent[]':'0'})
        response=self.client.post('/exchange',data={
            'original_invoice_no':'S-ORIG','exchange_date':'2026-11-22','extra_amount':'250',
            'payment_mode':'UPI','remarks':'manual difference',
            'return_product_id[]':'1','return_quantity[]':'1',
            'replacement_product_id[]':'2','replacement_quantity[]':'2','replacement_rate[]':'100'})
        self.assertEqual(response.status_code,302)
        stock={x['product']:x['quantity'] for x in inventory.stock_data()}
        self.assertEqual(stock['Paper'],8.0)  # 10 purchased - 3 sold + 1 returned
        self.assertEqual(stock['Notebook'],3.0)  # 5 purchased - 2 replacement units
        exchange=inventory.read_rows('exchanges')[0]
        self.assertEqual(exchange['original_invoice_no'],'S-ORIG')
        self.assertEqual(float(exchange['extra_amount']),250.0)
        self.assertEqual(exchange['payment_mode'],'UPI')
        self.assertEqual(len(inventory.read_rows('exchange_lines')),2)

    def test_exchange_credit_creates_exchange_pending_payment(self):
        inventory.create_product('Paper')
        self.post_purchase(mode='Cash')
        self.client.post('/sell',data={
            'invoice_no':'S-ORIG','customer':'Customer A','invoice_date':'2026-11-21','payment_mode':'Cash',
            'product_id[]':'1','quantity[]':'2','rate[]':'150'})
        inventory.create_product('Notebook')
        self.client.post('/purchase',data={
            'invoice_no':'P-2','vendor':'Vendor A','invoice_date':'2026-11-21','payment_mode':'Cash',
            'product_id[]':'2','quantity[]':'5','rate[]':'50','gst_percent[]':'0'})
        self.client.post('/exchange',data={
            'original_invoice_no':'S-ORIG','exchange_date':'2026-11-22','extra_amount':'100',
            'payment_mode':'Credit','return_product_id[]':'1','return_quantity[]':'1',
            'replacement_product_id[]':'2','replacement_quantity[]':'1','replacement_rate[]':'100'})
        payments=inventory.read_rows('payments')
        exchange_payment=next(x for x in payments if x['kind']=='exchange')
        self.assertEqual(exchange_payment['status'],'pending')
        response=self.client.get('/payments/exchange')
        self.assertEqual(response.status_code,200)
        self.assertIn(b'EX-00001',response.data)

    def test_exchange_rejects_return_quantity_above_original_bill(self):
        inventory.create_product('Paper')
        self.post_purchase(mode='Cash')
        self.client.post('/sell',data={
            'invoice_no':'S-ORIG','customer':'Customer A','invoice_date':'2026-11-21','payment_mode':'Cash',
            'product_id[]':'1','quantity[]':'2','rate[]':'150'})
        inventory.create_product('Notebook')
        before=inventory.stock_data()
        self.client.post('/exchange',data={
            'original_invoice_no':'S-ORIG','exchange_date':'2026-11-22','extra_amount':'0',
            'payment_mode':'None','return_product_id[]':'1','return_quantity[]':'3',
            'replacement_product_id[]':'2','replacement_quantity[]':'1','replacement_rate[]':'100'})
        self.assertEqual(inventory.read_rows('exchanges'),[])
        self.assertEqual(inventory.stock_data(),before)

    def test_exchange_register_prints_and_filters(self):
        response=self.client.get('/exchanges')
        self.assertEqual(response.status_code,200)
        self.assertIn(b'Print Current View',response.data)

if __name__=='__main__': unittest.main()
