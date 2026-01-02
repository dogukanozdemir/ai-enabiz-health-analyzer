import { useState } from 'react';
import { exportApi } from '../services/api';

export default function Export() {
  const [format, setFormat] = useState('json');
  const [loading, setLoading] = useState(false);
  const [exportedData, setExportedData] = useState<any>(null);

  const handleExport = async () => {
    setLoading(true);
    try {
      const response = await exportApi.exportData(format);
      setExportedData(response.data);
    } catch (err) {
      console.error('Error exporting data:', err);
      alert('Failed to export data');
    } finally {
      setLoading(false);
    }
  };

  const downloadData = () => {
    if (!exportedData) return;

    const dataStr = format === 'json' 
      ? JSON.stringify(exportedData, null, 2)
      : exportedData;
    
    const dataBlob = new Blob([dataStr], { 
      type: format === 'json' ? 'application/json' : 'text/markdown' 
    });
    
    const url = URL.createObjectURL(dataBlob);
    const link = document.createElement('a');
    link.href = url;
    link.download = `health-data-export.${format === 'json' ? 'json' : 'md'}`;
    document.body.appendChild(link);
    link.click();
    document.body.removeChild(link);
    URL.revokeObjectURL(url);
  };

  const copyToClipboard = () => {
    if (!exportedData) return;

    const dataStr = format === 'json' 
      ? JSON.stringify(exportedData, null, 2)
      : exportedData;
    
    navigator.clipboard.writeText(dataStr);
    alert('Copied to clipboard!');
  };

  return (
    <div>
      <h1 style={{ marginBottom: '2rem' }}>Export Health Data</h1>

      <div className="card">
        <h2 className="card-title">Export Settings</h2>

        <div className="form-group">
          <label className="form-label">Export Format</label>
          <select 
            className="form-input"
            value={format}
            onChange={(e) => setFormat(e.target.value)}
          >
            <option value="json">JSON (Structured)</option>
            <option value="markdown">Markdown (Human-readable)</option>
          </select>
        </div>

        <div className="alert alert-info">
          <p><strong>JSON Format:</strong> Structured data ideal for LLM analysis or data processing</p>
          <p style={{ marginTop: '0.5rem' }}>
            <strong>Markdown Format:</strong> Human-readable format good for sharing or documentation
          </p>
        </div>

        <button 
          className="btn btn-primary"
          onClick={handleExport}
          disabled={loading}
        >
          {loading ? 'Exporting...' : 'Export Data'}
        </button>
      </div>

      {exportedData && (
        <div className="card" style={{ marginTop: '2rem' }}>
          <div className="card-header">
            <h2 className="card-title">Exported Data</h2>
            <div style={{ display: 'flex', gap: '0.5rem' }}>
              <button className="btn btn-primary" onClick={copyToClipboard}>
                Copy to Clipboard
              </button>
              <button className="btn btn-success" onClick={downloadData}>
                Download File
              </button>
            </div>
          </div>

          <pre style={{ 
            background: '#f5f5f5', 
            padding: '1.5rem', 
            borderRadius: '8px',
            overflow: 'auto',
            maxHeight: '500px',
            fontSize: '0.85rem',
            lineHeight: '1.4'
          }}>
            {format === 'json' 
              ? JSON.stringify(exportedData, null, 2)
              : exportedData
            }
          </pre>
        </div>
      )}

      <div className="card" style={{ marginTop: '2rem' }}>
        <h2 className="card-title">Using Exported Data with LLMs</h2>
        
        <p style={{ marginBottom: '1rem' }}>
          You can use the exported data to get insights from ChatGPT, Claude, or other LLMs:
        </p>

        <ol style={{ marginLeft: '1.5rem', lineHeight: '1.8' }}>
          <li>Export your data in JSON format</li>
          <li>Copy the exported data</li>
          <li>Open ChatGPT or Claude</li>
          <li>Use a prompt like:</li>
        </ol>

        <pre style={{ 
          background: '#f8f9fa', 
          padding: '1rem', 
          borderRadius: '6px',
          marginTop: '1rem',
          fontSize: '0.9rem'
        }}>
{`"I have my health data from blood tests and imaging reports.
Please analyze this data and provide insights about:
1. Overall health trends
2. Any concerning patterns
3. Tests that are out of normal range
4. Recommendations for follow-up

Here's my data:
[Paste your exported data here]"`}
        </pre>
      </div>
    </div>
  );
}

