from sqlglot import parse_one, exp
from sqlglot.optimizer.pushdown_predicates import pushdown_predicates
from sqlglot.optimizer import optimize

query = """
SELECT c.name, COUNT(l.id) as items_bought, SUM(l.price) as total_spent
FROM customers c
JOIN orders o ON c.id = o.customer_id
JOIN lineitems l ON o.id = l.order_id
WHERE c.age > 98
GROUP BY c.name
ORDER BY total_spent DESC
LIMIT 10;
"""

print("--- Original ---")
print(query)

# Standard Optimize
print("\n--- Standard Optimize ---")
print(optimize(query).sql())

# Explicit Pushdown
print("\n--- Explicit Pushdown Predicates ---")
expression = parse_one(query)
print(pushdown_predicates(expression).sql())
