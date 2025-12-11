import duckdb

# Read the first partition of customers
print("--- Content of datalake/customers/part-0.parquet ---")
con = duckdb.connect()
df = con.execute("SELECT * FROM 'datalake/customers/part-0.parquet' LIMIT 5").fetchdf()
print(df)
