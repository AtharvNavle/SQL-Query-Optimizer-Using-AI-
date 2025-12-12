import duckdb
import time

con = duckdb.connect(database=':memory:')
# Create Views to simulate tables
print("Initializing views...")
con.execute("CREATE VIEW customers AS SELECT * FROM 'datalake/customers/*.parquet'")
con.execute("CREATE VIEW orders AS SELECT * FROM 'datalake/orders/*.parquet'")
con.execute("CREATE VIEW lineitems AS SELECT * FROM 'datalake/lineitems/*.parquet'")

# 1. Original (Hang?)
query_orig = """
SELECT c.name, COUNT(l.id) as items_bought, SUM(l.price) as total_spent
FROM customers c
JOIN orders o ON c.id = o.customer_id
JOIN lineitems l ON o.id = l.order_id
WHERE c.age > 98
GROUP BY c.name
ORDER BY total_spent DESC
LIMIT 10;
"""

# 2. Manual Subquery
query_manual = """
SELECT c.name, COUNT(l.id) as items_bought, SUM(l.price) as total_spent
FROM (SELECT * FROM customers WHERE age > 98) c
JOIN orders o ON c.id = o.customer_id
JOIN lineitems l ON o.id = l.order_id
GROUP BY c.name
ORDER BY total_spent DESC
LIMIT 10;
"""

print("\n--- Running Manual Subquery Version ---")
start = time.time()
try:
    # Use limited memory to simulate stress, but enough to run
    con.execute("PRAGMA memory_limit='2GB'") 
    con.execute(query_manual).fetchall()
    print(f"Manual Version took: {time.time() - start:.2f}s")
except Exception as e:
    print(f"Manual Version Failed: {e}")

# Only run original if user wants risk? No, let's skip benchmarking the hang.
print("Skipping original query benchmark to avoid hang.")
