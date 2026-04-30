# nopCommerce Bridge 程序详解（小白版）

## 📖 这个程序是做什么的？

### 简单理解
想象你有一个**仓库管理系统（GP）**和一个**网上商店（nopCommerce）**：

- **GP系统** = 你的仓库管理系统，里面记录着所有商品信息、价格、分类
- **nopCommerce** = 你的网上商店，客户在这里下单购买

**这个程序的作用**：把仓库管理系统里的商品信息，自动同步到网上商店，让客户能看到最新的商品和价格。

---

## 🎯 程序的核心功能

### 1. **同步商品信息**
- 从GP系统读取商品名称、描述、单位等信息
- 在网上商店创建或更新这些商品

### 2. **同步价格**
- 不同客户（角色）看到不同的价格
- 比如：SOBEYS客户看到价格A，COSTCO客户看到价格B

### 3. **同步分类**
- 把商品分类（比如：饮料 → 咖啡）
- 在网上商店建立相同的分类结构

### 4. **上传商品图片**
- 把商品图片从本地电脑上传到服务器
- 让客户能在网上看到商品图片

### 5. **检查数据质量**
- 检查商品是否有翻译、是否有价格
- 如果数据不完整，就不在网上显示

---

## 🔌 数据库连接（3个数据库）

### 什么是数据库？
数据库就像一个**超级Excel表格**，可以存储大量数据，并且可以快速查找。

### 这个程序连接了3个数据库：

#### 1. **conn_mssql** - nopCommerce的SQL Server数据库
```
服务器：CIVS-SQL2016
数据库名：nopCommerce
用户名：sa
密码：Prolux99!!
```
**作用**：存储nopCommerce的一些数据（虽然主要用MySQL）

#### 2. **conn_gp** - GP系统的数据库（数据源）
```
服务器：dynamicsgp
数据库名：congl
用户名：sa
密码：cDhRN$
```
**作用**：这是**数据来源**，程序从这里读取商品信息、价格、分类

#### 3. **conn_mysql** - nopCommerce的MySQL数据库（主要目标）
```
服务器：10.1.5.95
端口：3306
数据库名：nopcommerce
用户名：nop_admin
密码：Prolux99!!
```
**作用**：这是**数据目标**，程序把数据写入这里，网上商店从这里读取数据

### 数据流向图
```
GP数据库（数据源）
    ↓ 读取
Python程序（处理数据）
    ↓ 写入
nopCommerce MySQL数据库（目标）
    ↓ 显示
网上商店（客户看到）
```

---

## ⚙️ 配置设置

### `stores_to_process` - 要处理的商店和角色
```python
stores_to_process = {"Conglom Inc. (B2B)": ["SOBEYS","COSTINE","COSTINW"]}
```

**解释**：
- **Key（键）**：`"Conglom Inc. (B2B)"` = 商店名称
- **Value（值）**：`["SOBEYS","COSTINE","COSTINW"]` = 这个商店要处理的客户角色列表

**角色是什么意思？**
- **SOBEYS** = SOBEYS客户的价格级别
- **COSTINE** = Costco东部分店的价格级别
- **COSTINW** = Costco西部分店的价格级别

**为什么需要角色？**
因为不同客户看到的价格不同！比如：
- SOBEYS客户买咖啡：$10
- Costco客户买咖啡：$8（批发价）

---

## 🔧 核心函数详解（用大白话）

### 1. `get_gp_item_header(item)` - 获取商品基本信息

**作用**：从GP系统读取一个商品的基本信息

**输入**：商品编号（比如 "ABC123"）

**输出**：返回3个信息
- 商品描述（比如："Premium Coffee Beans"）
- 销售单位（比如："EA" = 每个）
- 是否激活（1=是销售库存，0=其他）

**SQL查询（翻译成人话）**：
```sql
从 Items 表里
找出商品编号等于 'ABC123' 的记录
返回：商品描述、单位、是否激活
```

---

### 2. `get_gp_item_add(item)` - 获取商品附加信息

**作用**：从GP系统读取商品的分类和条形码信息

**输入**：商品编号

**输出**：返回4个信息
- 法语描述
- 父分类（比如："Beverages" = 饮料）
- 子分类（比如："Coffee" = 咖啡）
- GTIN条形码

**SQL查询（翻译成人话）**：
```sql
从 VIEW_ITEM_ADD 视图里
找出商品编号等于 'ABC123' 的记录
返回：法语描述、父分类、子分类、条形码
```

---

### 3. `nop_append_product(Name, Sku)` - 创建商品

**作用**：在网上商店创建一个新商品

**输入**：
- Name：商品名称（比如："Premium Coffee Beans-EA"）
- Sku：商品编号（比如："ABC123"）

**做了什么**：
1. 在Product表里插入一条新记录
2. 设置80多个默认值（比如：免运费、免税、库存10000等）
3. 商品初始状态是"未发布"（Published=0）

**SQL操作（翻译成人话）**：
```sql
在 Product 表里
添加一条新记录
Name = 'Premium Coffee Beans-EA'
Sku = 'ABC123'
Published = 0（未发布）
Price = 0（价格稍后设置）
...（还有很多其他默认值）
```

---

### 4. `process_categories(categories)` - 处理分类

**作用**：在网上商店创建商品分类（比如：饮料 → 咖啡）

**处理流程**：

#### 第一步：处理父分类
1. 检查分类是否存在
2. 如果不存在，创建它
3. 设置访问权限（哪个角色可以看到）
4. 设置商店映射（哪个商店显示）
5. 生成SEO友好的网址（比如：`beverages`）

#### 第二步：处理子分类（如果有）
1. 检查子分类是否存在
2. 如果不存在，创建它（并指定父分类）
3. 同样设置权限、商店映射、网址

**例子**：
```
输入：categories = [("Beverages", "Coffee"), ("Food", "Snacks")]

处理：
1. 创建父分类 "Beverages"
2. 创建子分类 "Coffee"（属于Beverages）
3. 创建父分类 "Food"
4. 创建子分类 "Snacks"（属于Food）
```

---

### 5. `process_items(items)` - 处理商品

**作用**：同步商品从GP到网上商店

**处理流程**（对每个商品）：

#### 步骤1：检查商品是否存在
```python
pid = get_nop_item_id(db=conn_mysql, sku=item)
```
- 如果 `pid == -1`：商品不存在，需要创建
- 如果 `pid != -1`：商品已存在，使用现有ID

#### 步骤2：如果不存在，创建商品
```python
if pid == -1:
    nop_append_product(Name=f"{r[0]}-{r[1]}", Sku=item)
    pid = get_nop_item_id(db=conn_mysql, sku=item)  # 重新获取ID
```

#### 步骤3：检查商品类型，决定是否发布
```python
if r[2] == 0:  # 如果不是"销售库存"类型
    nop_unpublish_product(db=conn_mysql, Id=pid)  # 取消发布
```

#### 步骤4：生成SEO友好的网址
```python
Slug = get_sename(f"{r[0]}-{r[1]}")
# 输入："Premium Coffee Beans-EA"
# 输出："premium-coffee-beans-ea"
```

#### 步骤5：设置商店映射
```python
nop_append_product_mapping(db=conn_mysql, store=store_id, entity=pid)
```
**作用**：让这个商品属于某个商店

#### 步骤6：设置访问权限
```python
nop_append_acl(db=conn_mysql, EntityName='Product', role=role_id, EntityId=pid)
```
**作用**：让某个角色（客户类型）可以访问这个商品

#### 步骤7：分配商品到分类
```python
ia = get_gp_item_add(item)  # 获取分类信息
pcat_id = get_nop_category_id(db=conn_mysql, ParentId=0, name=ia[1])  # 找父分类
ccat_id = get_nop_category_id(db=conn_mysql, ParentId=pcat_id, name=ia[2])  # 找子分类
nop_update_product_category(db=conn_mysql, CategoryId=ccat_id, ProductId=pid)  # 分配
```
**作用**：把商品放到正确的分类里（比如：咖啡放到"饮料 → 咖啡"分类）

---

### 6. `process_costco_items(items)` - 处理Costco商品

**作用**：处理Costco的特殊商品（使用Excel文件，不用GP数据库）

**为什么特殊？**
- Costco的分类不在GP系统里
- 需要手动维护Excel文件来映射商品和分类

**处理流程**：
1. 从Excel文件读取商品和分类的对应关系
2. 创建分类（只有父分类，没有子分类）
3. 创建商品并分配到分类

---

### 7. `process_pricing(...)` - 处理价格

**作用**：更新商品价格，并清理无效价格

**处理流程**：

#### 阶段1：更新当前商品的价格
```
对每个商品：
    1. 从GP系统读取价格
    2. 更新到nopCommerce
    3. 如果价格 ≤ 0：
       - 记录到 removed_product_roles（已移除的角色列表）
       - 移除访问权限（这个角色不能看这个商品了）
       - 删除价格记录
```

#### 阶段2：清理无效价格
```
对nopCommerce里已有的价格：
    如果这个商品不在GP的价格级别里了：
        - 记录到 removed_tiered_prices（已移除的价格列表）
        - 删除价格记录
```

**为什么需要阶段2？**
因为GP系统里可能移除了某些商品的价格级别，但nopCommerce里还有旧的价格记录，需要清理掉。

---

### 8. `process_images(items)` - 处理图片

**作用**：上传商品图片到服务器

**处理流程**：

#### 步骤1：建立SSH连接
```python
ssh = createSSHClient(server=server, port=22, user="nop-admin", password="Prolux88")
```
**作用**：连接到服务器（就像远程桌面连接）

#### 步骤2：对每个商品
```python
for item in items:
    fn = image_base_path + item  # 图片路径
    files = glob.glob(f"{fn}_*.jpg")  # 查找所有匹配的图片文件
```

**图片命名规则**：
- `ABC123_ID.jpg` = 商品标识图片（DisplayOrder=10）
- `ABC123_SP.jpg` = 特殊视图图片（DisplayOrder=20）
- `ABC123_case.jpg` = 包装图片（DisplayOrder=30）
- `ABC123.jpg` = 主图片（DisplayOrder=0）

#### 步骤3：创建图片记录
```python
pic_id = get_nop_picture_id(db=conn_mysql, filename=file.split('\\')[-1])
if pic_id == -1:  # 如果图片记录不存在
    nop_append_picture(...)  # 创建图片记录
    pic_id = get_nop_picture_id(...)  # 重新获取ID
```

#### 步骤4：关联图片和商品
```python
nop_append_picture_mapping(db=conn_mysql, PictureId=pic_id, ProductId=pid, DisplayOrder=d)
```

#### 步骤5：上传文件
```python
scp.put(file, f"/var/www/nopCommerce/wwwroot/images/{ufn}")
```
**作用**：把本地图片文件复制到服务器的图片目录

---

### 9. `process_unpublish_products(db)` - 检查并取消发布无效商品

**作用**：检查所有商品，如果数据不完整就取消发布，并发送报告邮件

**检查项目**：

#### 1. 缺少翻译的商品
```sql
找出所有没有法语翻译的商品
```
**处理**：取消发布这些商品

#### 2. 价格为零的商品
```sql
找出所有价格为0的商品
```
**处理**：取消发布这些商品（不能卖没有价格的商品）

#### 3. 已移除的角色关联
**报告**：哪些商品因为价格≤0而移除了角色访问权限

#### 4. 已移除的价格
**报告**：哪些商品因为不在GP价格级别里而删除了价格

#### 5. 所有未发布的商品
**报告**：列出所有当前未发布的商品

#### 6. 已删除的商品
**报告**：列出所有标记为删除的商品

**最后**：把所有报告通过邮件发送给管理员

---

## 📊 主程序执行流程（详细步骤）

### 整体流程图
```
开始
  ↓
连接数据库（3个）
  ↓
对每个商店：
  ├─ 获取商店ID
  ├─ 对每个角色：
  │   ├─ 获取/创建角色ID
  │   ├─ 如果是Costco：
  │   │   ├─ 从Excel读取商品和分类
  │   │   ├─ 处理分类
  │   │   └─ 处理商品
  │   └─ 如果不是Costco：
  │       ├─ 从GP读取商品和分类
  │       ├─ 处理分类
  │       └─ 处理商品
  │   └─ 处理价格
  │   └─ （可选）处理图片
  ↓
调整图片权限
  ↓
重新排序分类
  ↓
检查并取消发布无效商品
  ↓
发送报告邮件
  ↓
结束
```

### 详细步骤说明

#### 步骤1：程序启动
```python
if __name__ == "__main__":
```
**作用**：只有当直接运行这个文件时才执行（不是被其他文件导入时）

---

#### 步骤2：遍历商店
```python
for store, roles in stores_to_process.items():
```
**解释**：
- `store` = "Conglom Inc. (B2B)"（商店名称）
- `roles` = ["SOBEYS","COSTINE","COSTINW"]（角色列表）

---

#### 步骤3：获取商店ID
```python
store_id = get_nop_store(db=conn_mysql, Name=store)
```
**作用**：在nopCommerce数据库里查找商店，返回ID

**如果找不到**：
```python
if store_id != -1:
    # 继续处理
else:
    print(f"Store not defined: {store}")
    # 跳过这个商店
```

---

#### 步骤4：遍历角色
```python
for role in roles:
```
**解释**：对每个角色（SOBEYS、COSTINE、COSTINW）分别处理

---

#### 步骤5：获取/创建角色ID
```python
role_id = get_nop_customer_role_id(db=conn_mysql, Name=role)
if role_id == -1:  # 如果角色不存在
    nop_append_customer_role(db=conn_mysql, Name=role)  # 创建角色
    role_id = get_nop_customer_role_id(db=conn_mysql, Name=role)  # 重新获取ID
    if role_id == -1:  # 如果创建失败
        continue  # 跳过这个角色
```

---

#### 步骤6：判断是Costco还是普通角色
```python
if role == 'COSTINE' or role == 'COSTINW':
    # Costco处理流程
else:
    # 普通处理流程
```

---

#### 步骤7A：Costco处理流程
```python
gp_items = get_costco_xls_items()  # 从Excel读取商品列表
gp_categories = get_costco_xls_categories()  # 从Excel读取分类列表
process_categories(gp_categories)  # 创建分类
costco_item_role = get_costco_xls_item_categories()  # 获取商品-分类对应关系
process_costco_items(costco_item_role)  # 处理商品
```

---

#### 步骤7B：普通处理流程
```python
gp_items = get_gp_items(db=conn_gp, prclevel=role)  # 从GP读取商品列表
gp_categories = get_gp_categories(db=conn_gp, items=gp_items)  # 从GP读取分类
process_categories(gp_categories)  # 创建分类
process_items(gp_items)  # 处理商品
```

---

#### 步骤8：处理价格
```python
process_pricing(RoleId=role_id, RoleName=role, Items=gp_items, 
                StoreId=store_id, StoreName=store, db=conn_mysql)
```
**作用**：
- 更新所有商品的价格
- 移除无效价格
- 记录移除的价格和权限

---

#### 步骤9：（可选）处理图片
```python
#process_images(gp_items)  # 被注释掉了，默认不执行
```
**作用**：上传商品图片到服务器

---

#### 步骤10：所有商店处理完后，执行收尾工作

##### 10.1 调整图片权限
```python
process_command()
```
**作用**：通过SSH执行命令，设置图片目录的权限为777（所有人都可以读写）

**执行的命令**：
```bash
sudo chmod -R +777 /var/www/nopCommerce/wwwroot/images
```

---

##### 10.2 重新排序分类
```python
nop_reorder_parent_category(db=conn_mysql)
```
**作用**：按字母顺序重新排列所有分类

**排序规则**：
- 父分类按名称排序，DisplayOrder = 10, 20, 30...
- 每个父分类下的子分类也按名称排序

---

##### 10.3 检查并取消发布无效商品
```python
process_unpublish_products(db=conn_mysql)
```
**作用**：
1. 检查所有商品
2. 取消发布数据不完整的商品
3. 生成报告
4. 发送邮件给管理员

---

## 📧 邮件报告内容

邮件会发送给：`dboca@conglom.com` 和 `zrobak@conglom.com`

### 报告包含以下部分：

#### 1. 缺少翻译的商品
```
以下商品因为缺少翻译而被取消发布：
ABC123
DEF456
...
```

#### 2. 已移除的产品角色
```
以下产品角色已被移除：
Store: Conglom Inc. (B2B) -> Role: SOBEYS -> Sku: ABC123
...
```

#### 3. 已移除的分级价格
```
以下分级价格已被移除：
Store: Conglom Inc. (B2B) -> Role: SOBEYS -> Sku: ABC123
...
```

#### 4. 缺少价格的商品
```
以下商品因为缺少价格而被取消发布：
ABC123
DEF456
...
```

#### 5. 当前未发布的商品
```
以下商品当前未发布：
ABC123
DEF456
...
```

#### 6. 已删除的商品
```
以下商品已被删除：
ABC123
DEF456
...
```

---

## 🔐 安全注意事项

### ⚠️ 问题1：密码硬编码
**问题**：所有数据库密码都直接写在代码里
```python
pwd = "Prolux99!!"  # 密码直接写在代码里
```

**风险**：如果代码泄露，密码就暴露了

**建议**：使用环境变量或配置文件存储密码

---

### ⚠️ 问题2：文件权限太宽松
**问题**：图片目录权限设置为777（所有人都可以读写）

**风险**：安全风险，任何人都可以修改或删除文件

**建议**：使用755或644权限，并设置正确的所有者

---

### ⚠️ 问题3：SQL注入风险
**问题**：很多SQL查询直接拼接字符串
```python
sql = f"SELECT Id FROM Store where Name='{Name}';"
```

**风险**：如果Name包含恶意代码，可能被攻击

**建议**：使用参数化查询

---

## ⚡ 性能考虑

### 当前的问题：

#### 1. 逐个处理商品
- 每个商品都要执行多次数据库查询
- 如果有很多商品，会很慢

**优化建议**：批量处理，一次处理多个商品

---

#### 2. 逐个上传图片
- 每个图片都要单独上传
- 网络延迟会累积

**优化建议**：并行上传多个图片

---

#### 3. 重复查询
- 很多地方先查询是否存在，再决定插入或更新
- 可以合并为一次操作

**优化建议**：使用UPSERT（插入或更新）操作

---

## 📦 依赖的库

### Python库：
- **pyodbc**：连接SQL Server数据库
- **mysql.connector**：连接MySQL数据库
- **paramiko**：SSH客户端（远程连接服务器）
- **scp**：文件传输（上传图片）
- **openpyxl**：读取Excel文件
- **smtplib**：发送邮件
- **glob**：查找文件
- **re**：正则表达式（处理文本）
- **datetime**：日期时间

### 外部系统：
- GP数据库服务器
- nopCommerce SQL Server数据库
- nopCommerce MySQL数据库
- nopCommerce服务器（Linux）
- 邮件服务器
- 共享网络驱动器（存放图片）

---

## 🎓 关键业务规则

### 1. 商品发布规则
商品默认**不发布**，只有在以下情况下才会发布：
- ✅ 商品类型是"销售库存"
- ✅ 有法语翻译
- ✅ 价格大于0
- ✅ 没有被删除

如果不符合以上条件，商品会被取消发布（不在网上显示）

---

### 2. 价格逻辑
- 不同客户角色看到不同价格
- 如果价格为0或负数，这个角色就不能访问这个商品
- 如果商品从GP的价格级别里移除了，nopCommerce里的价格也会被删除

---

### 3. 分类结构
- 两级分类：父分类 → 子分类
- 分类按字母顺序排列
- 每个分类都有商店和角色限制（通过ACL）

---

### 4. 图片处理
- 一个商品可以有多个图片
- 图片命名决定显示顺序：
  - 主图片（无后缀）：显示顺序0
  - ID图片（_id）：显示顺序10
  - 特殊图片（_sp）：显示顺序20
  - 包装图片（_case）：显示顺序30

---

### 5. Costco特殊处理
- Costco有两个角色：COSTINE（东）和COSTINW（西）
- 使用Excel文件而不是GP数据库
- 只有一级分类（没有子分类）

---

## 💡 总结

### 这个程序的核心价值：

✅ **自动化同步**：自动把GP系统的商品信息同步到网上商店  
✅ **多价格管理**：支持不同客户看到不同价格  
✅ **数据质量保证**：自动检查数据完整性，确保只有完整数据才显示  
✅ **图片管理**：自动上传和管理商品图片  
✅ **报告功能**：自动生成报告，通知管理员数据变化  

### 这个程序的重要性：

这是**ERP系统（GP）和电商平台（nopCommerce）之间的桥梁**，确保：
- 网上商店的商品信息是最新的
- 价格是准确的
- 分类是正确的
- 图片是完整的
- 数据质量是可靠的

---

## 🚀 运行要求

### 运行前需要确保：

1. ✅ 能连接到所有数据库服务器
2. ✅ 能访问图片目录（`S:\CA\Common\MSA_Images\300\`）
3. ✅ 能SSH连接到nopCommerce服务器
4. ✅ Excel文件存在（`nopCommerce Costco Map.xlsx`）
5. ✅ Python环境安装了所有需要的库

### 建议运行时间：

- ⏰ 在非营业时间运行（因为数据量大，可能影响性能）
- ⏰ 确保所有系统都可用
- ⏰ 确保图片目录已挂载

---

希望这个解释对你有帮助！如果还有不清楚的地方，随时问我！

