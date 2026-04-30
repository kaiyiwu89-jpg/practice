# GP 到 nopCommerce 数据映射流程详解

## 一、GP (Great Plains) 数据源结构

### 1. GP 数据库表结构

#### **表：Items** (商品主表)
```sql
-- 查询示例
SELECT 
    [Item Number]          -- SKU/商品编号 (例如: "ABC123")
    [Item Description]    -- 商品描述 (例如: "Premium Coffee Beans")
    [Selling U Of M]       -- 销售单位 (例如: "EA", "CS", "PKG")
    [Item Type]            -- 商品类型 (例如: "Sales Inventory", "Non-Inventory")
FROM [Items]
WHERE [Item Number] = 'ABC123'
```

**返回数据示例：**
```
Item Number: "ABC123"
Item Description: "Premium Coffee Beans"
Selling U Of M: "EA"
Item Type: "Sales Inventory"
```

#### **视图：VIEW_ITEM_ADD** (商品附加信息视图)
```sql
-- 查询示例
SELECT 
    [Item Number]                    -- SKU
    [French Description]             -- 法语描述
    [Item Category (Reporting)]      -- 父分类 (例如: "Beverages")
    [Item Sub-Category (Reporting)]  -- 子分类 (例如: "Coffee")
    [SCC-14]                         -- GTIN条形码
FROM [VIEW_ITEM_ADD]
WHERE [Item Number] = 'ABC123'
```

**返回数据示例：**
```
Item Number: "ABC123"
French Description: "Grains de café premium"
Item Category (Reporting): "Beverages"
Item Sub-Category (Reporting): "Coffee"
SCC-14: "12345678901234"
```

#### **表：IV00108** (价格表)
```sql
-- 查询示例
SELECT 
    ITEMNMBR    -- 商品编号
    PRCLEVEL    -- 价格级别/角色 (例如: "SOBEYS", "COSTINE")
    CURNCYID    -- 货币代码 (例如: "CAD")
    UOMPRICE    -- 单价
FROM IV00108
WHERE ITEMNMBR = 'ABC123' AND PRCLEVEL = 'SOBEYS' AND CURNCYID = 'CAD'
```

**返回数据示例：**
```
ITEMNMBR: "ABC123"
PRCLEVEL: "SOBEYS"
CURNCYID: "CAD"
UOMPRICE: 29.99
```

---

## 二、完整映射流程

### 流程图概览

```
GP 系统                          nopCommerce 系统
  │                                    │
  ├─ Items 表                          │
  │   ├─ Item Number (SKU)            │
  │   ├─ Item Description             │
  │   ├─ Selling U Of M               │
  │   └─ Item Type                    │
  │                                    │
  ├─ VIEW_ITEM_ADD 视图               │
  │   ├─ French Description           │
  │   ├─ Item Category (父分类)       │
  │   ├─ Item Sub-Category (子分类)   │
  │   └─ SCC-14 (GTIN)                │
  │                                    │
  └─ IV00108 价格表                   │
      ├─ PRCLEVEL (角色)              │
      └─ UOMPRICE (价格)              │
                                      │
                                      ▼
                              1. Product 表
                              2. Category 表
                              3. Product_Category_Mapping
                              4. StoreMapping
                              5. AclRecord
                              6. UrlRecord
                              7. TierPrice
```

---

## 三、逐步映射实现

### 步骤 1: 获取商品基本信息 (GP → 内存)

**代码位置：** `main.py:270-271`

```python
# 从 nopCommerce 查询商品是否已存在
pid = get_nop_item_id(db=conn_mysql, sku=item)
# 返回: 商品ID (如果存在) 或 -1 (如果不存在)

# 从 GP 获取商品基本信息
r = get_gp_item_header(item)
# 返回元组: (Name, UOM, Active)
# r[0] = "Premium Coffee Beans" (商品描述)
# r[1] = "EA" (销售单位)
# r[2] = 1 或 0 (1=销售库存类型, 0=其他类型)
```

**GP SQL 查询：**
```sql
SELECT 
    rtrim([Item Description]) as [Name],           -- r[0]
    ([Selling U Of M]) as UOM,                      -- r[1]
    CASE 
        WHEN [Item Type]='Sales Inventory' THEN 1 
        ELSE 0 
    END as Active                                    -- r[2]
FROM [Items] 
WHERE [Item Number]='ABC123'
```

**数据映射：**
```
GP 字段                    →  Python变量     →  用途
─────────────────────────────────────────────────────
Item Description          →  r[0]          →  商品名称
Selling U Of M            →  r[1]          →  单位
Item Type                 →  r[2]          →  是否激活
```

---

### 步骤 2: 创建/检查商品 (nopCommerce)

**代码位置：** `main.py:272-274`

```python
if pid == -1:  # 商品不存在
    # 创建新商品，名称格式: "商品描述-单位"
    nop_append_product(
        Name=f"{r[0]}-{r[1]}",  # "Premium Coffee Beans-EA"
        Sku=item                 # "ABC123"
    )
    # 重新获取商品ID
    pid = get_nop_item_id(db=conn_mysql, sku=item)
```

**nopCommerce SQL 插入：**
```sql
INSERT INTO nopcommerce.Product (
    Name, Sku, ProductTypeId, VisibleIndividually,
    SubjectToAcl, LimitedToStores, Published, ...
) VALUES (
    'Premium Coffee Beans-EA',  -- Name
    'ABC123',                    -- Sku
    5,                           -- ProductTypeId (简单商品)
    1,                           -- VisibleIndividually
    1,                           -- SubjectToAcl (需要权限控制)
    1,                           -- LimitedToStores (限制商店)
    0,                           -- Published (初始未发布)
    ...
)
```

**数据映射：**
```
GP 数据                    →  nopCommerce 字段
─────────────────────────────────────────────
r[0] + "-" + r[1]         →  Product.Name
item (SKU)                →  Product.Sku
(默认值)                   →  Product.ProductTypeId = 5
(默认值)                   →  Product.Published = 0
```

---

### 步骤 3: 处理商品发布状态

**代码位置：** `main.py:276-277`

```python
if r[0][2] == 0:  # 注意：这里应该是 r[2]，代码可能有误
    # 如果商品类型不是"销售库存"，取消发布
    nop_unpublish_product(db=conn_mysql, Id=pid)
```

**nopCommerce SQL 更新：**
```sql
UPDATE Product 
SET Published = 0 
WHERE Id = 12345
```

**数据映射：**
```
GP 数据                    →  nopCommerce 字段
─────────────────────────────────────────────
r[2] = 0 (非销售库存)     →  Product.Published = 0
r[2] = 1 (销售库存)       →  Product.Published 保持原值
```

---

### 步骤 4: 生成 SEO 友好 URL

**代码位置：** `main.py:279-280`

```python
# 生成 SEO 友好的 URL slug
Slug = get_sename(f"{r[0]}-{r[1]}")
# 输入: "Premium Coffee Beans-EA"
# 输出: "premium-coffee-beans-ea"

# 保存到 UrlRecord 表
nop_append_product_sename(db=conn_mysql, EntityId=pid, Slug=Slug)
```

**get_sename 函数处理流程：**
```python
def get_sename(text):
    seo_name = text.lower()                    # 转小写
    seo_name = seo_name.strip(" ")             # 去除首尾空格
    seo_name = re.sub(r"\s+", "-", seo_name)   # 空格替换为连字符
    seo_name = re.sub(r"[^a-z0-9-]", "", seo_name)  # 移除特殊字符
    seo_name = re.sub(r"-{2,}", "-", seo_name)      # 合并多个连字符
    return seo_name
```

**示例转换：**
```
输入: "Premium Coffee Beans-EA"
  ↓ 转小写
"premium coffee beans-ea"
  ↓ 空格替换为连字符
"premium-coffee-beans-ea"
  ↓ 移除特殊字符 (无)
"premium-coffee-beans-ea"
  ↓ 合并连字符 (无)
"premium-coffee-beans-ea"  ← 最终输出
```

**nopCommerce SQL 插入：**
```sql
INSERT INTO UrlRecord (
    EntityName, Slug, EntityId, IsActive, LanguageId
) VALUES (
    'Product', 
    'premium-coffee-beans-ea', 
    12345, 
    1, 
    0
)
```

**数据映射：**
```
GP 数据                    →  nopCommerce 字段
─────────────────────────────────────────────
r[0] + "-" + r[1]         →  UrlRecord.Slug
                           (经过 SEO 优化处理)
```

---

### 步骤 5: 商品商店映射

**代码位置：** `main.py:281`

```python
# 将商品映射到特定商店
nop_append_product_mapping(db=conn_mysql, store=store_id, entity=pid)
```

**nopCommerce SQL 插入：**
```sql
INSERT INTO StoreMapping (
    EntityName, StoreId, EntityId
) VALUES (
    'Product', 
    1,        -- store_id (例如: "Conglom Inc. (B2B)" 的ID)
    12345     -- pid (商品ID)
)
```

**数据映射：**
```
全局变量                    →  nopCommerce 字段
─────────────────────────────────────────────
store_id                   →  StoreMapping.StoreId
pid                        →  StoreMapping.EntityId
'Product'                  →  StoreMapping.EntityName
```

---

### 步骤 6: 设置访问控制列表 (ACL)

**代码位置：** `main.py:282`

```python
# 设置商品的访问权限（哪些角色可以访问）
nop_append_acl(db=conn_mysql, EntityName='Product', role=role_id, EntityId=pid)
```

**nopCommerce SQL 插入：**
```sql
INSERT INTO AclRecord (
    EntityName, CustomerRoleId, EntityId
) VALUES (
    'Product', 
    5,        -- role_id (例如: "SOBEYS" 角色的ID)
    12345     -- pid (商品ID)
)
```

**数据映射：**
```
全局变量                    →  nopCommerce 字段
─────────────────────────────────────────────
role_id                    →  AclRecord.CustomerRoleId
pid                        →  AclRecord.EntityId
'Product'                  →  AclRecord.EntityName
```

---

### 步骤 7: 获取商品分类信息 (GP)

**代码位置：** `main.py:284`

```python
# 从 GP 获取商品的分类信息
ia = get_gp_item_add(item)
# 返回元组: (FR_Name, Cat_Parent, Cat_Child, GTIN)
# ia[0] = "Grains de café premium" (法语描述)
# ia[1] = "Beverages" (父分类)
# ia[2] = "Coffee" (子分类)
# ia[3] = "12345678901234" (GTIN)
```

**GP SQL 查询：**
```sql
SELECT 
    rtrim([French Description]) as [FR_Name],                    -- ia[0]
    rtrim([Item Category (Reporting)]) as Cat_Parent,            -- ia[1]
    rtrim([Item Sub-Category (Reporting)]) as Cat_Child,          -- ia[2]
    rtrim([SCC-14]) as GTIN                                       -- ia[3]
FROM [VIEW_ITEM_ADD] 
WHERE [Item Number]='ABC123'
```

**数据映射：**
```
GP 字段                    →  Python变量     →  用途
─────────────────────────────────────────────────────
French Description        →  ia[0]         →  (未使用)
Item Category             →  ia[1]         →  父分类名称
Item Sub-Category         →  ia[2]         →  子分类名称
SCC-14                    →  ia[3]         →  (未使用)
```

---

### 步骤 8: 获取/创建父分类

**代码位置：** `main.py:285`

```python
# 查找父分类ID (ParentId=0 表示顶级分类)
pcat_id = get_nop_category_id(db=conn_mysql, ParentId=0, name=ia[1])
# 如果不存在返回 -1
```

**nopCommerce SQL 查询：**
```sql
SELECT Id 
FROM Category 
WHERE Name='Beverages' AND ParentCategoryId=0
```

**如果分类不存在，会在 process_categories() 中创建：**
```sql
INSERT INTO Category (
    Name, ParentCategoryId, Published, SubjectToAcl, ...
) VALUES (
    'Beverages', 
    0,        -- ParentCategoryId=0 表示顶级分类
    1,        -- Published
    1,        -- SubjectToAcl
    ...
)
```

**数据映射：**
```
GP 数据                    →  nopCommerce 字段
─────────────────────────────────────────────
ia[1] = "Beverages"       →  Category.Name
ParentId=0                →  Category.ParentCategoryId = 0
```

---

### 步骤 9: 获取/创建子分类

**代码位置：** `main.py:286`

```python
# 查找子分类ID (ParentId=pcat_id 表示属于父分类)
ccat_id = get_nop_category_id(db=conn_mysql, ParentId=pcat_id, name=ia[2])
# 如果不存在返回 -1
```

**nopCommerce SQL 查询：**
```sql
SELECT Id 
FROM Category 
WHERE Name='Coffee' AND ParentCategoryId=10  -- 10 是父分类 "Beverages" 的ID
```

**如果分类不存在，会在 process_categories() 中创建：**
```sql
INSERT INTO Category (
    Name, ParentCategoryId, Published, SubjectToAcl, ...
) VALUES (
    'Coffee', 
    10,       -- ParentCategoryId=10 (父分类ID)
    1,        -- Published
    1,        -- SubjectToAcl
    ...
)
```

**数据映射：**
```
GP 数据                    →  nopCommerce 字段
─────────────────────────────────────────────
ia[2] = "Coffee"          →  Category.Name
pcat_id                   →  Category.ParentCategoryId
```

---

### 步骤 10: 分配商品到分类

**代码位置：** `main.py:287`

```python
# 将商品分配到子分类
nop_update_product_category(db=conn_mysql, CategoryId=ccat_id, ProductId=pid)
```

**nopCommerce SQL 插入/更新：**
```sql
-- 如果映射不存在，插入新记录
INSERT INTO Product_Category_Mapping (
    CategoryId, ProductId, IsFeaturedProduct, DisplayOrder
) VALUES (
    25,        -- ccat_id (子分类 "Coffee" 的ID)
    12345,     -- pid (商品ID)
    0,         -- IsFeaturedProduct
    1          -- DisplayOrder
)

-- 如果映射已存在，更新分类
UPDATE Product_Category_Mapping 
SET CategoryId = 25 
WHERE ProductId = 12345
```

**数据映射：**
```
nopCommerce 数据           →  nopCommerce 字段
─────────────────────────────────────────────
ccat_id                    →  Product_Category_Mapping.CategoryId
pid                        →  Product_Category_Mapping.ProductId
```

---

## 四、价格映射流程 (process_pricing)

**代码位置：** `main.py:369-377`

### 步骤 11: 获取价格并更新

```python
# 从 GP 获取价格
p = get_gp_price(db=conn_gp, Role=RoleName, Item=item)
# 返回: 价格数值 (例如: 29.99) 或 0 (如果不存在)

# 更新 nopCommerce 价格
nop_update_pricing(
    db=conn_mysql,
    CustomerRoleId=RoleId,      # 角色ID
    ProductId=get_nop_item_id(db=conn_mysql, sku=item),
    StoreId=StoreId,            # 商店ID
    Price=p                     # 价格
)
```

**GP SQL 查询：**
```sql
SELECT UOMPRICE 
FROM IV00108 
WHERE CURNCYID='CAD' 
  AND PRCLEVEL='SOBEYS' 
  AND ITEMNMBR='ABC123'
```

**nopCommerce SQL 插入/更新：**
```sql
-- 如果价格记录不存在
INSERT INTO TierPrice (
    CustomerRoleId, ProductId, StoreId, Quantity, Price
) VALUES (
    5,        -- RoleId (SOBEYS 角色ID)
    12345,    -- ProductId
    1,        -- StoreId
    0,        -- Quantity (0 表示基础价格)
    29.99     -- Price
)

-- 如果价格记录已存在
UPDATE TierPrice 
SET Price = 29.99 
WHERE CustomerRoleId = 5 AND ProductId = 12345 AND StoreId = 1
```

**数据映射：**
```
GP 数据                    →  nopCommerce 字段
─────────────────────────────────────────────
UOMPRICE                   →  TierPrice.Price
PRCLEVEL                   →  TierPrice.CustomerRoleId
ITEMNMBR                   →  TierPrice.ProductId (通过SKU查找)
StoreId                    →  TierPrice.StoreId
```

---

## 五、完整数据映射表

### GP → nopCommerce 字段映射总览

| GP 表/视图 | GP 字段 | nopCommerce 表 | nopCommerce 字段 | 转换逻辑 |
|-----------|---------|---------------|-----------------|---------|
| Items | Item Number | Product | Sku | 直接映射 |
| Items | Item Description | Product | Name | 与 UOM 拼接: `{Description}-{UOM}` |
| Items | Selling U Of M | Product | Name | 与 Description 拼接 |
| Items | Item Type | Product | Published | `Sales Inventory` → 1, 其他 → 0 |
| VIEW_ITEM_ADD | Item Category | Category | Name | 父分类 (ParentId=0) |
| VIEW_ITEM_ADD | Item Sub-Category | Category | Name | 子分类 (ParentId=父分类ID) |
| VIEW_ITEM_ADD | Item Category + Sub-Category | Product_Category_Mapping | CategoryId | 映射到子分类 |
| Items | Item Description + UOM | UrlRecord | Slug | SEO 优化处理 |
| - | store_id (全局变量) | StoreMapping | StoreId | 直接映射 |
| - | role_id (全局变量) | AclRecord | CustomerRoleId | 直接映射 |
| IV00108 | UOMPRICE | TierPrice | Price | 直接映射 |
| IV00108 | PRCLEVEL | TierPrice | CustomerRoleId | 通过角色名称查找ID |

---

## 六、关键代码位置索引

| 功能 | 文件 | 行号 |
|------|------|------|
| 获取 GP 商品基本信息 | main.py | 50-55 |
| 获取 GP 商品分类信息 | main.py | 58-63 |
| 获取 GP 价格 | gp_lib.py | 23-31 |
| 创建 nopCommerce 商品 | main.py | 66-194 |
| 处理商品映射流程 | main.py | 267-287 |
| 处理分类映射流程 | main.py | 204-225 |
| 处理价格映射流程 | main.py | 369-377 |
| 生成 SEO URL | main.py | 324-330 |
| nopCommerce 数据库操作 | nop_lib.py | 全部 |

---

## 七、注意事项

### 1. 代码潜在问题

**第 273 行：**
```python
# 当前代码（可能有误）
nop_append_product(Name=f"{r[0][0]}-{r[0][1]}", Sku=item)

# 应该是
nop_append_product(Name=f"{r[0]}-{r[1]}", Sku=item)
```

**第 276 行：**
```python
# 当前代码（可能有误）
if r[0][2] == 0:

# 应该是
if r[2] == 0:
```

### 2. 数据依赖关系

- 分类必须在商品之前处理（`process_categories` 在 `process_items` 之前调用）
- 商品必须先创建，才能设置分类映射
- 价格更新在商品创建之后进行

### 3. 事务处理

- 所有操作使用 `autocommit=True`，每个 SQL 语句立即提交
- 如果中间步骤失败，已执行的操作不会回滚

---

## 八、执行顺序

```
1. 获取商店ID和角色ID
   ↓
2. 获取GP商品列表
   ↓
3. 获取GP分类列表
   ↓
4. process_categories() - 创建分类
   ↓
5. process_items() - 创建/更新商品
   ↓
6. process_pricing() - 更新价格
   ↓
7. process_images() - 处理图片（可选）
   ↓
8. process_unpublish_products() - 处理未发布商品
```

