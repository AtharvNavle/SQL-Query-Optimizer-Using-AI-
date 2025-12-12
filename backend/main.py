from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from . import optimizer, database
import time

app = FastAPI(title="Data Lake Query Optimizer")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

@app.on_event("startup")
async def startup_event():
    print("Initializing Database with Sample Data...")
    database.initialize_db()
    print("Database Initialized.")

from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse

app.mount("/static", StaticFiles(directory="frontend"), name="static")

@app.get("/")
def read_root():
    return FileResponse('frontend/index.html')

@app.post("/optimize")
def optimize_query(request: optimizer.QueryRequest):
    return optimizer.optimize(request.query)

@app.post("/benchmark")
def benchmark_query(request: optimizer.QueryRequest):
    return database.benchmark(request.query)

@app.post("/execute")
def execute_query(request: optimizer.QueryRequest):
    try:
        con = database.con
        if con is None: 
             database.initialize_db()
             con = database.con
        
        start_time = time.time()
        if request.disable_optimizations:
             con.execute("PRAGMA disabled_optimizers='join_order,filter_pushdown'")
        
        try:
            res = con.execute(request.query).fetchall()
        finally:
            # Ensure we re-enable if we disabled them
            if request.disable_optimizations:
                 con.execute("PRAGMA disabled_optimizers=''")

        end_time = time.time()
        duration_ms = (end_time - start_time) * 1000

        return {"result": res, "execution_time_ms": round(duration_ms, 2)}
    except Exception as e:
        return {"error": str(e)}

@app.post("/cancel")
def cancel_execution():
    try:
        database.cancel_query()
        return {"status": "Cancellation triggered"}
    except Exception as e:
        return {"error": str(e)}
