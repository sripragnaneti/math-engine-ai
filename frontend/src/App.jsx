import React, { useState } from 'react';
import axios from 'axios';
import 'katex/dist/katex.min.css';
import { InlineMath, BlockMath } from 'react-katex';
import { Search, BrainCircuit, Calculator, Info, AlertCircle, Terminal, CheckCircle2 } from 'lucide-react';
import './index.css';

const API_BASE = 'http://localhost:8000';

function App() {
  const [problem, setProblem] = useState('');
  const [loading, setLoading] = useState(false);
  const [result, setResult] = useState(null);
  const [error, setError] = useState('');
  const [activeTab, setActiveTab] = useState('Basic');
  const inputRef = React.useRef(null);

  const keyboard = {
    Basic: [
      { label: 'x²', value: '^2' }, { label: 'xⁿ', value: '^' }, { label: '√', value: 'sqrt()' },
      { label: 'ⁿ√', value: 'root( , )' }, { label: '÷', value: '/' }, { label: 'log', value: 'log( , 10)' },
      { label: 'π', value: 'pi' }, { label: 'θ', value: 'theta' }, { label: '∞', value: 'oo' },
      { label: '∫', value: 'integrate()' }, { label: 'd/dx', value: 'diff()' }
    ],
    'Trig': [
      { label: 'sin', value: 'sin()' }, { label: 'cos', value: 'cos()' }, { label: 'tan', value: 'tan()' },
      { label: 'cot', value: 'cot()' }, { label: 'sec', value: 'sec()' }, { label: 'csc', value: 'csc()' },
      { label: 'asin', value: 'asin()' }, { label: 'acos', value: 'acos()' }, { label: 'atan', value: 'atan()' }
    ],
    'Calculus/Fn': [
      { label: 'lim', value: 'limit( , x, )' }, { label: 'Σ', value: 'summation()' },
      { label: 'ln', value: 'log()' }, { label: 'eˣ', value: 'exp()' },
      { label: 'abs', value: 'abs()' }, { label: 'f(x)', value: 'f(x)' },
      { label: '(', value: '(' }, { label: ')', value: ')' }, { label: '[ ]', value: '[ ]' }
    ],
    'Helpers': [
      { label: 'simplify', value: 'simplify()' }, { label: 'solve', value: 'solve( , x)' },
      { label: 'derivative', value: 'diff()' }, { label: 'integral', value: 'integrate()' },
      { label: 'expand', value: 'expand()' }, { label: 'factor', value: 'factor()' }
    ]
  };

  const insertSymbol = (value) => {
    const start = inputRef.current.selectionStart;
    const end = inputRef.current.selectionEnd;
    const text = problem;
    const newText = text.substring(0, start) + value + text.substring(end);
    setProblem(newText);
    
    setTimeout(() => {
      inputRef.current.focus();
      let newPos = start + value.length;
      if (value.includes('()')) newPos = start + value.indexOf(')') ;
      else if (value.includes('( )')) newPos = start + value.indexOf(' ');
      inputRef.current.setSelectionRange(newPos, newPos);
    }, 0);
  };

  const handleSolve = async () => {
    if (!problem.trim()) return;
    
    setLoading(true);
    setError('');
    setResult(null);

    try {
      const response = await axios.post(`${API_BASE}/solve`, { problem });
      setResult(response.data);
    } catch (err) {
      console.error(err);
      setError(err.response?.data?.detail || 'Something went wrong while solving the problem. Try again.');
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="container">
      <header>
        <h1>MathEngine AI</h1>
        <p className="subtitle">Exact symbolic logic meets human-like reasoning</p>
      </header>

      <div className="solver-card">
        <div className="keyboard-container">
          <div className="tabs-header">
            {Object.keys(keyboard).map((tab) => (
              <button 
                key={tab} 
                className={`tab-link ${activeTab === tab ? 'active' : ''}`}
                onClick={() => setActiveTab(tab)}
              >
                {tab}
              </button>
            ))}
          </div>
          <div className="math-toolbar">
            {keyboard[activeTab].map((btn) => (
              <button key={btn.label} className="math-btn" onClick={() => insertSymbol(btn.value)}>
                {btn.label}
              </button>
            ))}
            <button className="math-btn delete-btn" onClick={() => setProblem(problem.slice(0, -1))}>
              ⌫
            </button>
          </div>
        </div>
        <div className="input-group">
          <input
            ref={inputRef}
            type="text"
            placeholder="E.g., Solve x^2 + 5x + 6 = 0 or Integrate sin(x)..."
            value={problem}
            onChange={(e) => setProblem(e.target.value)}
            disabled={loading}
            onKeyPress={(e) => e.key === 'Enter' && handleSolve()}
          />
          <button onClick={handleSolve} disabled={loading}>
            {loading ? <div className="loader"></div> : (
              <>
                <Calculator size={18} />
                Solve
              </>
            )}
          </button>
        </div>

        <div style={{ display: 'flex', gap: '0.5rem', marginBottom: '2rem', flexWrap: 'wrap' }}>
          {['x^2 + 5x + 6 = 0', 'diff sin(x) * exp(x)', 'integrate 2*x', 'limit sin(x)/x as x->0'].map((ex) => (
            <span 
              key={ex}
              onClick={() => !loading && setProblem(ex)}
              style={{ 
                fontSize: '0.75rem', 
                padding: '4px 10px', 
                background: 'rgba(255,255,255,0.05)', 
                borderRadius: '20px', 
                cursor: 'pointer',
                border: '1px solid var(--glass-border)',
                color: 'var(--text-secondary)',
                transition: 'all 0.2s'
              }}
              onMouseEnter={(e) => e.target.style.background = 'var(--accent-soft)'}
              onMouseLeave={(e) => e.target.style.background = 'rgba(255,255,255,0.05)'}
            >
              {ex}
            </span>
          ))}
        </div>

        {error && (
          <div className="error-message">
            <AlertCircle size={16} />
            {error}
          </div>
        )}

        {result && (
          <div className="result-section">
            <div className="answer-header">
              <CheckCircle2 size={16} />
              Final Answer
            </div>
            
            <div className="main-answer">
              <BlockMath math={result.latex} />
            </div>

            <div className="answer-header" style={{ color: 'var(--text-secondary)' }}>
              <BrainCircuit size={16} />
              AI Explanation
            </div>

            <div className="steps-container">
              {result.steps.map((step, idx) => (
                <div key={idx} className="step-card">
                  <div className="step-number">STEP {idx + 1}</div>
                  <div className="step-text">
                     {step.split(/(\$.*?\$)/g).map((part, i) => {
                       if (part.startsWith('$') && part.endsWith('$')) {
                         return <InlineMath key={i} math={part.slice(1, -1)} />;
                       }
                       return <span key={i}>{part}</span>;
                     })}
                  </div>
                </div>
              ))}
            </div>

            <div className="answer-header" style={{ color: 'var(--text-secondary)', marginTop: '2rem' }}>
              <Terminal size={14} />
              Computation Detail
            </div>
            <div style={{ marginTop: '0.5rem', opacity: 0.6, fontSize: '0.8rem', fontFamily: 'monospace', padding: '0.5rem', background: 'rgba(255,255,255,0.05)', borderRadius: '6px' }}>
               Engine Output: {result.answer}<br/>
               Parser Logic: {result.raw_expression}
            </div>
          </div>
        )}
      </div>

      <footer style={{ marginTop: '3rem', opacity: 0.5, fontSize: '0.8rem', textAlign: 'center' }}>
        <p>Built with SymPy + FastAPI + OpenAI</p>
        <p style={{ marginTop: '0.5rem' }}>Precision of symbolic engines, explained by models.</p>
      </footer>
    </div>
  );
}

export default App;
