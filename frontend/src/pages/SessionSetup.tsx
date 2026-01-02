import { useState } from 'react';
import { sessionApi, syncApi } from '../services/api';

export default function SessionSetup() {
  const [sessionData, setSessionData] = useState('');
  const [loading, setLoading] = useState(false);
  const [message, setMessage] = useState<{ type: 'success' | 'error'; text: string } | null>(null);

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setLoading(true);
    setMessage(null);

    try {
      // Parse session data JSON
      const parsedData = JSON.parse(sessionData);
      
      // Store session
      await sessionApi.login(parsedData);
      
      setMessage({ type: 'success', text: 'Session saved successfully!' });
      
      // Optionally trigger sync
      setTimeout(async () => {
        try {
          setMessage({ type: 'success', text: 'Syncing data from e-Nabız...' });
          const syncResponse = await syncApi.syncData();
          setMessage({ 
            type: 'success', 
            text: `Sync complete! Added ${syncResponse.data.blood_tests_added} tests and ${syncResponse.data.imaging_reports_added} reports.` 
          });
        } catch (err) {
          setMessage({ type: 'error', text: 'Error syncing data. Please try again.' });
        }
      }, 1000);
      
    } catch (err: any) {
      setMessage({ 
        type: 'error', 
        text: err.response?.data?.detail || 'Invalid JSON format. Please check your session data.' 
      });
    } finally {
      setLoading(false);
    }
  };

  const exampleData = {
    cookies: {
      ".EnabizSESSIONID": "your-session-cookie-value-here",
      "SAGLIK014b2321": "your-saglik-cookie-value-here",
      ".AspNetCore.Antiforgery.xxxxx": "your-antiforgery-cookie"
    },
    headers: {
      "User-Agent": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36"
    }
  };

  return (
    <div>
      <div className="card">
        <h1 className="card-title">Session Setup (Manual Method)</h1>
        
        <div className="alert alert-info">
          <strong>💡 Recommended: Use Browser Extension</strong>
          <p style={{ marginTop: '0.5rem' }}>
            For easier setup, install the browser extension from the <code>browser-extension/</code> folder.
            It captures your session automatically with just 2 clicks!
          </p>
          <p style={{ marginTop: '0.5rem' }}>
            See <a href="https://github.com/your-repo/blob/main/browser-extension/INSTALL.md" target="_blank" rel="noopener noreferrer">INSTALL.md</a> for extension setup.
          </p>
        </div>

        <div className="alert alert-info">
          <strong>Manual Method (Troubleshooting):</strong>
          <ol style={{ marginTop: '1rem', marginLeft: '1.5rem' }}>
            <li>Login to <a href="https://enabiz.gov.tr" target="_blank" rel="noopener noreferrer">e-Nabız</a></li>
            <li>Open browser developer tools (F12)</li>
            <li>Go to the "Application" or "Storage" tab</li>
            <li>Find cookies: <code>.EnabizSESSIONID</code> and <code>SAGLIK*</code></li>
            <li>Paste the JSON formatted session data below</li>
          </ol>
        </div>

        <form onSubmit={handleSubmit}>
          <div className="form-group">
            <label className="form-label">Session Data (JSON format)</label>
            <textarea
              className="form-textarea"
              value={sessionData}
              onChange={(e) => setSessionData(e.target.value)}
              placeholder={JSON.stringify(exampleData, null, 2)}
              required
            />
          </div>

          {message && (
            <div className={`alert alert-${message.type === 'success' ? 'success' : 'error'}`}>
              {message.text}
            </div>
          )}

          <button 
            type="submit" 
            className="btn btn-primary" 
            disabled={loading}
          >
            {loading ? 'Saving...' : 'Save Session & Sync Data'}
          </button>
        </form>
      </div>

      <div className="card" style={{ marginTop: '2rem' }}>
        <h2 className="card-title">Example Session Data Format</h2>
        <pre style={{ 
          background: '#f5f5f5', 
          padding: '1rem', 
          borderRadius: '6px',
          overflow: 'auto'
        }}>
          {JSON.stringify(exampleData, null, 2)}
        </pre>
      </div>
    </div>
  );
}

