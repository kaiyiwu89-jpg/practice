from fastapi import Depends, FastAPI
from order_sync import process_order_with_retry, processed_orders
from fastapi import FastAPI, Header, HTTPException

API_KEY = "my-secret-key-123"  # 真实场景这个放在环境变量里，不硬编码

def verify_api_key(x_api_key: str = Header(...)):
    if x_api_key != API_KEY:
        raise HTTPException(status_code=401, detail="Invalid API key")
    
app = FastAPI()

@app.get("/")
def root():
    return {"message": "Order Sync API is running"}

@app.post("/orders/{order_id}/process")
def process_single_order(order_id: int, api_key: str = Depends(verify_api_key)):
    # 模拟根据 order_id 找到订单
    MOCK_ORDERS = [
        {"id": 1001, "customer": "Acme Corp", "amount": 500.00, "status": "pending"},
        {"id": 1002, "customer": "Beta Ltd", "amount": 0, "status": "pending"},
        {"id": 1003, "customer": None, "amount": 1200.00, "status": "pending"},
        {"id": 1004, "customer": "Delta Co", "amount": "not-a-number", "status": "pending"},
        {"id": 1005, "customer": "Echo Ltd", "amount": 300.00},
    ]
    
    order = next((o for o in MOCK_ORDERS if o["id"] == order_id), None)
    
    if order is None:
        return {"success": False, "message": f"Order {order_id} not found"}
    
    result = process_order_with_retry(order)
    
    return {
        "success": result,
        "order_id": order_id,
        "already_processed": order_id in processed_orders
    }

@app.get("/orders/processed")
def get_processed_orders():
    return {"processed_order_ids": list(processed_orders)}