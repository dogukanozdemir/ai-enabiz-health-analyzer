import { useEffect, useState } from 'react';
import { imagingApi } from '../services/api';
import { useUser } from '../context/UserContext';

interface ImagingReport {
  id: number;
  report_date: string;
  hospital_name: string | null;
  imaging_type: string | null;
  body_part: string | null;
  description: string | null;
  report_text: string | null;
  findings: string | null;
  image_available: number;
}

export default function ImagingReports() {
  const { selectedUser } = useUser();
  const [reports, setReports] = useState<ImagingReport[]>([]);
  const [selectedReport, setSelectedReport] = useState<ImagingReport | null>(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    if (selectedUser) {
      loadReports();
    }
  }, [selectedUser]);

  const loadReports = async () => {
    if (!selectedUser) return;
    
    try {
      const url = `http://localhost:8000/api/imaging?user_id=${selectedUser.id}`;
      const response = await fetch(url);
      const data = await response.json();
      setReports(data);
    } catch (err) {
      console.error('Error loading reports:', err);
    } finally {
      setLoading(false);
    }
  };

  if (loading) {
    return (
      <div className="loading">
        <div className="spinner"></div>
      </div>
    );
  }

  if (reports.length === 0) {
    return (
      <div className="card">
        <div className="alert alert-info">
          <p>No imaging reports found. Please sync your data first.</p>
        </div>
      </div>
    );
  }

  return (
    <div>
      <h1 style={{ marginBottom: '2rem' }}>Imaging Reports</h1>

      {/* Report Detail Modal */}
      {selectedReport && (
        <div className="card" style={{ marginBottom: '2rem', background: '#f8f9fa' }}>
          <div className="card-header">
            <h2 className="card-title">Report Details</h2>
            <button 
              className="btn btn-secondary"
              onClick={() => setSelectedReport(null)}
            >
              Close
            </button>
          </div>

          <div>
            <p><strong>Date:</strong> {new Date(selectedReport.report_date).toLocaleDateString()}</p>
            <p><strong>Hospital:</strong> {selectedReport.hospital_name}</p>
            <p><strong>Type:</strong> {selectedReport.imaging_type || 'N/A'}</p>
            <p><strong>Body Part:</strong> {selectedReport.body_part || 'N/A'}</p>
            <p><strong>Description:</strong> {selectedReport.description}</p>
            
            {selectedReport.report_text && (
              <div style={{ marginTop: '1rem' }}>
                <strong>Full Report:</strong>
                <div style={{ 
                  background: 'white', 
                  padding: '1rem', 
                  borderRadius: '6px',
                  marginTop: '0.5rem',
                  whiteSpace: 'pre-wrap'
                }}>
                  {selectedReport.report_text}
                </div>
              </div>
            )}

            {selectedReport.findings && (
              <div style={{ marginTop: '1rem' }}>
                <strong>Findings:</strong>
                <div style={{ 
                  background: 'white', 
                  padding: '1rem', 
                  borderRadius: '6px',
                  marginTop: '0.5rem'
                }}>
                  {selectedReport.findings}
                </div>
              </div>
            )}
          </div>
        </div>
      )}

      {/* Reports List */}
      <div className="grid grid-2">
        {reports.map(report => (
          <div key={report.id} className="card" style={{ cursor: 'pointer' }}>
            <div onClick={() => setSelectedReport(report)}>
              <div style={{ display: 'flex', justifyContent: 'space-between', marginBottom: '0.5rem' }}>
                <span style={{ fontWeight: 600, fontSize: '1.1rem' }}>
                  {report.imaging_type || '🔬 Imaging'}
                </span>
                <span style={{ color: '#666' }}>
                  {new Date(report.report_date).toLocaleDateString()}
                </span>
              </div>

              <p style={{ color: '#666', marginBottom: '0.5rem' }}>
                <strong>Body Part:</strong> {report.body_part || report.description}
              </p>

              <p style={{ color: '#999', fontSize: '0.9rem' }}>
                {report.hospital_name}
              </p>

              {report.image_available === 1 && (
                <span className="status-badge status-normal" style={{ marginTop: '0.5rem' }}>
                  📷 Images Available
                </span>
              )}
            </div>

            <button
              className="btn btn-primary"
              style={{ marginTop: '1rem', width: '100%' }}
              onClick={() => setSelectedReport(report)}
            >
              View Details
            </button>
          </div>
        ))}
      </div>
    </div>
  );
}

