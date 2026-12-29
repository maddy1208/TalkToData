# Testing & Evaluation Datasets

Upload any CSV file in this folder into TalkToData to test schema detection, SQL generation, visualizations, and safe CRUD operations.

| File | Rows | Suggested Test Queries |
| --- | ---: | --- |
| `sales_orders.csv` | 30 | `Show total revenue by region` · `Find average profit` · `Find the top 5 products` · `Show orders where revenue > 1500` |
| `employees.csv` | 25 | `Show all employees` · `Find average salary` · `Show total salary by department` · `Show employees earning above 75000` |
| `retail_inventory.csv` | 20 | `Show total stock_qty by category` · `Find average unit_price` · `Show records where stock_qty < 25` |
| `student_grades.csv` | 20 | `Find average cs_score` · `Show average math_score by program` · `Find the top 5 student_name` |

## Safe Write Tests (Require Confirmation)
- `Insert sku='INV-121', item_name='HDMI Cable', category='Accessories', supplier='VoltTech', warehouse='North', unit_price=15, stock_qty=100, reorder_level=25`
- `Update salary=98000 where name='Alice Johnson'`
- `Delete record where order_id=1030`
