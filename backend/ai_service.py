
import requests
import json
import subprocess
import logging

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

OLLAMA_API_URL = "http://localhost:11434/api/generate"
MODEL_NAME = "gemma3:4b"

SYSTEM_PROMPT = """You are an expert SQL generator. Produce a single, standard ANSI SQL query that runs on DuckDB / Parquet views. Do NOT include comments. Use pattern-safe, parameterized SQL where constants are placeholders (use :param_x). If the user asks for aggregates, grouping, joins, or date filters, generate appropriate JOINs and WHERE clauses. Keep result columns explicit, use `LIMIT` when user requests top N.

Tables available:
- customers (id, name, age)
- orders (id, customer_id, amount, order_date)
- lineitems (id, order_id, price, quantity)

NL: "Show me the top 10 customers who bought expensive items last week."
SQL: SELECT c.id, c.name, SUM(o.amount) AS total_spent FROM customers c JOIN orders o ON c.id = o.customer_id WHERE o.amount > :price_threshold AND o.order_date >= :start_date AND o.order_date < :end_date GROUP BY c.id, c.name ORDER BY total_spent DESC LIMIT 10;
"""

PYTHON_SYSTEM_PROMPT = """You are an expert Python Developer. Convert the given SQL query into a complete, executable Python script using the 'duckdb' library.
The script must:
1. Import `duckdb`.
2. Connect to the existing database using `con = duckdb.connect(database=':memory:')`.
3. Re-create the view definitions (assume parquet files are in 'datalake/').
4. Execute the user's SQL query and store it in a Pandas DataFrame.
5. Print the head of the dataframe.

Output ONLY code. No markdown preamble."""

def generate_sql(user_prompt: str):
    """
    Generates SQL from natural language using Ollama.
    Returns: (sql_query, explanation)
    """
    full_prompt = f"System: {SYSTEM_PROMPT}\nUser: {user_prompt}\nSQL:"
    
    # 1. Try HTTP API
    try:
        response = requests.post(
            OLLAMA_API_URL, 
            json={
                "model": MODEL_NAME,
                "prompt": full_prompt,
                "stream": False,
                "options": {"temperature": 0.1} # Low temp for deterministic SQL
            },
            timeout=30
        )
        if response.status_code == 200:
            result = response.json()
            raw_response = result.get("response", "")
            return parse_response(raw_response)
    except Exception as e:
        logger.warning(f"Ollama HTTP API failed: {e}. Falling back to CLI.")

    # 2. Fallback to CLI
    try:
        # Note: 'ollama run' expects just the prompt argument
        # We might need to pipe input if prompt is complex, but checking basic usage
        process = subprocess.run(
            ["ollama", "run", MODEL_NAME, full_prompt],
            capture_output=True,
            text=True,
            encoding='utf-8'
        )
        if process.returncode == 0:
            return parse_response(process.stdout)
        else:
            logger.error(f"Ollama CLI failed: {process.stderr}")
            return None, "Model execution failed."
            
    except Exception as e:
        logger.error(f"Ollama CLI execution error: {e}")
        return None, f"Error: {e}"

def parse_response(text: str):
    """
    Extracts SQL and minimal explanation from model output.
    """
    import re
    # Extract code block if present
    code_match = re.search(r'```sql\n(.*?)\n```', text, re.DOTALL)
    if code_match:
        sql = code_match.group(1).strip()
        explanation = text.replace(code_match.group(0), "").strip()
    else:
        # Assume strictly SQL if no formatting, or try to split
        # Simple heuristic: Look for SELECT ... ;
        sql_match = re.search(r'(SELECT.*?;)', text, re.DOTALL | re.IGNORECASE)
        if sql_match:
            sql = sql_match.group(1)
            explanation = text.replace(sql, "").strip()
        else:
            # Fallback: Treat whole text as SQL if it starts with SELECT
            if text.strip().upper().startswith("SELECT"):
                sql = text.strip()
                explanation = "Generated SQL."
            else:
                sql = "-- Could not parse SQL"
                explanation = text
                
    return sql, explanation

def generate_python_code(sql_query: str):
    """
    Generates Python code to run the specific SQL query.
    """
    full_prompt = f"System: {PYTHON_SYSTEM_PROMPT}\nUser Request: Convert this SQL to Python:\n{sql_query}\nPython Code:"
    
    # Reuse the same requester logic
    try:
        response = requests.post(
            OLLAMA_API_URL, 
            json={
                "model": MODEL_NAME,
                "prompt": full_prompt,
                "stream": False,
                "options": {"temperature": 0.1}
            },
            timeout=30
        )
        if response.status_code == 200:
            result = response.json()
            raw_response = result.get("response", "")
            # Cleanup code blocks
            import re
            code_match = re.search(r'```python\n(.*?)\n```', raw_response, re.DOTALL)
            if code_match:
                return code_match.group(1).strip()
            return raw_response.strip()
            
    except Exception as e:
         logger.warning(f"Ollama Python Gen Failed: {e}")
         return None
    
    return None
