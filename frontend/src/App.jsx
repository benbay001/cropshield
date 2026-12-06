import { Routes, Route, Navigate } from 'react-router-dom';
import { useState, useEffect } from 'react';
import Login from './pages/Login';
import Diagnostic from './pages/Diagnostic';
import History from './pages/History';
import Weather from './pages/Weather';
import Settings from './pages/Settings';
import Admin from './pages/Admin';
import ChefAntenne from './pages/ChefAntenne';
import Sidebar from './components/Sidebar';
import Header from './components/Header';

function ProtectedRoute({ user, children }) {
  if (!user) return <Navigate to="/login" replace />;
  return children;
}

function App() {
  const [user, setUser] = useState(null);

  useEffect(() => {
    const stored = localStorage.getItem('user');
    if (stored) {
      try {
        setUser(JSON.parse(stored));
      } catch {
        localStorage.removeItem('user');
      }
    }
  }, []);

  const handleLogin = (userData) => {
    setUser(userData);
    localStorage.setItem('user', JSON.stringify(userData));
  };

  const handleLogout = () => {
    setUser(null);
    localStorage.removeItem('user');
  };

  if (!user) {
    return (
      <Routes>
        <Route path="/login" element={<Login onLogin={handleLogin} />} />
        <Route path="*" element={<Navigate to="/login" replace />} />
      </Routes>
    );
  }

  return (
    <div style={{ display: 'flex', minHeight: '100vh', width: '100%' }}>
      <Sidebar user={user} onLogout={handleLogout} />
      <div className="main-content" style={{ flex: 1, display: 'flex', flexDirection: 'column', maxWidth: '1200px', width: '100%' }}>
        <Header user={user} onLogout={handleLogout} />
        <main style={{ flex: 1, padding: '24px 32px 40px' }}>
          <Routes>
            <Route path="/diagnostic" element={<ProtectedRoute user={user}><Diagnostic user={user} /></ProtectedRoute>} />
            <Route path="/history" element={<ProtectedRoute user={user}><History user={user} /></ProtectedRoute>} />
            <Route path="/weather" element={<ProtectedRoute user={user}><Weather user={user} /></ProtectedRoute>} />
            <Route path="/settings" element={<ProtectedRoute user={user}><Settings user={user} setUser={setUser} /></ProtectedRoute>} />
            <Route path="/admin" element={<ProtectedRoute user={user}><Admin user={user} /></ProtectedRoute>} />
            <Route path="/chef-antenne" element={<ProtectedRoute user={user}><ChefAntenne user={user} /></ProtectedRoute>} />
            <Route path="/" element={<Navigate to="/diagnostic" replace />} />
            <Route path="*" element={<Navigate to="/diagnostic" replace />} />
          </Routes>
        </main>
      </div>
    </div>
  );
}

export default App;
