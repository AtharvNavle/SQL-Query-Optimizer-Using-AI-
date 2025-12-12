from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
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
from fastapi.responses import FileResponse, HTMLResponse

import os

# Robust Path Resolution
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
FRONTEND_DIR = os.path.join(BASE_DIR, "..", "frontend")

app.mount("/static", StaticFiles(directory=FRONTEND_DIR), name="static")

@app.get("/debug_html")
def debug_html():
    return HTMLResponse(content="<h1>DEBUG MODE: Server is Working</h1>", status_code=200)

@app.get("/")
def read_root():
    return FileResponse(os.path.join(FRONTEND_DIR, 'index.html'))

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
             con.execute("PRAGMA threads=1")
         
        try:
             res = con.execute(request.query).fetchall()
             cols = [desc[0] for desc in con.description]
        finally:
             # Ensure we re-enable if we disabled them
             if request.disable_optimizations:
                  con.execute("PRAGMA disabled_optimizers=''")
                  con.execute("PRAGMA threads=4")


        end_time = time.time()
        duration_ms = (end_time - start_time) * 1000

        return {
             "columns": cols,
             "rows": res,
             "execution_time_ms": round(duration_ms, 2)
        }
    except Exception as e:
        return {"error": str(e)}


@app.post("/cancel")
def cancel_execution():
    try:
        database.cancel_query()
        return {"status": "Cancellation triggered"}
    except Exception as e:
        return {"error": str(e)}

# --- AI CHAT ENDPOINTS ---
from . import ai_service, sql_validator

class ChatRequest(BaseModel):
    message: str

class ExecuteRequest(BaseModel):
    sql: str

@app.post("/chat/generate")
def chat_generate(request: ChatRequest):
    try:
        # 1. Generate SQL from NL
        result = ai_service.generate_sql(request.message)
        if not result:
             return {"error": "Failed to generate SQL."}
        
        sql, explanation = result
        
        # 2. Validate Safety
        is_safe, msg = sql_validator.validate_sql(sql)
        if not is_safe:
             return {"error": f"Generated SQL denied: {msg}", "sql": sql}
             
        # 3. Sanitize (Add LIMIT)
        safe_sql = sql_validator.sanitize_and_limit(sql)
        
        return {
            "sql": safe_sql,
            "explanation": explanation,
            "is_safe": True
        }
    except Exception as e:
        return {"error": str(e)}

@app.post("/chat/execute")
def chat_execute(request: ExecuteRequest):
    try:
        # Re-validate before execution (in case user edited it efficiently)
        is_safe, msg = sql_validator.validate_sql(request.sql)
        if not is_safe:
             return {"error": f"Execution denied: {msg}"}
        
        # Execute
        start_time = time.time()
        con = database.con
        if con is None: database.initialize_db(); con = database.con
        
        results = con.execute(request.sql).fetchmany(100) # Hard cap 100 for chat preview
        columns = [desc[0] for desc in con.description]
        
        end_time = time.time()
        duration_ms = (end_time - start_time) * 1000
        
        return {
            "columns": columns,
            "rows": results,
            "duration_ms": round(duration_ms, 2)
        }
    except Exception as e:
         return {"error": str(e)}

@app.post("/chat/convert_to_python")
def convert_to_python(request: ExecuteRequest):
    code = ai_service.generate_python_code(request.sql)
    if code:
        return {"python_code": code}
    return {"error": "Failed to generate Python code."}
