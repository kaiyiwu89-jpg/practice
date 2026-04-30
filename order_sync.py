import logging

# logging 配置
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(message)s",
    handlers=[
        logging.FileHandler("order_sync.log"),
        logging.StreamHandler()
    ]
)

logger = logging.getLogger(__name__)

MOCK_ORDERS = [
    {"id": 1001, "customer": "Acme Corp", "amount": 500.00, "status": "pending"},
    {"id": 1002, "customer": "Beta Ltd", "amount": 0, "status": "pending"},
    {"id": 1003, "customer": "Gamma Inc", "amount": 1200.00, "status": "pending"},
]

def process_order(order):
    logger.info("Processing order %d for %s", order["id"], order["customer"])
    
    # 模拟一个业务规则：金额不能是 0
    if order["amount"] <= 0:
        logger.warning("Order %d has invalid amount: %s", order["id"], order["amount"])
        return False
    
    # 模拟处理成功
    logger.info("Order %d completed successfully. Amount: $%.2f", order["id"], order["amount"])
    return True

def main():
    logger.info("=== Order sync started ===")
    
    success = 0
    failed = 0
    
    for order in MOCK_ORDERS:
        result = process_order(order)
        if result:
            success += 1
        else:
            failed += 1
    
    logger.info("=== Sync complete. Success: %d, Failed: %d ===", success, failed)

if __name__ == "__main__":
    main()