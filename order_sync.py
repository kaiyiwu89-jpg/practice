import logging
import time
import random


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

def process_order_with_retry(order, max_retries=3, delay=2):
    order_id = order["id"]

    if is_already_processed(order_id):
        logger.info("Order %d has already been processed.", order_id)
        return True

    for attempt in range(1, max_retries + 1):
        try:
            result = process_order(order)
            if result:
                mark_as_processed(order_id)
            return result
        
        except ConnectionError as e:
            logger.warning(
                "Order %d - attempt %d/%d failed: %s",
                order["id"], attempt, max_retries, str(e)
            )
            
            if attempt < max_retries:
                logger.info("Retrying in %d seconds...", delay)
                time.sleep(delay)
            else:
                logger.error("Order %d - all %d attempts failed", order["id"], max_retries)
                return False
            
processed_orders = set()

MOCK_ORDERS = [
    {"id": 1001, "customer": "Acme Corp", "amount": 500.00, "status": "pending"},
    {"id": 1002, "customer": "Beta Ltd", "amount": 0, "status": "pending"},
    {"id": 1003, "customer": None, "amount": 1200.00, "status": "pending"},
    {"id": 1004, "customer": "Delta Co", "amount": "not-a-number", "status": "pending"},
    {"id": 1005, "customer": "Echo Ltd", "amount": 300.00},  # 没有 status 字段
]

def is_already_processed(order_id):
    return order_id in processed_orders

def mark_as_processed(order_id):
    processed_orders.add(order_id)
    logger.info("Order %d marked as processed", order_id)

def process_order(order):
    logger.info("Processing order %d for %s", order["id"], order["customer"])
    
    # 模拟一个业务规则：金额不能是 0
    try:
        if random.random() < 0.5:  # 50% 概率模拟网络故障
           raise ConnectionError("Database connection timeout")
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

    except ConnectionError:
        raise  # 不处理，直接往上抛给 retry 函数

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
    
    for run in range(1, 3):
        logger.info("--- Run %d ---", run)
        for order in MOCK_ORDERS:
            result = process_order_with_retry(order)
            if result:
                success += 1
            else:
                failed += 1
    logger.info("=== Sync complete. Success: %d, Failed: %d ===", success, failed)

if __name__ == "__main__":
    main()