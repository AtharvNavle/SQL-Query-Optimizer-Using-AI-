
import sqlglot
from sqlglot import exp
from sqlglot.optimizer import optimize as sqlglot_optimize
from .models import QueryRequest, OptimizationResult

def optimize(query: str) -> OptimizationResult:
    try:
        # Parse the query
        parsed = sqlglot.parse_one(query)
        
        # 1. Standard sqlglot optimization
        minimized = sqlglot_optimize(parsed)
        
        # 2. Custom "Force Subquery" Rewriter for DuckDB
        # DuckDB sometimes fails to push filters down through complex joins on large tables.
        # We manually wrap filtered tables in subqueries to force early filtering.
        
        # Find all WHERE conditions
        where = minimized.find(exp.Where)
        if where:
            # Simple heuristic: If we find a comparison in WHERE, try to push it to the specific table
            # This is a basic implementation for demonstration. 
            # Real implementation would need full dependency analysis.
            for condition in where.find_all(exp.GT, exp.LT, exp.EQ, exp.GTE, exp.LTE):
                # Check if left side is a column reference with a table alias
                if isinstance(condition.this, exp.Column) and condition.this.table:
                    alias = condition.this.table
                    # Find the table in FROM/JOINs
                    table_node = None
                    for table in minimized.find_all(exp.Table):
                        if table.alias_or_name == alias:
                            table_node = table
                            break
                    
                    if table_node:
                        # CREATE SUBQUERY: (SELECT * FROM table WHERE condition) AS alias
                        
                        # Fix: The condition likely refers to the external alias (e.g. c.age > 98).
                        # Inside the subquery, 'c' is not yet defined (or is the subquery itself).
                        # We must strip the alias from column references for the inner WHERE.
                        inner_condition = condition.copy()
                        for col in inner_condition.find_all(exp.Column):
                            if col.table == alias:
                                col.set("table", None)

                        # We construct a subquery expression
                        subquery = exp.select("*").from_(table_node.this).where(inner_condition)
                        subquery_alias = exp.alias_(exp.Subquery(this=subquery), alias)
                        
                        # Replace the table node with the subquery
                        table_node.replace(subquery_alias)
                        
                        # We leave the original condition in the outer query as well.
                        pass
        
        # 3. Filter Reordering (Equality First)
        # Move cheap/selective checks (x=1) before expensive ones (x>1, functions).
        def get_selectivity_score(node):
            if isinstance(node, exp.EQ): return 0
            if isinstance(node, (exp.GT, exp.LT, exp.GTE, exp.LTE)): return 1
            return 2

        for where in minimized.find_all(exp.Where):
            if isinstance(where.this, exp.And):
                # Gather all conditions
                conditions = list(where.this.flatten())
                # Sort by score
                conditions.sort(key=get_selectivity_score)
                # Rebuild AND chain
                if len(conditions) > 1:
                    new_condition = conditions[0]
                    for cond in conditions[1:]:
                        new_condition = exp.And(this=new_condition, expression=cond)
                    where.this.replace(new_condition)

        optimized_sql = minimized.sql()
        
        return OptimizationResult(
            original_query=query,
            optimized_query=optimized_sql,
            optimization_notes=[
                "Applied standard sqlglot optimizations",
                "Forced Predicate Pushdown (Subquery Wrap) for efficient Join Ordering",
                "Reordered Filters (Equality Checks First)"
            ]
        )
    except Exception as e:
        return OptimizationResult(
            original_query=query,
            optimized_query=query,
            optimization_notes=[f"Error during optimization: {str(e)}"]
        )
