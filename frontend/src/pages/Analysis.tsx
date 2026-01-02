import { useState, useEffect } from 'react';
import { analysisApi } from '../services/api';
import ReactMarkdown from 'react-markdown';
import remarkGfm from 'remark-gfm';
import { useUser } from '../context/UserContext';

interface AnalysisHistoryItem {
  id: number;
  analysis_type: string;
  llm_provider: string;
  model_name: string;
  response: string;
  created_at: string;
}

export default function Analysis() {
  const { selectedUser } = useUser();
  const [analysisType, setAnalysisType] = useState('health_insights');
  const [loading, setLoading] = useState(false);
  const [result, setResult] = useState<string | null>(null);
  const [history, setHistory] = useState<AnalysisHistoryItem[]>([]);

  useEffect(() => {
    if (selectedUser) {
      loadHistory();
    }
  }, [selectedUser]);

  const loadHistory = async () => {
    if (!selectedUser) return;
    
    try {
      const url = `http://localhost:8000/api/analysis/history?user_id=${selectedUser.id}&limit=5`;
      const response = await fetch(url);
      const data = await response.json();
      setHistory(data);
    } catch (err) {
      console.error('Error loading history:', err);
    }
  };

  const runAnalysis = async () => {
    if (!selectedUser) {
      setResult('Please select a user profile first.');
      return;
    }

    setLoading(true);
    setResult(null);

    try {
      const response = await fetch('http://localhost:8000/api/analysis/analyze', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          analysis_type: analysisType,
          user_id: selectedUser.id
        })
      });
      
      if (!response.ok) {
        throw new Error(`HTTP ${response.status}`);
      }
      
      const data = await response.json();
      setResult(data.response);
      loadHistory(); // Refresh history
    } catch (err: any) {
      setResult(`Error: ${err.message || 'Failed to run analysis'}`);
    } finally {
      setLoading(false);
    }
  };

  if (!selectedUser) {
    return (
      <div>
        <h1 style={{ marginBottom: '2rem' }}>AI Health Analysis</h1>
        <div className="card">
          <div className="alert alert-info">
            <p>Please select a user profile to view AI analysis.</p>
          </div>
        </div>
      </div>
    );
  }

  return (
    <div>
      <h1 style={{ marginBottom: '2rem' }}>AI Health Analysis - {selectedUser.name}</h1>

      <div className="card">
        <h2 className="card-title">Run New Analysis</h2>

        <div className="form-group">
          <label className="form-label">Analysis Type</label>
          <select 
            className="form-input"
            value={analysisType}
            onChange={(e) => setAnalysisType(e.target.value)}
          >
            <option value="health_insights">Overall Health Insights</option>
            <option value="test_trend">Single Test Trend Analysis</option>
          </select>
        </div>

        <button 
          className="btn btn-primary"
          onClick={runAnalysis}
          disabled={loading}
        >
          {loading ? 'Analyzing...' : 'Run Analysis'}
        </button>

        {loading && (
          <div className="loading" style={{ marginTop: '2rem' }}>
            <div className="spinner"></div>
            <p style={{ marginTop: '1rem' }}>AI is analyzing your health data...</p>
          </div>
        )}

        {result && (
          <div style={{ marginTop: '2rem' }}>
            <h3>Analysis Result</h3>
            <div style={{ 
              background: '#ffffff', 
              padding: '1.5rem', 
              borderRadius: '8px',
              border: '1px solid #e0e0e0',
              lineHeight: '1.8'
            }} className="markdown-content">
              <ReactMarkdown 
                remarkPlugins={[remarkGfm]}
                components={{
                  h2: ({node, ...props}) => <h2 style={{color: '#2c3e50', marginTop: '1.5rem', marginBottom: '0.8rem', borderBottom: '2px solid #3498db', paddingBottom: '0.5rem'}} {...props} />,
                  h3: ({node, ...props}) => <h3 style={{color: '#34495e', marginTop: '1.2rem', marginBottom: '0.6rem'}} {...props} />,
                  ul: ({node, ...props}) => <ul style={{marginLeft: '1.5rem', marginBottom: '1rem'}} {...props} />,
                  ol: ({node, ...props}) => <ol style={{marginLeft: '1.5rem', marginBottom: '1rem'}} {...props} />,
                  li: ({node, ...props}) => <li style={{marginBottom: '0.5rem'}} {...props} />,
                  p: ({node, ...props}) => <p style={{marginBottom: '1rem'}} {...props} />,
                  strong: ({node, ...props}) => <strong style={{color: '#2c3e50', fontWeight: 600}} {...props} />,
                }}
              >
                {result}
              </ReactMarkdown>
            </div>
          </div>
        )}
      </div>

      {/* Analysis History */}
      {history.length > 0 && (
        <div className="card" style={{ marginTop: '2rem' }}>
          <h2 className="card-title">Previous Analyses</h2>

          {history.map(item => (
            <div 
              key={item.id}
              style={{ 
                borderBottom: '1px solid #e0e0e0',
                paddingBottom: '1.5rem',
                marginBottom: '1.5rem'
              }}
            >
              <div style={{ 
                display: 'flex', 
                justifyContent: 'space-between',
                marginBottom: '0.5rem'
              }}>
                <span style={{ fontWeight: 600 }}>
                  {item.analysis_type.replace('_', ' ').toUpperCase()}
                </span>
                <span style={{ color: '#666', fontSize: '0.9rem' }}>
                  {new Date(item.created_at).toLocaleString()}
                </span>
              </div>

              <div style={{ 
                fontSize: '0.85rem', 
                color: '#999',
                marginBottom: '0.5rem'
              }}>
                {item.llm_provider} - {item.model_name}
              </div>

              <div style={{ 
                background: '#ffffff', 
                padding: '1rem', 
                borderRadius: '6px',
                border: '1px solid #e0e0e0',
                fontSize: '0.95rem',
                lineHeight: '1.6',
                maxHeight: '300px',
                overflow: 'auto'
              }} className="markdown-content">
                <ReactMarkdown remarkPlugins={[remarkGfm]}>
                  {item.response}
                </ReactMarkdown>
              </div>
            </div>
          ))}
        </div>
      )}

      <div className="alert alert-info" style={{ marginTop: '2rem' }}>
        <strong>Note:</strong> This analysis is provided for informational purposes only 
        and should not be considered medical advice. Always consult with healthcare 
        professionals for medical decisions.
      </div>
    </div>
  );
}

