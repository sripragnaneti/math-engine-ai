import os
import json
import logging
from typing import List, Optional
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
import sympy
from sympy import sympify, solve, symbols, latex, simplify
from openai import OpenAI
from groq import Groq
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

# Setup logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

app = FastAPI(title="Math Engine API")

# Enable CORS for frontend
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Initialize AI Clients
client_openai = None
client_groq = None

if os.getenv("GROQ_API_KEY"):
    logger.info("Initializing Groq (High-Speed Engine)")
    client_groq = Groq(api_key=os.getenv("GROQ_API_KEY"))
elif os.getenv("OPENAI_API_KEY"):
    logger.info("Initializing OpenAI Engine")
    client_openai = OpenAI(api_key=os.getenv("OPENAI_API_KEY"))
else:
    logger.warning("No LLM API Keys found. Running in Smart Fallback (Math only) mode.")

class SolveRequest(BaseModel):
    problem: str

class SolveResponse(BaseModel):
    answer: str
    latex: str
    steps: List[str]
    raw_expression: str

# LLM Helper Function (unified for both providers)
async def ask_llm(prompt: str, user_input: str, is_json: bool = False):
    """Abstraction for LLM calls with Groq prioritization."""
    try:
        # 1. Try Groq (Llama 3.1 8B - Fast and stable on Free Tier)
        if client_groq:
            response = client_groq.chat.completions.create(
                model="llama-3.3-70b-versatile", # Using latest Groq model
                messages=[{"role": "system", "content": prompt}, {"role": "user", "content": user_input}],
                temperature=0.1,
                response_format={"type": "json_object"} if is_json else None
            )
            content = response.choices[0].message.content.strip()
            # Clean up JSON if LLM ignored response_format
            if is_json and "```" in content:
                content = content.replace("```json", "").replace("```", "").strip()
            return content

        # 2. Try OpenAI (Fallback)
        elif client_openai:
            response = client_openai.chat.completions.create(
                model="gpt-4o-mini",
                messages=[{"role": "system", "content": prompt}, {"role": "user", "content": user_input}],
                response_format={"type": "json_object"} if is_json else None
            )
            return response.choices[0].message.content.strip()

        return "ERROR: No LLM configured"
    except Exception as e:
        error_msg = str(e)
        logger.error(f"LLM Error Details: {error_msg}")
        return f"ERROR: {error_msg}"

# Helper to execute SymPy (safe eval or parsing)
def compute_math(expression_str: str):
    try:
        # We assume the LLM gives us a readable expression or a solve command
        # For security in a real app, we should use a more restricted parser
        # Here we'll try to sympify it
        # Example: "solve(x**2 + 5*x + 6, x)"
        
        # Define common symbols
        x, y, z, t = symbols('x y z t')
        from sympy import diff, integrate, exp, sin, cos, tan, log, sqrt, pi, oo, Limit, limit
        local_dict = {
            'x': x, 'y': y, 'z': z, 't': t, 
            'solve': solve, 'simplify': simplify,
            'diff': diff, 'integrate': integrate, 'exp': exp,
            'sin': sin, 'cos': cos, 'tan': tan, 'log': log,
            'sqrt': sqrt, 'pi': pi, 'oo': oo, 'limit': limit, 'Limit': Limit
        }
        
        # Attempt to evaluate the expression directly within SymPy's context
        # In a production app, we would restrict this heavily.
        result = eval(expression_str, {"__builtins__": None}, local_dict)
        
        return result
    except Exception as e:
        logger.error(f"SymPy Error: {e}")
        raise ValueError(f"Could not compute the given expression: {e}")

# LLM Parsing Prompt
PARSER_PROMPT = """
You are a math-to-code translator. Your task is to convert a natural language math problem into a valid Python expression using the SymPy library.
Translate the problem into a SymPy executable string.
Rules:
1. Use only 'x', 'y', 'z', 't' as variables.
2. Output ONLY the code, no explanation.
3. Examples:
   - "Solve x squared plus 5x plus 6 equals 0" -> "solve(x**2 + 5*x + 6, x)"
   - "Differentiate sin(x) * e^x" -> "diff(sin(x) * exp(x), x)"
   - "Integrate 2x from 0 to 5" -> "integrate(2*x, (x, 0, 5))"

If you cannot parse it, return 'ERROR'.
"""

# LLM Explanation Prompt
EXPLAINER_PROMPT = """
You are a mathematical tutor. I will provide you with a problem and its accurate symbolic result computed by a math engine.
Generate a clear, step-by-step human-readable explanation.

CRITICAL RULES:
1. ALL mathematical symbols, variables, and formulas MUST be wrapped in dollar signs (e.g., $x^2$, $\\frac{1}{2}$, $f'(x)$).
2. Use double backslashes for all LaTeX commands (e.g., use \\\\frac instead of \\frac) to avoid escaping issues.
3. Be concise and educational.
4. Output ONLY a JSON object with a "steps" key (list of strings).
5. DO NOT recompute the answer. Trust the provided result.
"""

@app.post("/solve", response_model=SolveResponse)
async def solve_problem(request: SolveRequest):
    problem = request.problem
    logger.info(f"Solving problem: {problem}")

    # 1. Parse using LLM
    try:
        expression = await ask_llm(PARSER_PROMPT, problem)
        
        if expression == "ERROR: No LLM configured":
            # Smart Mock/Fallback: Try to sympify the expression directly
            try:
                # Clean up input slightly for sympify (e.g., replace ^ with **)
                clean_problem = problem.replace("^", "**").replace("=", "-(") + ")" if "=" in problem else problem.replace("^", "**")
                
                # Simple heuristic for common commands if user didn't specify
                if "solve" in problem.lower() or "=" in problem:
                    # Extract LHS/RHS or just the equation
                    eq_content = problem.lower().replace("solve", "").strip()
                    if "=" in eq_content:
                        lhs, rhs = eq_content.split("=")
                        expression = f"solve({lhs.replace('^', '**')} - ({rhs.replace('^', '**')}), x)"
                    else:
                        expression = f"solve({eq_content.replace('^', '**')}, x)"
                elif "diff" in problem.lower() or "differentiate" in problem.lower():
                    expr = problem.lower().replace("differentiate", "").replace("diff", "").strip()
                    expression = f"diff({expr.replace('^', '**')}, x)"
                else:
                    # Default: just sympify and output the result
                    expression = f"simplify({clean_problem})"
            except:
                expression = "ERROR: No LLM API Key to parse complex natural language. Try 'x^2 + 5x + 6 = 0'."
        
        if expression == "ERROR" or "ERROR:" in expression:
             raise HTTPException(status_code=400, detail=expression)

        logger.info(f"Parsed Expression: {expression}")

        # 2. Compute using SymPy
        result = compute_math(expression)
        result_latex = latex(result)
        result_str = str(result)

        # 3. Explain using LLM
        steps = []
        explanation_raw = await ask_llm(EXPLAINER_PROMPT, f"Problem: {problem}\nResult: {result_str}", is_json=True)
        
        if explanation_raw != "ERROR: No LLM configured" and not explanation_raw.startswith("ERROR:"):
            try:
                steps_data = json.loads(explanation_raw)
                steps = steps_data.get("steps", ["No steps generated."])
            except:
                steps = [explanation_raw] # Use raw as fallback
        else:
            steps = [
                "Step 1: Identified the mathematical expression from your input.",
                "Step 2: Used SymPy symbolic engine to compute the exact result.",
                f"Step 3: Found the symbolic result to be: {result_str}",
                "(Tip: Connect a Gemini API key for free AI explanations)"
            ]

        return SolveResponse(
            answer=result_str,
            latex=result_latex,
            steps=steps,
            raw_expression=expression
        )

    except Exception as e:
        logger.error(f"Error in solve_problem: {e}")
        raise HTTPException(status_code=500, detail=str(e))

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
