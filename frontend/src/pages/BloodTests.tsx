import { useEffect, useState } from 'react';
import { testsApi } from '../services/api';
import TrendChart from '../components/TrendChart';
import { useUser } from '../context/UserContext';

interface Test {
  id: number;
  test_date: string;
  test_name: string;
  result_value: string;
  result_value_numeric: number | null;
  result_unit: string | null;
  reference_range: string | null;
  status: string | null;
  hospital_name: string | null;
  category_name: string | null;
}

export default function BloodTests() {
  const { selectedUser } = useUser();
  const [groupedTests, setGroupedTests] = useState<Record<string, Test[]>>({});
  const [selectedTest, setSelectedTest] = useState<string | null>(null);
  const [testHistory, setTestHistory] = useState<any>(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    if (selectedUser) {
      loadTests();
    }
  }, [selectedUser]);

  const loadTests = async () => {
    if (!selectedUser) return;
    
    try {
      const url = `http://localhost:8000/api/tests/grouped?user_id=${selectedUser.id}`;
      const response = await fetch(url);
      const data = await response.json();
      setGroupedTests(data);
    } catch (err) {
      console.error('Error loading tests:', err);
    } finally {
      setLoading(false);
    }
  };

  const loadTestHistory = async (testName: string) => {
    if (!selectedUser) return;
    
    try {
      const url = `http://localhost:8000/api/tests/history/${encodeURIComponent(testName)}?user_id=${selectedUser.id}`;
      const response = await fetch(url);
      const data = await response.json();
      setTestHistory(data);
      setSelectedTest(testName);
    } catch (err) {
      console.error('Error loading test history:', err);
    }
  };

  if (loading) {
    return (
      <div className="loading">
        <div className="spinner"></div>
      </div>
    );
  }

  const categories = Object.keys(groupedTests);

  if (categories.length === 0) {
    return (
      <div className="card">
        <div className="alert alert-info">
          <p>No blood tests found. Please sync your data first.</p>
        </div>
      </div>
    );
  }

  return (
    <div>
      <h1 style={{ marginBottom: '2rem' }}>Blood Tests</h1>

      {/* Test History Modal/Section */}
      {selectedTest && testHistory && (
        <div className="card" style={{ marginBottom: '2rem' }}>
          <div className="card-header">
            <h2 className="card-title">📈 Trend: {selectedTest}</h2>
            <button 
              className="btn btn-secondary"
              onClick={() => setSelectedTest(null)}
            >
              Close
            </button>
          </div>
          
          <TrendChart 
            data={testHistory.history}
            testName={selectedTest}
            unit={testHistory.history[0]?.unit}
          />

          <div style={{ marginTop: '1rem' }}>
            <h3>History</h3>
            <div className="test-list">
              {testHistory.history.map((point: any, index: number) => (
                <div key={index} className="test-item">
                  <div className="test-info">
                    <div className="test-date">
                      {new Date(point.date).toLocaleDateString()}
                    </div>
                    <div className="test-value">
                      {point.value_str} {point.unit} (Ref: {point.reference_range})
                    </div>
                  </div>
                  <span className={`status-badge status-${point.status || 'unknown'}`}>
                    {point.status || 'unknown'}
                  </span>
                </div>
              ))}
            </div>
          </div>
        </div>
      )}

      {/* Grouped Tests by Category */}
      {categories.map(category => (
        <div key={category} className="card" style={{ marginBottom: '2rem' }}>
          <div className="card-header">
            <h2 className="card-title">{category}</h2>
            <span style={{ color: '#666' }}>
              {groupedTests[category].length} tests
            </span>
          </div>

          <div className="test-list">
            {/* Get unique test names in this category */}
            {Array.from(new Set(groupedTests[category].map(t => t.test_name))).map(testName => {
              // Get most recent test with this name
              const recentTest = groupedTests[category]
                .filter(t => t.test_name === testName)
                .sort((a, b) => new Date(b.test_date).getTime() - new Date(a.test_date).getTime())[0];
              
              // Count how many times this test appears
              const count = groupedTests[category].filter(t => t.test_name === testName).length;

              return (
                <div key={testName} className="test-item">
                  <div className="test-info">
                    <div className="test-name">{testName}</div>
                    <div className="test-value">
                      Latest: {recentTest.result_value} {recentTest.result_unit || ''} 
                      {recentTest.reference_range && ` (Ref: ${recentTest.reference_range})`}
                    </div>
                    <div className="test-date">
                      {new Date(recentTest.test_date).toLocaleDateString()} 
                      {count > 1 && ` - ${count} data points`}
                    </div>
                  </div>
                  <div style={{ display: 'flex', alignItems: 'center', gap: '0.5rem' }}>
                    <span className={`status-badge status-${recentTest.status || 'unknown'}`}>
                      {recentTest.status || 'unknown'}
                    </span>
                    {count > 1 && (
                      <button
                        className="btn btn-primary"
                        style={{ padding: '0.5rem 1rem' }}
                        onClick={() => loadTestHistory(testName)}
                      >
                        View Trend
                      </button>
                    )}
                  </div>
                </div>
              );
            })}
          </div>
        </div>
      ))}
    </div>
  );
}

