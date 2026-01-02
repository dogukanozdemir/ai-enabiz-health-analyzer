import React, { useState } from 'react';
import { BrowserRouter as Router, Routes, Route, Link, useLocation } from 'react-router-dom';
import { UserProvider } from './context/UserContext';
import UserSelector from './components/UserSelector';
import Dashboard from './pages/Dashboard';
import SessionSetup from './pages/SessionSetup';
import BloodTests from './pages/BloodTests';
import ImagingReports from './pages/ImagingReports';
import Analysis from './pages/Analysis';
import Export from './pages/Export';
import Chat from './pages/Chat';

function Navigation() {
  const location = useLocation();
  const [syncing, setSyncing] = useState(false);
  const [syncMessage, setSyncMessage] = useState('');
  
  const isActive = (path: string) => location.pathname === path ? 'active' : '';
  
  const handleSync = async () => {
    setSyncing(true);
    setSyncMessage('');
    
    try {
      const response = await fetch('http://localhost:8000/api/data/sync');
      if (!response.ok) {
        throw new Error('Sync failed');
      }
      const data = await response.json();
      setSyncMessage(`✓ Added ${data.blood_tests_added} tests, ${data.imaging_reports_added} reports`);
      setTimeout(() => setSyncMessage(''), 5000);
      // Refresh the page to show new data
      window.location.reload();
    } catch (err) {
      setSyncMessage('❌ Sync failed. Use browser extension or Setup page.');
      setTimeout(() => setSyncMessage(''), 5000);
    } finally {
      setSyncing(false);
    }
  };
  
  return (
    <nav className="nav">
      <div className="nav-container">
        <Link to="/" className="nav-brand">
          🏥 E-Nabız Health Analyzer
        </Link>
        <div style={{ display: 'flex', alignItems: 'center', gap: '20px', flex: 1 }}>
          <ul className="nav-links">
            <li>
              <Link to="/" className={`nav-link ${isActive('/')}`}>
                Dashboard
              </Link>
            </li>
            <li>
              <Link to="/tests" className={`nav-link ${isActive('/tests')}`}>
                Blood Tests
              </Link>
            </li>
            <li>
              <Link to="/imaging" className={`nav-link ${isActive('/imaging')}`}>
                Imaging
              </Link>
            </li>
            <li>
              <Link to="/analysis" className={`nav-link ${isActive('/analysis')}`}>
                AI Analysis
              </Link>
            </li>
            <li>
              <Link to="/chat" className={`nav-link ${isActive('/chat')}`}>
                💬 Chat
              </Link>
            </li>
            <li>
              <Link to="/export" className={`nav-link ${isActive('/export')}`}>
                Export
              </Link>
            </li>
            <li>
              <button 
                onClick={handleSync}
                disabled={syncing}
                className="nav-link"
                style={{ 
                  background: 'none',
                  border: 'none',
                  cursor: syncing ? 'wait' : 'pointer',
                  padding: 0,
                  font: 'inherit'
                }}
              >
                {syncing ? '⟳ Syncing...' : '🔄 Sync'}
              </button>
            </li>
          </ul>
          <div style={{ marginLeft: 'auto' }}>
            <UserSelector />
          </div>
        </div>
      </div>
      {syncMessage && (
        <div style={{
          position: 'fixed',
          top: '70px',
          right: '20px',
          padding: '10px 20px',
          background: syncMessage.includes('✓') ? '#d4edda' : '#f8d7da',
          color: syncMessage.includes('✓') ? '#155724' : '#721c24',
          borderRadius: '6px',
          boxShadow: '0 2px 8px rgba(0,0,0,0.1)',
          zIndex: 1000
        }}>
          {syncMessage}
        </div>
      )}
    </nav>
  );
}

function App() {
  return (
    <UserProvider>
      <Router>
        <Navigation />
        <div className="container">
          <Routes>
            <Route path="/" element={<Dashboard />} />
            <Route path="/setup" element={<SessionSetup />} />
            <Route path="/tests" element={<BloodTests />} />
            <Route path="/imaging" element={<ImagingReports />} />
            <Route path="/analysis" element={<Analysis />} />
            <Route path="/chat" element={<Chat />} />
            <Route path="/export" element={<Export />} />
          </Routes>
        </div>
      </Router>
    </UserProvider>
  );
}

export default App;

