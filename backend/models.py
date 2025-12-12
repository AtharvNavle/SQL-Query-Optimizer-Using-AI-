from pydantic import BaseModel

class QueryRequest(BaseModel):
    query: str
    disable_optimizations: bool = False

class OptimizationResult(BaseModel):
    original_query: str
    optimized_query: str
    optimization_notes: list[str] = []

class BenchmarkResult(BaseModel):
    original_query: str
    optimized_query: str
    original_execution_time_ms: float
    optimized_execution_time_ms: float
    rows_returned: int
    error: str | None = None
