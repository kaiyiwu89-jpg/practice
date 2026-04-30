import logging

# logging 配置
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(message)s",
    handlers=[
        logging.FileHandler("order_sync.log"),
        logging.StreamHandler() #输出到控制台
    ]
)

logger = logging.getLogger(__name__)

MOCK_ORDERS = [
    {"id": 1001, "customer": "Acme Corp", "amount": 500.00, "status": "pending"},
    {"id": 1002, "customer": "Beta Ltd", "amount": 0, "status": "pending"},
    {"id": 1003, "customer": None, "amount": 1200.00, "status": "pending"},
    {"id": 1004, "customer": "Delta Co", "amount": "not-a-number", "status": "pending"},
    {"id": 1005, "customer": "Echo Ltd", "amount": 300.00},  # 没有 status 字段
]

def process_order(order):
    logger.info("Processing order %d for %s", order["id"], order["customer"])
    
    # 模拟一个业务规则：金额不能是 0
    try:
        # 场景1：customer 是 None
        if order["customer"] is None:
            raise ValueError("Customer name is missing")
        
        # 场景2：amount 不是数字
        amount = float(order["amount"])
        
        # 场景3：amount 是 0 或负数
        if amount <= 0:
            logger.warning("Order %d has invalid amount: %s", order["id"], order["amount"])
            return False
        
        # 场景4：status 字段不存在
        status = order["status"]
        
        logger.info("Order %d completed. Amount: $%.2f, Status: %s", order["id"], amount, status)
        return True

    except ValueError as e:
        logger.error("Order %d - validation error: %s", order["id"], str(e))
        return False
    
    except KeyError as e:
        logger.error("Order %d - missing field: %s", order["id"], str(e))
        return False

    except Exception as e:
        logger.critical("Order %d - unexpected error: %s", order["id"], str(e))
        return False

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