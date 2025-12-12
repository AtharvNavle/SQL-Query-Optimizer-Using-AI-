from sqlglot import parse_one, exp, to_identifier

query = """
SELECT c.name 
FROM customers c 
WHERE c.age > 98
"""

# Current buggy logic simulation
parsed = parse_one(query)
alias = "c"
condition = parsed.find(exp.GT) # c.age > 98

# Create subquery with raw condition (Buggy)
# SELECT * FROM customers WHERE c.age > 98
subquery_buggy = exp.select("*").from_("customers").where(condition.copy())
print(f"Buggy Subquery: {subquery_buggy.sql()}")

# Fix logic: Remove table alias from columns in condition
condition_fixed = condition.copy()
for col in condition_fixed.find_all(exp.Column):
    if col.table == alias:
        col.set("table", None)

subquery_fixed = exp.select("*").from_("customers").where(condition_fixed)
print(f"Fixed Subquery: {subquery_fixed.sql()}")
