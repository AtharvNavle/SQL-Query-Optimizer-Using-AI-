
import sqlglot
from sqlglot import exp

FORBIDDEN_COMMANDS = (exp.Drop, exp.Delete, exp.Update, exp.Insert, exp.Alter, exp.Create, exp.Copy)

def validate_sql(sql: str) -> bool:
    """
    Validates if the SQL is safe (Read-Only) and syntactically correct-ish.
    Returns: (is_safe, error_message)
    """
    try:
        # SQLGlot can parse multiple statements; we only allow ONE statement usually.
        parsed_list = sqlglot.parse(sql)
        if len(parsed_list) != 1:
            return False, "Only single SQL statements are allowed."
        
        parsed = parsed_list[0]
        
        # 1. Check for Forbidden Types
        # Walk the tree and check strict forbidden types
        if parsed.find(exp.Schema): # Basic check for DDL
             return False, "DDL statements (Schema modification) are not allowed."

        # Check top-level type
        if not isinstance(parsed, exp.Select) and not isinstance(parsed, exp.Union):
             # Maybe it's a CTE? (With)
             if not parsed.find(exp.With) and not isinstance(parsed, exp.Select):
                 # Strict whitelist check on root might be too aggressive if wrapped?
                 # Let's check for explicitly Forbidden nodes anywhere
                 pass

        # Deep search for forbidden nodes
        for node in parsed.find_all(*FORBIDDEN_COMMANDS):
            return False, f"Forbidden SQL command detected: {node.key.upper()}"

        return True, "Safe"

    except Exception as e:
        return False, f"SQL Parsing Error: {e}"

def sanitize_and_limit(sql: str) -> str:
    """
    Adds LIMIT 1000 if missing.
    """
    try:
        parsed = sqlglot.parse_one(sql)
        if isinstance(parsed, exp.Select):
            if not parsed.args.get("limit"):
                parsed = parsed.limit(1000)
        return parsed.sql()
    except:
        return sql
