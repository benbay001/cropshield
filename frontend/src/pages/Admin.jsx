import { useState, useEffect, useRef } from 'react';
import { Database, Users, BarChart3, Settings, Loader2, Trash2, RefreshCw, AlertCircle, CheckCircle2, FileText, HardDrive, Upload } from 'lucide-react';
import api from '../api';

export default function Admin({ user }) {
  const [tab, setTab] = useState('ingest');
  const [users, setUsers] = useState([]);
  const [stats, setStats] = useState(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState('');
  const [message, setMessage] = useState('');
  const [ingesting, setIngesting] = useState(false);
  const [uploading, setUploading] = useState(false);
  const [uploadedFiles, setUploadedFiles] = useState([]);
  const fileInputRef = useRef(null);

  useEffect(() => {
    if (tab === 'users') fetchUsers();
    if (tab === 'stats') fetchStats();
  }, [tab]);

  const fetchUsers = async () => {
    setLoading(true);
    try {
      const res = await api.get('/api/admin/users');
      setUsers(res.data);
    } catch (err) {
      setError(err.response?.data?.detail || 'Erreur lors du chargement des utilisateurs');
    } finally {
      setLoading(false);
    }
  };

  const fetchStats = async () => {
    setLoading(true);
    try {
      const res = await api.get('/api/admin/stats');
      setStats(res.data);
    } catch (err) {
      setError(err.response?.data?.detail || 'Erreur lors du chargement des statistiques');
    } finally {
      setLoading(false);
    }
  };

  const deleteUser = async (userId) => {
    if (!window.confirm('Supprimer cet utilisateur ?')) return;
    try {
      await api.delete(`/api/admin/users/${userId}`);
      setUsers(users.filter((u) => u.id !== userId));
      setMessage('Utilisateur supprime');
    } catch (err) {
      setError(err.response?.data?.detail || 'Erreur lors de la suppression');
    }
  };

  const changeRole = async (userId, role) => {
    try {
      await api.put(`/api/admin/users/${userId}/role`, null, { params: { role } });
      setUsers(users.map((u) => u.id === userId ? { ...u, role } : u));
      setMessage('Role modifie');
    } catch (err) {
      setError(err.response?.data?.detail || 'Erreur lors du changement de role');
    }
  };

  const triggerIngestion = async () => {
    setIngesting(true);
    setError('');
    setMessage('');
    try {
      const res = await api.post('/api/admin/ingest');
      setMessage(res.data?.message || 'Ingestion terminee avec succes');
    } catch (err) {
      setError(err.response?.data?.detail || 'Erreur lors de l\'ingestion');
    } finally {
      setIngesting(false);
    }
  };

  const uploadPdfs = async (e) => {
    const files = Array.from(e.target.files);
    if (!files.length) return;
    setUploading(true);
    setError('');
    setMessage('');
    try {
      const formData = new FormData();
      files.forEach((f) => formData.append('files', f));
      const res = await api.post('/api/admin/upload-pdfs', formData, {
        headers: { 'Content-Type': 'multipart/form-data' },
      });
      setMessage(res.data?.message || 'PDFs uploades');
      setUploadedFiles(res.data?.files || []);
    } catch (err) {
      setError(err.response?.data?.detail || 'Erreur lors de l\'upload');
    } finally {
      setUploading(false);
      if (fileInputRef.current) fileInputRef.current.value = '';
    }
  };

  const formatDate = (dateStr) => {
    if (!dateStr) return '';
    const d = new Date(dateStr);
    return d.toLocaleDateString('fr-FR', { day: '2-digit', month: 'short', year: 'numeric' });
  };

  const cardStyle = {
    background: '#fff',
    borderRadius: '20px',
    padding: '24px',
    boxShadow: '0 4px 24px rgba(0,77,64,0.08)',
  };

  const tabStyle = (active) => ({
    padding: '10px 18px',
    border: 'none',
    borderRadius: '10px',
    background: active ? 'linear-gradient(135deg, #00897b, #004d40)' : '#f5f5f5',
    color: active ? '#fff' : '#004d40',
    fontWeight: active ? 600 : 500,
    fontSize: '13px',
    cursor: 'pointer',
    fontFamily: 'var(--font)',
    display: 'flex',
    alignItems: 'center',
    gap: '6px',
    transition: 'all 0.2s',
  });

  return (
    <div>
      <div style={{ display: 'flex', gap: '8px', marginBottom: '20px', flexWrap: 'wrap' }}>
        <button onClick={() => setTab('ingest')} style={tabStyle(tab === 'ingest')}>
          <Database size={16} /> Ingestion PDF
        </button>
        <button onClick={() => setTab('users')} style={tabStyle(tab === 'users')}>
          <Users size={16} /> Utilisateurs
        </button>
        <button onClick={() => setTab('stats')} style={tabStyle(tab === 'stats')}>
          <BarChart3 size={16} /> Statistiques
        </button>
        <button onClick={() => setTab('system')} style={tabStyle(tab === 'system')}>
          <Settings size={16} /> Systeme
        </button>
      </div>

      {error && (
        <div style={{ padding: '12px 16px', borderRadius: '10px', background: '#fee2e2', color: '#dc2626', fontSize: '13px', fontWeight: 500, marginBottom: '16px', display: 'flex', alignItems: 'center', gap: '8px' }}>
          <AlertCircle size={16} /> {error}
          <button onClick={() => setError('')} style={{ marginLeft: 'auto', background: 'none', border: 'none', cursor: 'pointer', color: '#dc2626', fontSize: '16px', fontFamily: 'var(--font)' }}>x</button>
        </div>
      )}

      {message && (
        <div style={{ padding: '12px 16px', borderRadius: '10px', background: '#dcfce7', color: '#16a34a', fontSize: '13px', fontWeight: 500, marginBottom: '16px', display: 'flex', alignItems: 'center', gap: '8px' }}>
          <CheckCircle2 size={16} /> {message}
          <button onClick={() => setMessage('')} style={{ marginLeft: 'auto', background: 'none', border: 'none', cursor: 'pointer', color: '#16a34a', fontSize: '16px', fontFamily: 'var(--font)' }}>x</button>
        </div>
      )}

      {tab === 'ingest' && (
        <div style={{ display: 'flex', flexDirection: 'column', gap: '16px' }}>
          <div style={cardStyle}>
            <h2 style={{ fontSize: '18px', fontWeight: 700, color: '#004d40', marginBottom: '12px', display: 'flex', alignItems: 'center', gap: '8px' }}>
              <Upload size={20} /> Uploader des PDFs
            </h2>
            <p style={{ color: '#6b7280', fontSize: '14px', marginBottom: '16px', lineHeight: 1.6 }}>
              Ajoutez des documents PDF agronomiques dans la base de connaissances.
            </p>
            <input
              ref={fileInputRef}
              type="file"
              accept=".pdf"
              multiple
              onChange={uploadPdfs}
              style={{ display: 'none' }}
            />
            <button
              onClick={() => fileInputRef.current?.click()}
              disabled={uploading}
              style={{
                width: '100%',
                padding: '14px',
                border: '2px dashed #00897b',
                borderRadius: '16px',
                background: uploading ? '#f5f5f5' : '#e0f2f1',
                color: '#004d40',
                fontSize: '15px',
                fontWeight: 700,
                cursor: uploading ? 'not-allowed' : 'pointer',
                minHeight: '52px',
                display: 'flex',
                alignItems: 'center',
                justifyContent: 'center',
                gap: '8px',
                fontFamily: 'var(--font)',
                transition: 'all 0.2s',
              }}
            >
              {uploading ? <Loader2 size={18} className="spin" /> : <Upload size={18} />}
              {uploading ? 'Upload en cours...' : 'Selectionner des PDFs'}
            </button>
            {uploadedFiles.length > 0 && (
              <div style={{ marginTop: '12px', display: 'flex', flexWrap: 'wrap', gap: '6px' }}>
                {uploadedFiles.map((f, i) => (
                  <span key={i} style={{ padding: '4px 10px', borderRadius: '8px', background: '#dcfce7', color: '#16a34a', fontSize: '12px', fontWeight: 500 }}>
                    {f}
                  </span>
                ))}
              </div>
            )}
          </div>

          <div style={cardStyle}>
            <h2 style={{ fontSize: '18px', fontWeight: 700, color: '#004d40', marginBottom: '12px', display: 'flex', alignItems: 'center', gap: '8px' }}>
              <Database size={20} /> Ingestion dans ChromaDB
            </h2>
            <p style={{ color: '#6b7280', fontSize: '14px', marginBottom: '20px', lineHeight: 1.6 }}>
              Apres l'upload, lancez l'ingestion pour indexer les PDFs dans la base vectorielle.
            </p>
            <button
              onClick={triggerIngestion}
              disabled={ingesting}
              style={{
                width: '100%',
                padding: '14px',
                border: 'none',
                borderRadius: '50px',
                background: ingesting ? '#9ca3af' : 'linear-gradient(135deg, #00897b, #004d40)',
                color: '#fff',
                fontSize: '15px',
                fontWeight: 700,
                cursor: ingesting ? 'not-allowed' : 'pointer',
                minHeight: '52px',
                display: 'flex',
                alignItems: 'center',
                justifyContent: 'center',
                gap: '8px',
                fontFamily: 'var(--font)',
              }}
            >
              {ingesting ? <Loader2 size={18} className="spin" /> : <Database size={18} />}
              {ingesting ? 'Ingestion en cours...' : 'Lancer l\'ingestion'}
            </button>
          </div>
        </div>
      )}

      {tab === 'users' && (
        <div style={cardStyle}>
          <h2 style={{ fontSize: '18px', fontWeight: 700, color: '#004d40', marginBottom: '16px', display: 'flex', alignItems: 'center', gap: '8px' }}>
            <Users size={20} /> Gestion des utilisateurs
          </h2>
          {loading ? (
            <div style={{ textAlign: 'center', padding: '40px' }}>
              <Loader2 size={32} color="#00897b" className="spin" />
            </div>
          ) : (
            <div style={{ display: 'flex', flexDirection: 'column', gap: '8px' }}>
              {users.map((u) => (
                <div key={u.id} style={{
                  display: 'flex',
                  alignItems: 'center',
                  gap: '12px',
                  padding: '14px 16px',
                  border: '2px solid #e0f2f1',
                  borderRadius: '12px',
                  background: '#fff',
                  flexWrap: 'wrap',
                }}>
                  <div style={{
                    width: '40px',
                    height: '40px',
                    borderRadius: '10px',
                    background: u.role === 'admin' ? 'linear-gradient(135deg, #ffd54f, #ffb300)' : 'linear-gradient(135deg, #00897b, #004d40)',
                    color: '#fff',
                    display: 'flex',
                    alignItems: 'center',
                    justifyContent: 'center',
                    fontWeight: 700,
                    fontSize: '14px',
                    flexShrink: 0,
                  }}>
                    {u.name ? u.name.substring(0, 2).toUpperCase() : '??'}
                  </div>
                  <div style={{ flex: 1, minWidth: 0 }}>
                    <div style={{ fontWeight: 600, fontSize: '14px', color: '#004d40' }}>{u.name}</div>
                    <div style={{ fontSize: '12px', color: '#9ca3af' }}>{u.email}</div>
                  </div>
                  <div style={{ fontSize: '11px', color: '#9ca3af' }}>
                    {formatDate(u.created_at)}
                  </div>
                  <select
                    value={u.role}
                    onChange={(e) => changeRole(u.id, e.target.value)}
                    style={{
                      padding: '6px 10px',
                      border: '2px solid #b2dfdb',
                      borderRadius: '8px',
                      fontSize: '12px',
                      fontWeight: 600,
                      color: '#004d40',
                      background: '#fff',
                      cursor: 'pointer',
                      fontFamily: 'var(--font)',
                      outline: 'none',
                    }}
                  >
                    <option value="user">User</option>
                    <option value="admin">Admin</option>
                  </select>
                  <button
                    onClick={() => deleteUser(u.id)}
                    style={{
                      width: '34px',
                      height: '34px',
                      borderRadius: '8px',
                      border: '2px solid #fee2e2',
                      background: '#fff',
                      color: '#ef4444',
                      cursor: 'pointer',
                      display: 'flex',
                      alignItems: 'center',
                      justifyContent: 'center',
                      flexShrink: 0,
                    }}
                  >
                    <Trash2 size={14} />
                  </button>
                </div>
              ))}
            </div>
          )}
        </div>
      )}

      {tab === 'stats' && (
        <div>
          {loading ? (
            <div style={{ ...cardStyle, textAlign: 'center', padding: '40px' }}>
              <Loader2 size={32} color="#00897b" className="spin" />
            </div>
          ) : stats ? (
            <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(200px, 1fr))', gap: '16px' }}>
              {[
                { label: 'Total Consultations', value: stats.total_consultations, icon: FileText, color: '#00897b' },
                { label: 'Total Utilisateurs', value: stats.total_users, icon: Users, color: '#00695c' },
                { label: 'Cultures Uniques', value: stats.unique_cultures, icon: Database, color: '#004d40' },
                { label: 'Confiance Moyenne', value: stats.avg_confidence ? `${Math.round(stats.avg_confidence * 100)}%` : 'N/A', icon: BarChart3, color: '#ffb300' },
              ].map((item, i) => (
                <div key={i} style={{ ...cardStyle, textAlign: 'center' }}>
                  <item.icon size={28} color={item.color} style={{ margin: '0 auto 10px', display: 'block' }} />
                  <div style={{ fontSize: '28px', fontWeight: 800, color: '#004d40', lineHeight: 1.2 }}>{item.value}</div>
                  <div style={{ fontSize: '13px', color: '#6b7280', marginTop: '4px' }}>{item.label}</div>
                </div>
              ))}
            </div>
          ) : (
            <div style={{ ...cardStyle, textAlign: 'center', padding: '40px' }}>
              <p style={{ color: '#9ca3af' }}>Aucune donnee disponible</p>
            </div>
          )}
        </div>
      )}

      {tab === 'system' && (
        <div style={cardStyle}>
          <h2 style={{ fontSize: '18px', fontWeight: 700, color: '#004d40', marginBottom: '16px', display: 'flex', alignItems: 'center', gap: '8px' }}>
            <HardDrive size={20} /> Etat du systeme
          </h2>
          <div style={{ display: 'flex', flexDirection: 'column', gap: '12px' }}>
            <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', padding: '14px 16px', border: '2px solid #e0f2f1', borderRadius: '12px' }}>
              <div style={{ display: 'flex', alignItems: 'center', gap: '10px' }}>
                <Database size={18} color="#00897b" />
                <span style={{ fontWeight: 600, fontSize: '14px', color: '#004d40' }}>ChromaDB</span>
              </div>
              <span style={{
                padding: '4px 12px',
                borderRadius: '20px',
                background: '#dcfce7',
                color: '#16a34a',
                fontSize: '12px',
                fontWeight: 600,
              }}>
                Actif
              </span>
            </div>
            <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', padding: '14px 16px', border: '2px solid #e0f2f1', borderRadius: '12px' }}>
              <div style={{ display: 'flex', alignItems: 'center', gap: '10px' }}>
                <FileText size={18} color="#00897b" />
                <span style={{ fontWeight: 600, fontSize: '14px', color: '#004d40' }}>Documents PDF indexes</span>
              </div>
              <span style={{ fontWeight: 700, fontSize: '14px', color: '#004d40' }}>Base de donnees active</span>
            </div>
            <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', padding: '14px 16px', border: '2px solid #e0f2f1', borderRadius: '12px' }}>
              <div style={{ display: 'flex', alignItems: 'center', gap: '10px' }}>
                <HardDrive size={18} color="#00897b" />
                <span style={{ fontWeight: 600, fontSize: '14px', color: '#004d40' }}>API Backend</span>
              </div>
              <span style={{
                padding: '4px 12px',
                borderRadius: '20px',
                background: '#dcfce7',
                color: '#16a34a',
                fontSize: '12px',
                fontWeight: 600,
              }}>
                En ligne
              </span>
            </div>
          </div>
          <button
            onClick={() => { fetchUsers(); fetchStats(); }}
            style={{
              marginTop: '20px',
              width: '100%',
              padding: '12px',
              border: '2px solid #b2dfdb',
              borderRadius: '50px',
              background: '#fff',
              color: '#004d40',
              fontSize: '14px',
              fontWeight: 600,
              cursor: 'pointer',
              display: 'flex',
              alignItems: 'center',
              justifyContent: 'center',
              gap: '8px',
              fontFamily: 'var(--font)',
            }}
          >
            <RefreshCw size={16} /> Actualiser
          </button>
        </div>
      )}

      <style>{`
        @keyframes spin { from { transform: rotate(0deg); } to { transform: rotate(360deg); } }
        .spin { animation: spin 1s linear infinite; }
        select option { background: #fff; color: #004d40; }
      `}</style>
    </div>
  );
}
