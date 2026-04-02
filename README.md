# LLM + Math Engine Integration Platform

A premium AI-powered math assistant that combines the accurate computation of **SymPy** with the natural reasoning of **Large Language Models**.

## Features
- **Accurate Math Reasoning**: Uses SymPy symbolic engine for exact algebra, calculus, and matrix results.
- **Narrative Explanations**: Uses LLM (GPT-4o) to break down the symbolic results into human-readable steps.
- **High-Quality UI**: Dark mode with KaTeX rendering for professional-grade math notation.

## Prerequisites
- Python 3.9+ 
- Node.js 18+

## Getting Started

### 1. Setup Backend
```bash
cd backend
python -m venv venv
# Windows
.\venv\Scripts\activate
# Unix
source venv/bin/activate

pip install -r requirements.txt
```

### 2. Configure Environment variables
Create a `.env` file in the `backend/` directory:
```
OPENAI_API_KEY=your_key_here
```
*(If no key is provided, the system will use dummy explanations/parsing for demonstration)*

### 3. Run Backend
```bash
python main.py
```
The API will run on `http://localhost:8000`.

### 4. Setup & Run Frontend
```bash
cd frontend
npm install
npm run dev
```
The UI will be accessible at the Vite default port (usually `http://localhost:5173`).

## Troubleshooting

### 1. PowerShell Script Execution Disabled
If you see "running scripts is disabled", run this in your terminal:
```powershell
Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass
```

### 2. Node.js Version Incompatibility
If Vite complains about Node versions (e.g., you are on 20.12), the `package.json` has been tuned to use **Vite 5**. Simply run:
```powershell
Remove-Item -Recurse -Force node_modules, package-lock.json
npm install
```

### 3. No LLM API Key?
The platform has a **Smart Fallback** mode. It will use SymPy's built-in symbol parser to solve basic equations even if you haven't configured an `OPENAI_API_KEY`.
