import { useState, useEffect } from 'react';
import { ChevronDown, ChevronUp, FileText, Download, Loader2, AlertCircle, FilePlus, Search, X } from 'lucide-react';
import { Capacitor } from '@capacitor/core';
import api from '../api';
import { useT } from '../useT';

const isNative = Capacitor.isNativePlatform();

export default function History({ user }) {
  const [consultations, setConsultations] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');
  const [filterCrop, setFilterCrop] = useState('');
  const [searchQuery, setSearchQuery] = useState('');
  const [expandedId, setExpandedId] = useState(null);

  const { t } = useT();

  useEffect(() => {
    fetchConsultations();
  }, []);

  const fetchConsultations = async () => {
    setLoading(true);
    try {
      const role = user.role === 'admin' ? 'admin' : 'user';
      const res = await api.get('/api/consultations', { params: { user_id: user.id, limit: 50, role } });
      setConsultations(res.data);
    } catch (err) {
      setError(err.response?.data?.detail || 'Erreur lors du chargement de l\'historique');
    } finally {
      setLoading(false);
    }
  };

  const downloadPdf = async (consultationId, crop) => {
    try {
      const baseUrl = api.defaults.baseURL || '';
      if (isNative) {
        window.open(`${baseUrl}/api/consultations/${consultationId}/pdf`, '_system');
        return;
      }
      const res = await api.get(`/api/consultations/${consultationId}/pdf`, { responseType: 'blob' });
      const url = URL.createObjectURL(res.data);
      const a = document.createElement('a');
      a.href = url;
      a.download = `diagnostic_${crop}_${consultationId}.pdf`;
      a.click();
      URL.revokeObjectURL(url);
    } catch {
      setError('Erreur lors du telechargement du PDF');
    }
  };

  const [generatingPdf, setGeneratingPdf] = useState(null);

  const generatePdf = async (consultationId) => {
    setGeneratingPdf(consultationId);
    try {
      await api.get(`/api/consultations/${consultationId}/pdf`);
      fetchConsultations();
    } catch {
      setError('Erreur lors de la generation du PDF');
    } finally {
      setGeneratingPdf(null);
    }
  };

  const formatDate = (dateStr) => {
    if (!dateStr) return '';
    if (typeof dateStr === 'string' && dateStr.includes('/') && dateStr.includes(' ')) {
      return dateStr;
    }
    const d = new Date(dateStr);
    if (isNaN(d.getTime())) return dateStr;
    return d.toLocaleDateString('fr-FR', { day: '2-digit', month: 'short', year: 'numeric', hour: '2-digit', minute: '2-digit' });
  };

  const uniqueCrops = [...new Set(consultations.map((c) => c.crop).filter(Boolean))];
  const filtered = consultations.filter((c) => {
    if (filterCrop && c.crop !== filterCrop) return false;
    if (searchQuery) {
      const q = searchQuery.toLowerCase();
      const searchable = [c.crop, c.environment, c.location, c.user_notes, c.answer].filter(Boolean).join(' ').toLowerCase();
      if (!searchable.includes(q)) return false;
    }
    return true;
  });

  const inputStyle = {
    width: '100%',
    padding: '12px 14px',
    border: '2px solid #b2dfdb',
    borderRadius: '12px',
    fontSize: '14px',
    color: '#004d40',
    background: '#fff',
    outline: 'none',
    fontFamily: 'var(--font)',
  };

  const cardStyle = {
    background: '#fff',
    borderRadius: '20px',
    padding: '24px',
    boxShadow: '0 4px 24px rgba(0,77,64,0.08)',
    marginBottom: '16px',
  };

  return (
    <div>
      <div style={cardStyle}>
        <div style={{ display: 'flex', alignItems: 'center', gap: '12px', marginBottom: '20px', flexWrap: 'wrap' }}>
          <h2 style={{ fontSize: '18px', fontWeight: 700, color: '#004d40', margin: 0 }}>
            {t('histTitle')} ({filtered.length})
          </h2>
          <div style={{ marginLeft: 'auto', display: 'flex', gap: '10px', flexWrap: 'wrap', alignItems: 'center' }}>
            <div style={{ position: 'relative', minWidth: '260px', flex: 1 }}>
              <Search size={16} color="#9ca3af" style={{ position: 'absolute', left: '12px', top: '50%', transform: 'translateY(-50%)' }} />
              <input
                type="text"
                placeholder={t('histSearch')}
                value={searchQuery}
                onChange={(e) => setSearchQuery(e.target.value)}
                style={{ ...inputStyle, paddingLeft: '36px', paddingRight: searchQuery ? '32px' : '14px' }}
              />
              {searchQuery && (
                <button
                  onClick={() => setSearchQuery('')}
                  style={{ position: 'absolute', right: '8px', top: '50%', transform: 'translateY(-50%)', background: 'none', border: 'none', cursor: 'pointer', padding: '2px' }}
                >
                  <X size={14} color="#9ca3af" />
                </button>
              )}
            </div>
            <div style={{ position: 'relative', minWidth: '180px' }}>
              <select
                value={filterCrop}
                onChange={(e) => setFilterCrop(e.target.value)}
                style={{ ...inputStyle, appearance: 'none', paddingRight: '36px' }}
              >
                <option value="">{t('histFilterAll')}</option>
                {uniqueCrops.map((c) => <option key={c} value={c}>{c}</option>)}
              </select>
              <ChevronDown size={16} color="#9ca3af" style={{ position: 'absolute', right: '12px', top: '50%', transform: 'translateY(-50%)', pointerEvents: 'none' }} />
            </div>
          </div>
        </div>

        {error && (
          <div style={{ padding: '12px 16px', borderRadius: '10px', background: '#fee2e2', color: '#dc2626', fontSize: '13px', fontWeight: 500, marginBottom: '16px', display: 'flex', alignItems: 'center', gap: '8px' }}>
            <AlertCircle size={16} /> {error}
          </div>
        )}

        {loading ? (
          <div style={{ textAlign: 'center', padding: '40px' }}>
            <Loader2 size={32} color="#00897b" className="spin" />
            <p style={{ color: '#9ca3af', fontSize: '14px', marginTop: '12px' }}>{t('commonLoading')}</p>
          </div>
        ) : filtered.length === 0 ? (
          <div style={{ textAlign: 'center', padding: '40px' }}>
            <FileText size={48} color="#b2dfdb" style={{ margin: '0 auto 12px', display: 'block' }} />
            <p style={{ color: '#9ca3af', fontSize: '14px' }}>{t('histEmpty')}</p>
          </div>
        ) : (
          <div style={{ display: 'flex', flexDirection: 'column', gap: '10px' }}>
            {filtered.map((c) => {
              const isExpanded = expandedId === c.id;
              return (
                <div key={c.id} style={{ border: '2px solid #b2dfdb', borderRadius: '14px', overflow: 'hidden' }}>
                  <button
                    onClick={() => setExpandedId(isExpanded ? null : c.id)}
                    style={{
                      width: '100%',
                      display: 'flex',
                      alignItems: 'center',
                      gap: '12px',
                      padding: '14px 18px',
                      border: 'none',
                      background: isExpanded ? '#e0f2f1' : '#fff',
                      cursor: 'pointer',
                      textAlign: 'left',
                      fontFamily: 'var(--font)',
                      color: '#004d40',
                      transition: 'background 0.2s',
                    }}
                  >
                    <div style={{
                      width: '40px',
                      height: '40px',
                      borderRadius: '10px',
                      background: 'linear-gradient(135deg, #00897b, #004d40)',
                      color: '#fff',
                      display: 'flex',
                      alignItems: 'center',
                      justifyContent: 'center',
                      fontSize: '13px',
                      fontWeight: 700,
                      flexShrink: 0,
                    }}>
                      {c.crop ? c.crop.substring(0, 2).toUpperCase() : '??'}
                    </div>
                    <div style={{ flex: 1, minWidth: 0 }}>
                      <div style={{ fontWeight: 600, fontSize: '15px' }}>{c.crop || 'Non specifie'}</div>
                      <div style={{ fontSize: '12px', color: '#9ca3af' }}>{formatDate(c.created_at)}</div>
                    </div>
                    {c.environment && (
                      <span style={{
                        padding: '4px 10px',
                        borderRadius: '8px',
                        background: '#e0f2f1',
                        color: '#004d40',
                        fontSize: '12px',
                        fontWeight: 500,
                        flexShrink: 0,
                      }}>
                        {c.environment}
                      </span>
                    )}
                    {isExpanded ? <ChevronUp size={18} color="#004d40" /> : <ChevronDown size={18} color="#9ca3af" />}
                  </button>

                  {isExpanded && (
                    <div style={{ padding: '16px 18px', borderTop: '1px solid #b2dfdb', background: '#f9fdfc' }}>
                      {c.location && (
                        <p style={{ fontSize: '13px', color: '#004d40', marginBottom: '8px' }}>
                          <strong>{t('histLocation')}</strong> {c.location}
                        </p>
                      )}
                      {c.user_notes && (
                        <p style={{ fontSize: '13px', color: '#004d40', marginBottom: '12px' }}>
                          <strong>{t('histNotes')}</strong> {c.user_notes}
                        </p>
                      )}
                      {c.answer && (
                        <div style={{
                          background: '#f0fdf4',
                          border: '1px solid #bbf7d0',
                          borderRadius: '10px',
                          padding: '14px',
                          fontSize: '13px',
                          color: '#1a1a1a',
                          lineHeight: 1.7,
                          whiteSpace: 'pre-wrap',
                          marginBottom: '12px',
                        }}>
                          {typeof c.answer === 'string' ? c.answer : JSON.stringify(c.answer, null, 2)}
                        </div>
                      )}
                      {c.pdf_path ? (
                        <button
                          onClick={() => downloadPdf(c.id, c.crop)}
                          style={{
                            padding: '10px 20px',
                            border: 'none',
                            borderRadius: '50px',
                            background: 'linear-gradient(135deg, #ffd54f, #ffb300)',
                            color: '#004d40',
                            fontSize: '13px',
                            fontWeight: 700,
                            cursor: 'pointer',
                            display: 'flex',
                            alignItems: 'center',
                            gap: '6px',
                            fontFamily: 'var(--font)',
                          }}
                        >
                           <Download size={14} /> {t('histPdf')}
                        </button>
                      ) : (
                        <button
                          onClick={() => generatePdf(c.id)}
                          disabled={generatingPdf === c.id}
                          style={{
                            padding: '10px 20px',
                            border: 'none',
                            borderRadius: '50px',
                            background: 'linear-gradient(135deg, #00897b, #00695c)',
                            color: '#fff',
                            fontSize: '13px',
                            fontWeight: 700,
                            cursor: generatingPdf === c.id ? 'wait' : 'pointer',
                            display: 'flex',
                            alignItems: 'center',
                            gap: '6px',
                            fontFamily: 'var(--font)',
                            opacity: generatingPdf === c.id ? 0.6 : 1,
                          }}
                        >
                          {generatingPdf === c.id ? (
                             <><Loader2 size={14} className="spin" /> {t('commonLoading')}</>
                          ) : (
                             <><FilePlus size={14} /> {t('histGeneratePdf')}</>
                          )}
                        </button>
                      )}
                    </div>
                  )}
                </div>
              );
            })}
          </div>
        )}
      </div>

      <style>{`
        @keyframes spin { from { transform: rotate(0deg); } to { transform: rotate(360deg); } }
        .spin { animation: spin 1s linear infinite; }
        select option { background: #fff; color: #004d40; }
      `}</style>
    </div>
  );
}
