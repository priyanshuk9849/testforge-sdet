"""Small route specimen for static analysis; the HTTP fixtures implement these routes."""
from fastapi import FastAPI
app=FastAPI()
@app.get('/health')
def health(): return {'ok':True}
@app.get('/products')
def products(): return [{'id':1,'name':'Notebook'}]
@app.get('/orders')
def orders(): return {'orders':[]}
@app.get('/orders/{order_id}')
def order(order_id:int):return {'id':order_id}
@app.post('/orders')
def create_order():return {'created':True}
