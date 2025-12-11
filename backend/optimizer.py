import sqlglot
from sqlglot import exp
from sqlglot.optimizer import optimize as sqlglot_optimize
from .models import QueryRequest, OptimizationResult

def optimize(query: str) -> OptimizationResult:
    try:
        # Parse the query
        parsed = sqlglot.parse_one(query)
        
        # Apply standard optimization rules from sqlglot
        # This includes predicate pushdown, projection pushdown, etc.
        optimized = sqlglot_optimize(parsed)
        
        return OptimizationResult(
            original_query=query,
            optimized_query=optimized.sql(),
            optimization_notes=["Applied standard sqlglot optimizations"]
        )
    except Exception as e:
        return OptimizationResult(
            original_query=query,
            optimized_query=query,
            optimization_notes=[f"Error during optimization: {str(e)}"]
        )
