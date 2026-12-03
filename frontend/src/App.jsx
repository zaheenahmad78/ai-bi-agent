import { useState, useEffect, useRef } from 'react';
import axios from 'axios';
import Plotly from 'plotly.js-dist-min';
import './App.css';

const API = 'http://localhost:8000';

const SAMPLE_QUESTIONS = [
  'Which product generated highest revenue?',
  'Which city has the most customers?',
  'Show total revenue by product category',
  'Top 5 customers by total spending',
  'Monthly revenue trend',
];

const CHART_TYPES = [
  { id: 'bar', label: '📊 Bar' },
  { id: 'line', label: '📈 Line' },
  { id: 'pie', label: '🥧 Pie' },
];

// Time wala data (2026-10, 2026-10-05) ho toh line chart, warna bar
const detectChartType = (data) => {
  if (!data || data.length === 0) return 'bar';
  const firstKey = Object.keys(data[0])[0];
  const looksLikeDate = data.every((row) =>
    /^\d{4}-\d{2}(-\d{2})?/.test(String(row[firstKey]))
  );
  return looksLikeDate && data.length > 1 ? 'line' : 'bar';
};

function App() {
  // ----- auth state -----
  const [token, setToken] = useState(localStorage.getItem('token') || '');
  const [userEmail, setUserEmail] = useState(localStorage.getItem('email') || '');
  const [authMode, setAuthMode] = useState('login'); // login | register
  const [email, setEmail] = useState('');
  const [password, setPassword] = useState('');
  const [authLoading, setAuthLoading] = useState(false);
  const [authError, setAuthError] = useState('');
  const [authInfo, setAuthInfo] = useState('');

  // ----- query state -----
  const [question, setQuestion] = useState('');
  const [answer, setAnswer] = useState('');
  const [sql, setSql] = useState('');
  const [chartData, setChartData] = useState(null);
  const [chartType, setChartType] = useState('bar');
  const [history, setHistory] = useState([]);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState('');

  const chartRef = useRef(null);

  // ---------- auth ----------
  const handleLogout = (message = '') => {
    localStorage.removeItem('token');
    localStorage.removeItem('email');
    setToken('');
    setUserEmail('');
    setAnswer('');
    setSql('');
    setChartData(null);
    setHistory([]);
    setQuestion('');
    setError('');
    setAuthInfo(typeof message === 'string' ? message : '');
  };

  const handleAuthSubmit = async (e) => {
    e.preventDefault();
    setAuthError('');
    setAuthInfo('');

    if (!email.trim() || !password) {
      setAuthError('Email aur password dono daalein.');
      return;
    }

    setAuthLoading(true);
    try {
      if (authMode === 'register') {
        await axios.post(`${API}/auth/register`, {
          email: email.trim(),
          password,
        });
        setAuthMode('login');
        setPassword('');
        setAuthInfo('Account ban gaya! Ab login karein.');
      } else {
        const formData = new URLSearchParams();
        formData.append('username', email.trim());
        formData.append('password', password);

        const res = await axios.post(`${API}/auth/login`, formData);
        const t = res.data.access_token;
        localStorage.setItem('token', t);
        localStorage.setItem('email', email.trim());
        setToken(t);
        setUserEmail(email.trim());
        setPassword('');
      }
    } catch (err) {
      const detail = err.response?.data?.detail;
      if (typeof detail === 'string') {
        setAuthError(detail);
      } else if (err.response?.status === 422) {
        setAuthError('Valid email aur password daalein.');
      } else {
        setAuthError('Server se connect nahi ho paya. Backend chal raha hai?');
      }
    } finally {
      setAuthLoading(false);
    }
  };

  // ---------- history ----------
  const fetchHistory = async () => {
    if (!token) return;
    try {
      const res = await axios.get(`${API}/query/history`, {
        headers: { Authorization: `Bearer ${token}` },
      });
      setHistory(res.data);
    } catch (err) {
      if (err.response?.status === 401) {
        handleLogout('Session expire ho gaya. Dobara login karein.');
      }
    }
  };

  // ---------- query ----------
  const runQuery = async (q) => {
    if (!q.trim()) {
      setError('Please type a question.');
      return;
    }
    setLoading(true);
    setError('');
    setAnswer('');
    setSql('');
    setChartData(null);

    try {
      const res = await axios.post(
        `${API}/query/`,
        { question: q },
        { headers: { Authorization: `Bearer ${token}` } }
      );

      setAnswer(res.data.answer);
      setSql(res.data.sql || '');

      if (res.data.chart_data && res.data.chart_data.data) {
        const rows = res.data.chart_data.data;
        const type = detectChartType(rows);
        let finalRows = rows;

        // Time data ko purane se naye ke order mein lagao
        if (type === 'line') {
          const key = Object.keys(rows[0])[0];
          finalRows = [...rows].sort((a, b) =>
            String(a[key]).localeCompare(String(b[key]))
          );
        }

        setChartType(type);
        setChartData(finalRows);
      }
      fetchHistory();
    } catch (err) {
      if (err.response?.status === 401) {
        handleLogout('Session expire ho gaya. Dobara login karein.');
      } else {
        setError('Query failed. Backend check karein.');
      }
    } finally {
      setLoading(false);
    }
  };

  const handleSampleClick = (q) => {
    setQuestion(q);
    runQuery(q);
  };

  useEffect(() => {
    if (token) fetchHistory();
    // eslint-disable-next-line
  }, [token]);

  // ---------- chart ----------
  useEffect(() => {
    if (!chartData || chartData.length === 0 || !chartRef.current) return;

    const keys = Object.keys(chartData[0]);
    const xValues = chartData.map((item) => String(item[keys[0]]));
    const yValues = chartData.map((item) => Number(item[keys[1]]));

    let plotData;
    let layout;

    if (chartType === 'pie') {
      plotData = [
        {
          labels: xValues,
          values: yValues,
          type: 'pie',
          textinfo: 'label+percent',
          hole: 0.3,
        },
      ];
      layout = { width: 700, height: 400, title: 'Result' };
    } else if (chartType === 'line') {
      plotData = [
        {
          x: xValues,
          y: yValues,
          type: 'scatter',
          mode: 'lines+markers',
          line: { color: '#007bff', width: 3 },
          marker: { size: 8 },
        },
      ];
      layout = {
        width: 700,
        height: 400,
        title: 'Result',
        xaxis: { title: keys[0], type: 'category' },
        yaxis: { title: keys[1] },
      };
    } else {
      plotData = [
        {
          x: xValues,
          y: yValues,
          type: 'bar',
          marker: { color: '#007bff' },
        },
      ];
      layout = {
        width: 700,
        height: 400,
        title: 'Result',
        xaxis: { title: keys[0], type: 'category' },
        yaxis: { title: keys[1] },
      };
    }

    Plotly.newPlot(chartRef.current, plotData, layout);
  }, [chartData, chartType]);

  // ---------- UI ----------
  if (!token) {
    return (
      <div className="container">
        <h1>AI Business Intelligence</h1>

        <div className="card auth-card">
          <h2>{authMode === 'login' ? 'Login' : 'Create Account'}</h2>

          <form onSubmit={handleAuthSubmit} className="auth-form">
            <input
              type="email"
              placeholder="Email"
              value={email}
              onChange={(e) => setEmail(e.target.value)}
              autoComplete="email"
            />
            <input
              type="password"
              placeholder="Password"
              value={password}
              onChange={(e) => setPassword(e.target.value)}
              autoComplete={
                authMode === 'login' ? 'current-password' : 'new-password'
              }
            />
            <button type="submit" disabled={authLoading}>
              {authLoading
                ? 'Please wait...'
                : authMode === 'login'
                ? 'Login'
                : 'Register'}
            </button>
          </form>

          {authError && <p className="error">{authError}</p>}
          {authInfo && <p className="info">{authInfo}</p>}

          <p className="switch-mode">
            {authMode === 'login' ? (
              <>
                Account nahi hai?{' '}
                <span
                  onClick={() => {
                    setAuthMode('register');
                    setAuthError('');
                    setAuthInfo('');
                  }}
                >
                  Register karein
                </span>
              </>
            ) : (
              <>
                Pehle se account hai?{' '}
                <span
                  onClick={() => {
                    setAuthMode('login');
                    setAuthError('');
                    setAuthInfo('');
                  }}
                >
                  Login karein
                </span>
              </>
            )}
          </p>
        </div>
      </div>
    );
  }

  return (
    <div className="container">
      <div className="topbar">
        <h1>AI Business Intelligence</h1>
        <div className="user-box">
          <span>👤 {userEmail}</span>
          <button className="logout-btn" onClick={() => handleLogout()}>
            Logout
          </button>
        </div>
      </div>

      <div className="card">
        <h2>Ask a Question</h2>
        <input
          type="text"
          value={question}
          onChange={(e) => setQuestion(e.target.value)}
          onKeyDown={(e) => e.key === 'Enter' && runQuery(question)}
          placeholder="e.g., Which product generated highest revenue?"
        />
        <button onClick={() => runQuery(question)} disabled={loading}>
          {loading ? 'Analyzing...' : 'Ask AI'}
        </button>

        <div className="samples">
          {SAMPLE_QUESTIONS.map((q) => (
            <span
              key={q}
              className="chip"
              onClick={() => !loading && handleSampleClick(q)}
            >
              {q}
            </span>
          ))}
        </div>
      </div>

      {error && <p className="error">{error}</p>}

      {answer && (
        <div className="card result-card">
          <h2>💡 AI Insight</h2>
          <p style={{ whiteSpace: 'pre-line', lineHeight: 1.6 }}>{answer}</p>

          {sql && (
            <>
              <h3>Generated SQL</h3>
              <pre>{sql}</pre>
            </>
          )}
        </div>
      )}

      {chartData && chartData.length > 0 && (
        <div className="card">
          <h2>Visualization</h2>
          <div className="chart-switch">
            {CHART_TYPES.map((t) => (
              <button
                key={t.id}
                className={`chart-btn ${chartType === t.id ? 'active' : ''}`}
                onClick={() => setChartType(t.id)}
              >
                {t.label}
              </button>
            ))}
          </div>
          <div ref={chartRef}></div>
        </div>
      )}

      <div className="card">
        <h2>🕘 Query History</h2>
        {history.length === 0 ? (
          <p>Abhi koi history nahi hai.</p>
        ) : (
          history.map((h) => (
            <div
              key={h.id}
              className="history-item"
              onClick={() => {
                setQuestion(h.natural_language_query);
                runQuery(h.natural_language_query);
              }}
              title="Click karke dobara chalayein"
            >
              <span>{h.natural_language_query}</span>
              <span className={`badge badge-${h.status}`}>{h.status}</span>
            </div>
          ))
        )}
      </div>
    </div>
  );
}

export default App;