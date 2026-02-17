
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
        
        # 2. Custom "Force Subquery" Rewriter
        where = minimized.find(exp.Where)
        if where:
            for condition in where.find_all(exp.GT, exp.LT, exp.EQ, exp.GTE, exp.LTE):
                if isinstance(condition.this, exp.Column) and condition.this.table:
                    alias = condition.this.table
                    table_node = None
                    for table in minimized.find_all(exp.Table):
                        if table.alias_or_name == alias:
                            table_node = table
                            break
                    
                    if table_node:
                        inner_condition = condition.copy()
                        for col in inner_condition.find_all(exp.Column):
                            if col.table == alias:
                                col.set("table", None)

                        subquery = exp.select("*").from_(table_node.this).where(inner_condition)
                        subquery_alias = exp.alias_(exp.Subquery(this=subquery), alias)
                        
                        table_node.replace(subquery_alias)
        
        # 3. Filter Reordering
        def get_selectivity_score(node):
            if isinstance(node, exp.EQ): return 0
            if isinstance(node, (exp.GT, exp.LT, exp.GTE, exp.LTE)): return 1
            return 2

        for where in minimized.find_all(exp.Where):
            if isinstance(where.this, exp.And):
                conditions = list(where.this.flatten())
                conditions.sort(key=get_selectivity_score)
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
                "Forced Predicate Pushdown (Subquery Wrap)",
                "Reordered Filters (Equality Checks First)"
            ]
        )
    except Exception as e:
        return OptimizationResult(
            original_query=query,
            optimized_query=query,
            optimization_notes=[f"Error during optimization: {str(e)}"]
        )
