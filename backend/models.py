from pydantic import BaseModel

class QueryRequest(BaseModel):
    query: str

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
