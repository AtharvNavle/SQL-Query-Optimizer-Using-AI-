from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from . import optimizer, database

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
        res = con.execute(request.query).fetchall()
        return {"result": res}
    except Exception as e:
        return {"error": str(e)}
