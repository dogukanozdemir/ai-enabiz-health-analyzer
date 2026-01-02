import { useEffect, useState } from 'react';
import { dashboardApi } from '../services/api';
import { Link } from 'react-router-dom';
import { useUser } from '../context/UserContext';

interface DashboardData {
  stats: {
    total_tests: number;
    total_imaging_reports: number;
    out_of_range_count: number;
    recent_tests_count: number;
    categories_count: number;
  };
  out_of_range_tests: Array<{
    test_name: string;
    category_name: string;
    result_value: string;
    reference_range: string;
    test_date: string;
    status: string;
  }>;
  recent_activity: Array<{
    type: string;
    date: string;
    description: string;
    status: string;
  }>;
}

export default function Dashboard() {
  const { selectedUser } = useUser();
  const [data, setData] = useState<DashboardData | null>(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    if (selectedUser) {
      loadDashboard();
    }
  }, [selectedUser]);

  const loadDashboard = async () => {
    if (!selectedUser) return;
    
    try {
      const url = `http://localhost:8000/api/dashboard/status?user_id=${selectedUser.id}`;
      const response = await fetch(url);
      const responseData = await response.json();
      setData(responseData);
    } catch (err) {
      console.error('Error loading dashboard:', err);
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

  if (!data) {
    return (
      <div className="card">
        <div className="alert alert-info">
          <p>No data available. Please <Link to="/setup">setup your session</Link> first.</p>
        </div>
      </div>
    );
  }

  return (
    <div>
      <h1 style={{ marginBottom: '2rem' }}>Health Dashboard</h1>

      {/* Stats Cards */}
      <div className="grid grid-3" style={{ marginBottom: '2rem' }}>
        <div className="stats-card blue">
          <div className="stats-value">{data.stats.total_tests}</div>
          <div className="stats-label">Total Blood Tests</div>
        </div>
        
        <div className="stats-card green">
          <div className="stats-value">{data.stats.total_imaging_reports}</div>
          <div className="stats-label">Imaging Reports</div>
        </div>
        
        <div className="stats-card red">
          <div className="stats-value">{data.stats.out_of_range_count}</div>
          <div className="stats-label">Out of Range</div>
        </div>
      </div>

      <div className="grid grid-2">
        {/* Out of Range Tests */}
        <div className="card">
          <div className="card-header">
            <h2 className="card-title">⚠️ Out of Range Tests</h2>
            <Link to="/tests?status=out_of_reference" className="btn btn-secondary">
              View All
            </Link>
          </div>
          
          {data.out_of_range_tests.length === 0 ? (
            <p style={{ color: '#27ae60', fontWeight: 500 }}>
              ✓ All tests are within normal range!
            </p>
          ) : (
            <div className="test-list">
              {data.out_of_range_tests.slice(0, 5).map((test, index) => (
                <div key={index} className="test-item">
                  <div className="test-info">
                    <div className="test-name">{test.test_name}</div>
                    <div className="test-value">
                      Value: {test.result_value} (Ref: {test.reference_range})
                    </div>
                    <div className="test-date">
                      {new Date(test.test_date).toLocaleDateString()} - {test.category_name}
                    </div>
                  </div>
                  <span className="status-badge status-out-of-reference">
                    Out of Range
                  </span>
                </div>
              ))}
            </div>
          )}
        </div>

        {/* Recent Activity */}
        <div className="card">
          <div className="card-header">
            <h2 className="card-title">📋 Recent Activity</h2>
          </div>
          
          <div className="test-list">
            {data.recent_activity.map((activity, index) => (
              <div key={index} className="test-item">
                <div className="test-info">
                  <div className="test-name">
                    {activity.type === 'blood_test' ? '🩸' : '🔬'} {activity.description}
                  </div>
                  <div className="test-date">
                    {new Date(activity.date).toLocaleDateString()}
                  </div>
                </div>
                {activity.status && (
                  <span className={`status-badge status-${activity.status}`}>
                    {activity.status}
                  </span>
                )}
              </div>
            ))}
          </div>
        </div>
      </div>

      {/* Quick Actions */}
      <div className="card" style={{ marginTop: '2rem' }}>
        <h2 className="card-title" style={{ marginBottom: '1rem' }}>Quick Actions</h2>
        <div style={{ display: 'flex', gap: '1rem', flexWrap: 'wrap' }}>
          <Link to="/tests" className="btn btn-primary">
            View All Tests
          </Link>
          <Link to="/analysis" className="btn btn-primary">
            AI Analysis
          </Link>
          <Link to="/export" className="btn btn-secondary">
            Export Data
          </Link>
          <button 
            className="btn btn-success"
            onClick={loadDashboard}
          >
            Refresh Dashboard
          </button>
        </div>
        
        <div className="alert alert-info" style={{ marginTop: '1rem' }}>
          <strong>💡 Tip:</strong> Use the <strong>browser extension</strong> or click <strong>🔄 Sync</strong> in the menu to fetch latest data from e-Nabız.
        </div>
      </div>
    </div>
  );
}

