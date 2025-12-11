import duckdb
import time
from .models import BenchmarkResult

import os

# Global connection
con = None
import os
import glob

# Global connection
con = None

def initialize_db():
    global con
    # We use an in-memory database that simply READS the external parquet files
    con = duckdb.connect(database=':memory:')
    
    # Check if data exists
    if not os.path.exists('datalake/customers/part-0.parquet'):
        print("Generating Data Lake (Parquet Files)... this will take time...")
        generate_parquet_data()
    else:
        print("Data Lake found. Linking views...")
        
    # Create Views to simulate tables
    con.execute("CREATE VIEW customers AS SELECT * FROM 'datalake/customers/*.parquet'")
    con.execute("CREATE VIEW orders AS SELECT * FROM 'datalake/orders/*.parquet'")
    con.execute("CREATE VIEW lineitems AS SELECT * FROM 'datalake/lineitems/*.parquet'")
    print("Data Lake Initialized. Ready to query.")

def generate_parquet_data():
    # Helper to generate data and write to parquet
    # We use a temporary connection for generation
    gen_con = duckdb.connect()
    
    print("  Generating Customers (5M rows, 50 partitions)...")
    for i in range(50):
        # 100k per file -> 5M total
        # Range: 0 to 49. (i*100000 + 1) to ((i+1)*100000)
        gen_con.execute(f"COPY (SELECT i AS id, 'Customer ' || i AS name, CAST(random() * 100 AS INTEGER) AS age FROM generate_series({i*100000 + 1}, {(i+1)*100000}) t(i)) TO 'datalake/customers/part-{i}.parquet' (FORMAT PARQUET)")
        print(f"    - Customer Part {i+1}/50 done.")
        
    print("  Generating Orders (25M rows, 100 partitions)...")
    for i in range(100):
        # 250k per file -> 25M total
        gen_con.execute(f"COPY (SELECT i AS id, CAST(random() * 5000000 AS INTEGER) AS customer_id, CAST(random() * 1000 AS DECIMAL(10,2)) AS amount, DATE '2023-01-01' + CAST(random() * 365 AS INTEGER) AS order_date FROM generate_series({i*250000 + 1}, {(i+1)*250000}) t(i)) TO 'datalake/orders/part-{i}.parquet' (FORMAT PARQUET)")
        if i % 10 == 0: print(f"    - Orders Part {i+1}/100 done.")

    print("  Generating LineItems (100M rows, 100 partitions)...")
    for i in range(100):
        # 1M per file -> 100M total
        gen_con.execute(f"COPY (SELECT i AS id, CAST(random() * 25000000 AS INTEGER) AS order_id, CAST(random() * 100 AS DECIMAL(10,2)) AS price, CAST(random() * 10 AS INTEGER) AS quantity FROM generate_series({i*1000000 + 1}, {(i+1)*1000000}) t(i)) TO 'datalake/lineitems/part-{i}.parquet' (FORMAT PARQUET)")
        if i % 5 == 0: print(f"    - LineItems Part {i+1}/100 done.")
    
    gen_con.close()


def benchmark(query: str) -> BenchmarkResult:
    global con
    if con is None:
        initialize_db()
        
    # We need the optimized version as well to compare
    from .optimizer import optimize
    opt_res = optimize(query)
    optimized_query = opt_res.optimized_query
    
    # Benchmark Original
    # We disable DuckDB's internal optimizer to show the "Raw" performance
    # This simulates what happens if you run a bad query on a dumb engine,
    # or effectively demonstrates the value of "Optimization" in general.
    # Benchmark Original
    # We disable specific optimizations (Join Order and Filter Pushdown) to simulate specific "Standard" execution
    # enabling_optimizer is deprecated/removed in some versions.
    start_time = time.time()
    try:
        # Disable join reordering and filter pushdown (crucial for performance)
        con.execute("PRAGMA disabled_optimizers='join_order,filter_pushdown'")
        con.execute(query).fetchall()
    except Exception as e:
         con.execute("PRAGMA disabled_optimizers=''") # Re-enable all
         return BenchmarkResult(
            original_query=query,
            optimized_query=optimized_query,
            original_execution_time_ms=-1,
            optimized_execution_time_ms=-1,
            rows_returned=0
        )
    end_time = time.time()
    con.execute("PRAGMA disabled_optimizers=''") # Re-enable all
    orig_time_ms = (end_time - start_time) * 1000
    
    # Benchmark Optimized
    start_time = time.time()
    try:
        res = con.execute(optimized_query).fetchall()
        rows = len(res)
    except Exception as e:
        # Fallback if optimized query is invalid
        rows = 0
        opt_time_ms = -1
    else:
        end_time = time.time()
        opt_time_ms = (end_time - start_time) * 1000
        
    return BenchmarkResult(
        original_query=query,
        optimized_query=optimized_query,
        original_execution_time_ms=round(orig_time_ms, 2),
        optimized_execution_time_ms=round(opt_time_ms, 2),
        rows_returned=rows
    )
