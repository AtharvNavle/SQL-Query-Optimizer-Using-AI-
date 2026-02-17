# Smart Data Lake Query Optimizer

## Overview
This project is a **Smart Data Lake Query Optimizer** that bridges the gap between traditional database optimization and AI-driven insights. It acts as an intelligent middleware for **DuckDB**, providing:
- **Heuristic Optimization:** Predicate Pushdown, Column Pruning, and Join Reordering.
- **AI-Driven Advisor:** Natural language explanations and suggestions powered by LLMs.
- **Transparent Execution:** Visual comparison of "Before" vs. "After" query plans.

## System Architecture

```mermaid
flowchart TD
    %% Frontend Layer
    subgraph Frontend_Layer [Front-End Layer]
        direction TB
        UI[Interactive Web Dashboard<br>HTML5 / Tailwind / JS<br>Query Editor]
    end

    %% Backend Layer
    subgraph Backend_Layer [Back-End Layer]
        direction TB
        API[API Gateway<br>Router]
        
        subgraph GenAI_Module [GenAI Module Path A]
            PromptEng[Prompt Engineer]
            SLM[SLM<br>Ollama / Gemma 3]
        end

        subgraph Optimization_Module [Optimization Module Shared]
            AST[AST Parser<br>SQLGlot]
            Rewriter[Heuristic Rewriter]
        end
    end

    %% Data Layer
    subgraph Data_Layer [Data Layer]
        direction TB
        DuckDB[DuckDB Engine]
        DataLake[(Data Lake<br>Parquet Files)]
    end

    %% Connections
    UI -->|1a. NL Query| API
    UI -->|1b. Direct SQL| API
    API -->|2a. Forward NL| PromptEng
    PromptEng -->|3. Inference| SLM
    SLM -->|4. Generated SQL| AST
    
    API -->|2b. Forward SQL| AST
    AST -->|5. Generate AST| Rewriter
    Rewriter -->|6. Optimized SQL| DuckDB
    
    DuckDB -->|7. Scan/Filter| DataLake
    DuckDB -->|8. Result Set + Exec Time| API
    API -->|9. JSON Response| UI
```


## Usage

### 1. Setup
Ensure you have Python installed, then install dependencies:
```bash
pip install -r backend/requirements.txt
```

### 2. Run the Backend
Start the FastAPI server:
```bash
python backend/main.py
```
The server will start at `http://localhost:8000`.

### 3. Run the Frontend
Simply open the `frontend/index.html` file in your web browser.
