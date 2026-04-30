# GP 到 nopCommerce 映射函数详解（SQL 小白版）

## 📌 关于 "mapping" 关键词

**答案：不是所有映射函数都有 "mapping" 关键词！**

### 有 "mapping" 的函数（3个）：
- `nop_append_store_mapping` - 商店映射
- `nop_append_product_mapping` - 商品商店映射
- `nop_append_picture_mapping` - 图片商品映射

### 没有 "mapping" 但也是映射的函数：
- `nop_append_product` - 创建商品（主数据）
- `nop_append_category` - 创建分类
- `nop_append_acl` - 权限映射
- `nop_append_sename` - SEO URL映射
- `nop_update_product_category` - 商品分类映射
- `nop_update_pricing` - 价格映射

---

## 📚 SQL 基础知识（小白必读）

在理解函数之前，先了解4种基本的SQL操作：

### 1. SELECT（查询）- "找东西"
```sql
SELECT 列名 FROM 表名 WHERE 条件;
```
**作用：** 从数据库里查找数据，**不会改变数据**

**例子：**
```sql
-- 查找商品ID
SELECT Id FROM Product WHERE sku='ABC123';
```
**翻译：** 从 Product 表里，找出 sku 等于 'ABC123' 的商品的 Id

---

### 2. INSERT（插入）- "添加新记录"
```sql
INSERT INTO 表名 (列1, 列2, 列3) VALUES (值1, 值2, 值3);
```
**作用：** 在数据库里**添加一条新记录**

**例子：**
```sql
-- 添加新商品
INSERT INTO Product (Name, Sku) VALUES ('咖啡豆', 'ABC123');
```
**翻译：** 在 Product 表里添加一条新记录，Name 是 '咖啡豆'，Sku 是 'ABC123'

---

### 3. UPDATE（更新）- "修改已有记录"
```sql
UPDATE 表名 SET 列名=新值 WHERE 条件;
```
**作用：** **修改**数据库里已有的记录

**例子：**
```sql
-- 取消发布商品
UPDATE Product SET Published=0 WHERE Id=123;
```
**翻译：** 把 Product 表里 Id 等于 123 的商品的 Published 改成 0（未发布）

---

### 4. DELETE（删除）- "删除记录"
```sql
DELETE FROM 表名 WHERE 条件;
```
**作用：** **删除**数据库里的记录

**例子：**
```sql
-- 删除价格记录
DELETE FROM TierPrice WHERE ProductId=123;
```
**翻译：** 删除 TierPrice 表里 ProductId 等于 123 的所有记录

---

## 🔍 函数命名规律

### 函数名格式：`动作_系统_对象`

| 前缀 | 含义 | 例子 |
|------|------|------|
| `get_gp_` | 从 GP 系统**读取**数据 | `get_gp_item_header` |
| `get_nop_` | 从 nopCommerce **读取**数据 | `get_nop_item_id` |
| `nop_append_` | 在 nopCommerce **添加**数据 | `nop_append_product` |
| `nop_update_` | 在 nopCommerce **更新**数据 | `nop_update_pricing` |
| `nop_delete_` | 在 nopCommerce **删除**数据 | `nop_delete_pricing` |

---

## 📋 所有映射相关函数详解

### 一、从 GP 读取数据的函数（get_gp_）

#### 1. `get_gp_item_header(item)` 
**位置：** `main.py:50-55`

**作用：** 从 GP 系统读取商品的基本信息

**SQL 操作：** SELECT（查询）

**代码：**
```python
def get_gp_item_header(item):
    sql = f"select rtrim([Item Description]) as [Name],
                  ([Selling U Of M]) as UOM,
                  case when [Item Type]='Sales Inventory' then 1 else 0 end as Active
           FROM [Items]
           where [Item Number]='{item}'"
    csr = conn_gp.cursor()
    csr.execute(sql)
    rows = csr.fetchone()
    return rows
```

**SQL 小白解释：**
- **做什么：** 从 GP 的 Items 表里查找商品信息
- **找什么：** 商品描述、销售单位、是否激活
- **怎么找：** 用商品编号（Item Number）来找
- **返回什么：** 一个包含3个值的元组：`(商品描述, 单位, 是否激活)`

**例子：**
```
输入：item = "ABC123"
SQL执行：SELECT ... WHERE [Item Number]='ABC123'
返回：("Premium Coffee Beans", "EA", 1)
      ↑商品描述          ↑单位  ↑激活状态
```

---

#### 2. `get_gp_item_add(item)`
**位置：** `main.py:58-63`

**作用：** 从 GP 系统读取商品的附加信息（分类、GTIN等）

**SQL 操作：** SELECT（查询）

**代码：**
```python
def get_gp_item_add(item):
    sql = f"select rtrim([French Description]) as [FR_Name],
                  rtrim([Item Category (Reporting)]) as Cat_Parent,
                  rtrim([Item Sub-Category (Reporting)]) as Cat_Child,
                  rtrim([SCC-14]) as GTIN
           from [VIEW_ITEM_ADD]
           where [Item Number]='{item}'"
    csr = conn_gp.cursor()
    csr.execute(sql)
    rows = csr.fetchone()
    return rows
```

**SQL 小白解释：**
- **做什么：** 从 GP 的 VIEW_ITEM_ADD 视图里查找商品附加信息
- **找什么：** 法语描述、父分类、子分类、条形码
- **怎么找：** 用商品编号来找
- **返回什么：** 一个包含4个值的元组：`(法语描述, 父分类, 子分类, 条形码)`

**例子：**
```
输入：item = "ABC123"
返回：("Grains de café", "Beverages", "Coffee", "12345678901234")
      ↑法语描述      ↑父分类    ↑子分类  ↑条形码
```

---

### 二、检查 nopCommerce 数据的函数（get_nop_）

#### 3. `get_nop_item_id(db, sku)`
**位置：** `nop_lib.py:125-133`

**作用：** 检查商品在 nopCommerce 中是否存在

**SQL 操作：** SELECT（查询）

**代码：**
```python
def get_nop_item_id(db,sku):
    sql = f"select Id from Product where sku='{sku}' and Deleted=0;"
    csr = db.cursor(buffered=True)
    csr.execute(sql)
    r = csr.fetchone()
    if not r:
        return -1  # 不存在
    else:
        return r[0]  # 返回商品ID
```

**SQL 小白解释：**
- **做什么：** 在 nopCommerce 的 Product 表里查找商品
- **找什么：** 商品的 Id（编号）
- **怎么找：** 用 sku（商品编号）来找，并且只找未删除的（Deleted=0）
- **返回什么：** 
  - 如果找到了：返回商品ID（比如 12345）
  - 如果没找到：返回 -1

**SQL 语句翻译：**
```sql
SELECT Id FROM Product WHERE sku='ABC123' AND Deleted=0;
```
**翻译成人话：** 从 Product 表里，找出 sku 等于 'ABC123' 并且没有被删除的商品的 Id

**例子：**
```
输入：sku = "ABC123"
情况1：商品存在
  SQL返回：Id = 12345
  函数返回：12345

情况2：商品不存在
  SQL返回：空（没有记录）
  函数返回：-1
```

---

#### 4. `get_nop_category_id(db, ParentId, name)`
**位置：** `nop_lib.py:32-40`

**作用：** 检查分类在 nopCommerce 中是否存在

**SQL 操作：** SELECT（查询）

**代码：**
```python
def get_nop_category_id(db,ParentId,name):
    sql = f"SELECT Id FROM Category where Name='{name}' and ParentCategoryId={ParentId};"
    csr = db.cursor()
    csr.execute(sql)
    r = csr.fetchone()
    if not r:
        return -1  # 不存在
    else:
        return r[0]  # 返回分类ID
```

**SQL 小白解释：**
- **做什么：** 在 Category 表里查找分类
- **找什么：** 分类的 Id
- **怎么找：** 用分类名称和父分类ID来找
- **返回什么：** 
  - 找到了：返回分类ID
  - 没找到：返回 -1

**SQL 语句翻译：**
```sql
SELECT Id FROM Category WHERE Name='Beverages' AND ParentCategoryId=0;
```
**翻译成人话：** 从 Category 表里，找出名称是 'Beverages' 并且父分类ID是 0（顶级分类）的分类的 Id

**例子：**
```
输入：ParentId=0, name="Beverages"
情况1：分类存在
  SQL返回：Id = 10
  函数返回：10

情况2：分类不存在
  SQL返回：空
  函数返回：-1
```

---

### 三、在 nopCommerce 创建数据的函数（nop_append_）

#### 5. `nop_append_product(Name, Sku)`
**位置：** `main.py:66-194`

**作用：** 在 nopCommerce 创建新商品

**SQL 操作：** INSERT（插入）

**代码片段：**
```python
def nop_append_product(Name, Sku):
    # ... 设置80多个默认值 ...
    sql = f"INSERT INTO nopcommerce.Product (
              Name, Sku, ProductTypeId, Published, ...
           ) VALUES (
              '{Name}', '{Sku}', 5, 0, ...
           );"
    csr = conn_mysql.cursor()
    csr.execute(sql)
    return csr.rowcount
```

**SQL 小白解释：**
- **做什么：** 在 nopCommerce 的 Product 表里**添加一条新商品记录**
- **添加什么：** 商品名称、SKU，以及80多个默认设置
- **怎么添加：** 用 INSERT 语句插入新记录
- **返回什么：** 受影响的行数（通常是1，表示成功添加了1条记录）

**SQL 语句简化版：**
```sql
INSERT INTO Product (Name, Sku, ProductTypeId, Published, ...)
VALUES ('Premium Coffee Beans-EA', 'ABC123', 5, 0, ...);
```
**翻译成人话：** 在 Product 表里添加一条新记录，Name 是 'Premium Coffee Beans-EA'，Sku 是 'ABC123'，等等...

**例子：**
```
输入：Name="Premium Coffee Beans-EA", Sku="ABC123"
SQL执行：INSERT INTO Product ...
结果：Product 表里多了一条新商品记录
返回：1（成功添加了1条记录）
```

---

#### 6. `nop_append_category(db, ParentId, name)`
**位置：** `nop_lib.py:43-47`

**作用：** 在 nopCommerce 创建新分类

**SQL 操作：** INSERT（插入）

**代码：**
```python
def nop_append_category(db,ParentId,name):
    sql = f"insert into Category (
              Name, ParentCategoryId, Published, ...
           ) values (
              '{name}', {ParentId}, 1, ...
           );"
    csr = db.cursor()
    csr.execute(sql)
    return csr.rowcount
```

**SQL 小白解释：**
- **做什么：** 在 Category 表里**添加一条新分类记录**
- **添加什么：** 分类名称、父分类ID、发布状态等
- **怎么添加：** 用 INSERT 语句
- **返回什么：** 受影响的行数

**SQL 语句翻译：**
```sql
INSERT INTO Category (Name, ParentCategoryId, Published, ...)
VALUES ('Beverages', 0, 1, ...);
```
**翻译成人话：** 在 Category 表里添加一条新记录，Name 是 'Beverages'，ParentCategoryId 是 0（顶级分类），Published 是 1（已发布）

---

#### 7. `nop_append_store_mapping(db, EntityName, store, EntityId)`
**位置：** `nop_lib.py:67-74`

**作用：** 将商品或分类映射到商店（让某个商店可以显示这个商品/分类）

**SQL 操作：** 先 SELECT 检查，再 INSERT 添加

**代码：**
```python
def nop_append_store_mapping(db,EntityName,store,EntityId):
    # 先检查是否已存在
    sql = f"select * from StoreMapping 
           where EntityName='{EntityName}' 
           and StoreId={store} 
           and EntityId={EntityId};"
    csr = db.cursor()
    csr.execute(sql)
    rows = csr.fetchone()
    
    # 如果不存在，才添加
    if not rows:
        sql = f"insert into StoreMapping (EntityName, StoreId, EntityId) 
               values ('{EntityName}', {store}, {EntityId});"
        csr.execute(sql)
```

**SQL 小白解释：**
- **做什么：** 在 StoreMapping 表里**建立关联**，让某个商品/分类属于某个商店
- **为什么先检查：** 避免重复添加（如果已经存在就不添加了）
- **添加什么：** EntityName（实体类型，如'Product'或'Category'）、StoreId（商店ID）、EntityId（商品/分类ID）

**SQL 语句翻译：**
```sql
-- 第一步：检查是否存在
SELECT * FROM StoreMapping 
WHERE EntityName='Product' AND StoreId=1 AND EntityId=12345;

-- 第二步：如果不存在，添加
INSERT INTO StoreMapping (EntityName, StoreId, EntityId)
VALUES ('Product', 1, 12345);
```
**翻译成人话：** 
1. 先检查：StoreMapping 表里有没有 Product（商品）ID=12345 已经映射到商店ID=1 的记录
2. 如果没有：就添加一条新记录，表示商品12345属于商店1

**例子：**
```
输入：EntityName='Product', store=1, EntityId=12345
步骤1：检查是否存在 → 不存在
步骤2：INSERT → 添加成功
结果：商品12345现在属于商店1了
```

---

#### 8. `nop_append_product_mapping(db, store, entity)`
**位置：** `nop_lib.py:161-168`

**作用：** 将商品映射到商店（这是 `nop_append_store_mapping` 的简化版，专门用于商品）

**SQL 操作：** 先 SELECT 检查，再 INSERT 添加

**代码：**
```python
def nop_append_product_mapping(db,store,entity):
    sql = f"select * from StoreMapping 
           where EntityName='Product' 
           and StoreId={store} 
           and EntityId={entity};"
    csr = db.cursor()
    csr.execute(sql)
    rows = csr.fetchone()
    if not rows:
        sql = f"insert into StoreMapping (EntityName, StoreId, EntityId) 
               values ('Product', {store}, {entity});"
        csr.execute(sql)
```

**SQL 小白解释：**
- **做什么：** 和上面的 `nop_append_store_mapping` 一样，但固定了 EntityName='Product'
- **为什么有单独函数：** 方便使用，不需要每次都传 'Product'

**例子：**
```
输入：store=1, entity=12345
效果：等同于 nop_append_store_mapping(db, 'Product', 1, 12345)
```

---

#### 9. `nop_append_acl(db, EntityName, role, EntityId)`
**位置：** `nop_lib.py:50-57`

**作用：** 设置访问权限（让某个角色可以访问某个商品/分类）

**SQL 操作：** 先 SELECT 检查，再 INSERT 添加

**代码：**
```python
def nop_append_acl(db,EntityName,role,EntityId):
    # 先检查
    sql = f"select * from AclRecord 
           where EntityName='{EntityName}' 
           and CustomerRoleId={role} 
           and EntityId={EntityId};"
    csr = db.cursor()
    csr.execute(sql)
    rows = csr.fetchone()
    
    # 如果不存在，才添加
    if not rows:
        sql = f"insert into AclRecord (EntityName,CustomerRoleId, EntityId) 
               values ('{EntityName}', {role}, {EntityId});"
        csr.execute(sql)
```

**SQL 小白解释：**
- **做什么：** 在 AclRecord 表里**建立权限关联**，让某个角色可以访问某个商品/分类
- **ACL 是什么：** Access Control List（访问控制列表），用来控制谁可以看什么
- **添加什么：** EntityName（实体类型）、CustomerRoleId（角色ID）、EntityId（商品/分类ID）

**SQL 语句翻译：**
```sql
-- 第一步：检查
SELECT * FROM AclRecord 
WHERE EntityName='Product' AND CustomerRoleId=5 AND EntityId=12345;

-- 第二步：如果不存在，添加
INSERT INTO AclRecord (EntityName, CustomerRoleId, EntityId)
VALUES ('Product', 5, 12345);
```
**翻译成人话：** 
1. 先检查：AclRecord 表里有没有角色5可以访问商品12345的记录
2. 如果没有：就添加一条，表示角色5可以访问商品12345

**例子：**
```
输入：EntityName='Product', role=5, EntityId=12345
含义：角色5（比如"SOBEYS"客户）可以访问商品12345
```

---

#### 10. `nop_append_sename(db, EntityName, EntityId, Slug)`
**位置：** `nop_lib.py:77-84`

**作用：** 设置 SEO 友好的 URL（让商品/分类有一个好看的网址）

**SQL 操作：** 先 SELECT 检查，再 INSERT 添加

**代码：**
```python
def nop_append_sename(db,EntityName,EntityId,Slug):
    sql = f"select * from UrlRecord 
           where EntityName='{EntityName}' 
           and EntityId={EntityId};"
    csr = db.cursor()
    csr.execute(sql)
    rows = csr.fetchall()
    if not rows:
        sql = f"insert into UrlRecord (EntityName,Slug,EntityId,IsActive,LanguageId) 
               values ('{EntityName}','{Slug}',{EntityId},1,0);"
        csr.execute(sql)
```

**SQL 小白解释：**
- **做什么：** 在 UrlRecord 表里**保存 SEO 友好的网址**
- **Slug 是什么：** 网址的一部分，比如 `premium-coffee-beans-ea`（比 `product?id=12345` 好看）
- **添加什么：** EntityName、Slug（网址）、EntityId、IsActive（是否激活）、LanguageId（语言ID）

**SQL 语句翻译：**
```sql
-- 第一步：检查
SELECT * FROM UrlRecord 
WHERE EntityName='Product' AND EntityId=12345;

-- 第二步：如果不存在，添加
INSERT INTO UrlRecord (EntityName, Slug, EntityId, IsActive, LanguageId)
VALUES ('Product', 'premium-coffee-beans-ea', 12345, 1, 0);
```
**翻译成人话：** 
1. 先检查：UrlRecord 表里有没有商品12345的网址记录
2. 如果没有：就添加一条，商品12345的网址是 `premium-coffee-beans-ea`

**例子：**
```
输入：EntityName='Product', EntityId=12345, Slug='premium-coffee-beans-ea'
结果：商品12345现在可以通过网址 /premium-coffee-beans-ea 访问了
```

---

#### 11. `nop_append_picture_mapping(db, PictureId, ProductId, DisplayOrder)`
**位置：** `nop_lib.py:115-122`

**作用：** 将图片关联到商品（让商品显示图片）

**SQL 操作：** 先 SELECT 检查，再 INSERT 添加

**代码：**
```python
def nop_append_picture_mapping(db,PictureId,ProductId,DisplayOrder=0):
    sql = f"select * from Product_Picture_Mapping 
           where PictureId={PictureId} 
           and ProductId={ProductId};"
    csr = db.cursor(buffered=True)
    csr.execute(sql)
    rows = csr.fetchone()
    if not rows:
        sql = f"insert into Product_Picture_Mapping (PictureId, ProductId, DisplayOrder) 
               values ({PictureId}, {ProductId}, {DisplayOrder});"
        csr.execute(sql)
```

**SQL 小白解释：**
- **做什么：** 在 Product_Picture_Mapping 表里**建立图片和商品的关联**
- **DisplayOrder 是什么：** 显示顺序（数字越小越靠前）
- **添加什么：** PictureId（图片ID）、ProductId（商品ID）、DisplayOrder（显示顺序）

**SQL 语句翻译：**
```sql
-- 第一步：检查
SELECT * FROM Product_Picture_Mapping 
WHERE PictureId=100 AND ProductId=12345;

-- 第二步：如果不存在，添加
INSERT INTO Product_Picture_Mapping (PictureId, ProductId, DisplayOrder)
VALUES (100, 12345, 0);
```
**翻译成人话：** 
1. 先检查：图片100和商品12345是否已经关联
2. 如果没有：就添加一条，图片100属于商品12345，显示顺序是0

**例子：**
```
输入：PictureId=100, ProductId=12345, DisplayOrder=0
结果：商品12345现在有图片100了，显示顺序是0（第一张）
```

---

### 四、更新 nopCommerce 数据的函数（nop_update_）

#### 12. `nop_update_product_category(db, CategoryId, ProductId)`
**位置：** `nop_lib.py:136-147`

**作用：** 将商品分配到分类（让商品属于某个分类）

**SQL 操作：** 先 SELECT 检查，然后 UPDATE 或 INSERT

**代码：**
```python
def nop_update_product_category(db,CategoryId,ProductId):
    # 先检查是否已存在
    sql = f"select * from Product_Category_Mapping 
           where CategoryId={CategoryId} 
           and ProductId={ProductId};"
    csr = db.cursor()
    csr.execute(sql)
    r = csr.fetchall()
    
    if r:
        # 如果存在，更新
        sql = f"update Product_Category_Mapping 
               set CategoryId={CategoryId} 
               where ProductId={ProductId};"
    else:
        # 如果不存在，添加
        sql = f"insert into Product_Category_Mapping 
               (CategoryId,ProductId,IsFeaturedProduct,DisplayOrder) 
               values ({CategoryId},{ProductId},0,1);"
    csr=db.cursor()
    csr.execute(sql)
    return csr.rowcount
```

**SQL 小白解释：**
- **做什么：** 在 Product_Category_Mapping 表里**建立商品和分类的关联**
- **逻辑：** 
  - 如果已经关联：就更新分类ID
  - 如果还没关联：就添加新记录
- **添加/更新什么：** CategoryId（分类ID）、ProductId（商品ID）

**SQL 语句翻译：**
```sql
-- 第一步：检查
SELECT * FROM Product_Category_Mapping 
WHERE CategoryId=25 AND ProductId=12345;

-- 情况1：如果存在，更新
UPDATE Product_Category_Mapping 
SET CategoryId=25 
WHERE ProductId=12345;

-- 情况2：如果不存在，添加
INSERT INTO Product_Category_Mapping (CategoryId, ProductId, IsFeaturedProduct, DisplayOrder)
VALUES (25, 12345, 0, 1);
```
**翻译成人话：** 
1. 先检查：商品12345是否已经属于分类25
2. 如果已经属于：更新一下（虽然值一样，但确保正确）
3. 如果还不属于：添加一条记录，表示商品12345属于分类25

**例子：**
```
输入：CategoryId=25, ProductId=12345
情况1：已经关联 → UPDATE（更新）
情况2：还没关联 → INSERT（添加）
结果：商品12345现在属于分类25了
```

---

#### 13. `nop_update_pricing(db, CustomerRoleId, ProductId, StoreId, Price)`
**位置：** `nop_lib.py:181-192`

**作用：** 更新商品价格（为特定角色和商店设置价格）

**SQL 操作：** 先 SELECT 检查，然后 UPDATE 或 INSERT

**代码：**
```python
def nop_update_pricing(db,CustomerRoleId,ProductId,StoreId,Price):
    # 先检查价格是否存在
    sql = f"select id from TierPrice 
           where CustomerRoleId={CustomerRoleId} 
           and ProductId={ProductId} 
           and StoreId={StoreId};"
    csr = db.cursor()
    csr.execute(sql)
    rows = csr.fetchall()
    
    if rows:
        # 如果存在，更新价格
        sql = f"update TierPrice 
               set Price={Price} 
               where Id={rows[0][0]};"
    else:
        # 如果不存在，添加新价格
        sql = f"insert into TierPrice 
               (CustomerRoleId,ProductId,StoreId,Quantity,Price) 
               values ({CustomerRoleId},{ProductId},{StoreId},0,{Price});"
    csr = db.cursor()
    csr.execute(sql)
    return csr.rowcount
```

**SQL 小白解释：**
- **做什么：** 在 TierPrice 表里**设置或更新商品价格**
- **TierPrice 是什么：** 分级价格表（不同角色、不同商店可以有不同的价格）
- **逻辑：** 
  - 如果价格已存在：更新价格
  - 如果价格不存在：添加新价格记录

**SQL 语句翻译：**
```sql
-- 第一步：检查
SELECT id FROM TierPrice 
WHERE CustomerRoleId=5 AND ProductId=12345 AND StoreId=1;

-- 情况1：如果存在，更新价格
UPDATE TierPrice 
SET Price=29.99 
WHERE Id=100;

-- 情况2：如果不存在，添加
INSERT INTO TierPrice (CustomerRoleId, ProductId, StoreId, Quantity, Price)
VALUES (5, 12345, 1, 0, 29.99);
```
**翻译成人话：** 
1. 先检查：角色5在商店1购买商品12345的价格是否已设置
2. 如果已设置：更新价格为29.99
3. 如果未设置：添加一条价格记录，价格是29.99

**例子：**
```
输入：CustomerRoleId=5, ProductId=12345, StoreId=1, Price=29.99
情况1：价格已存在 → UPDATE Price=29.99
情况2：价格不存在 → INSERT 新价格记录
结果：角色5在商店1购买商品12345的价格是29.99
```

---

#### 14. `nop_unpublish_product(db, Id)`
**位置：** `nop_lib.py:87-91`

**作用：** 取消发布商品（让商品不在网站上显示）

**SQL 操作：** UPDATE（更新）

**代码：**
```python
def nop_unpublish_product(db,Id):
    sql = f"update Product set Published=0 where Id={Id};"
    csr = db.cursor()
    csr.execute(sql)
    return csr.rowcount
```

**SQL 小白解释：**
- **做什么：** 把商品的 Published 字段改成 0（未发布）
- **Published 是什么：** 发布状态（1=已发布，0=未发布）
- **效果：** 商品不会在网站上显示，但数据还在数据库里

**SQL 语句翻译：**
```sql
UPDATE Product SET Published=0 WHERE Id=12345;
```
**翻译成人话：** 把商品ID=12345的发布状态改成0（未发布）

**例子：**
```
输入：Id=12345
结果：商品12345现在不在网站上显示了（但数据还在）
```

---

## 📊 函数分类总结表

| 类别 | 函数名 | SQL操作 | 作用 |
|------|--------|---------|------|
| **读取GP数据** | `get_gp_item_header` | SELECT | 读取商品基本信息 |
| | `get_gp_item_add` | SELECT | 读取商品附加信息 |
| **检查nop数据** | `get_nop_item_id` | SELECT | 检查商品是否存在 |
| | `get_nop_category_id` | SELECT | 检查分类是否存在 |
| **创建nop数据** | `nop_append_product` | INSERT | 创建新商品 |
| | `nop_append_category` | INSERT | 创建新分类 |
| | `nop_append_store_mapping` | INSERT | 商店映射 |
| | `nop_append_product_mapping` | INSERT | 商品商店映射 |
| | `nop_append_acl` | INSERT | 权限映射 |
| | `nop_append_sename` | INSERT | SEO URL映射 |
| | `nop_append_picture_mapping` | INSERT | 图片商品映射 |
| **更新nop数据** | `nop_update_product_category` | UPDATE/INSERT | 商品分类映射 |
| | `nop_update_pricing` | UPDATE/INSERT | 价格映射 |
| | `nop_unpublish_product` | UPDATE | 取消发布商品 |

---

## 🎯 关键理解点

### 1. "mapping" 函数的特点
- 都是**关联表**的操作（建立两个东西之间的关系）
- 通常先检查是否存在，避免重复
- 如果不存在才添加

### 2. 为什么有些函数没有 "mapping"？
- `nop_append_product` - 创建主数据（商品本身），不是关联
- `nop_append_category` - 创建主数据（分类本身），不是关联
- `nop_append_acl` - 虽然是关联，但用 ACL 命名更清晰
- `nop_append_sename` - 虽然是关联，但用 sename 命名更清晰

### 3. SQL 操作规律
- **SELECT** - 所有 `get_` 开头的函数
- **INSERT** - 所有 `append_` 开头的函数
- **UPDATE** - 所有 `update_` 开头的函数
- **DELETE** - 所有 `delete_` 开头的函数

---

## 💡 实际使用流程示例

假设要同步商品 "ABC123"：

```
1. get_nop_item_id(sku="ABC123")
   → SELECT Id FROM Product WHERE sku='ABC123'
   → 返回：-1（不存在）

2. get_gp_item_header(item="ABC123")
   → SELECT ... FROM Items WHERE Item Number='ABC123'
   → 返回：("Premium Coffee Beans", "EA", 1)

3. nop_append_product(Name="Premium Coffee Beans-EA", Sku="ABC123")
   → INSERT INTO Product (Name, Sku, ...) VALUES (...)
   → 创建成功

4. get_nop_item_id(sku="ABC123")
   → SELECT Id FROM Product WHERE sku='ABC123'
   → 返回：12345（新创建的商品ID）

5. nop_append_product_mapping(store=1, entity=12345)
   → INSERT INTO StoreMapping (EntityName, StoreId, EntityId) VALUES ('Product', 1, 12345)
   → 商品12345现在属于商店1

6. nop_append_acl(EntityName='Product', role=5, EntityId=12345)
   → INSERT INTO AclRecord (EntityName, CustomerRoleId, EntityId) VALUES ('Product', 5, 12345)
   → 角色5可以访问商品12345

7. nop_update_product_category(CategoryId=25, ProductId=12345)
   → INSERT INTO Product_Category_Mapping (CategoryId, ProductId, ...) VALUES (25, 12345, ...)
   → 商品12345现在属于分类25
```

---

希望这个解释对SQL小白来说更容易理解！如果还有不清楚的地方，随时问我！

