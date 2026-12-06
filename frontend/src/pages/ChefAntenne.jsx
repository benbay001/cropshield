import { useState, useEffect } from 'react';
import { Users, FileText, TrendingUp, BarChart3, Eye, RefreshCw } from 'lucide-react';
import { useT } from '../useT';
import api from '../api';

export default function ChefAntenne({ user }) {
  const { t } = useT();
  const [stats, setStats] = useState({ totalUsers: 0, totalConsultations: 0, recentConsultations: [] });
  const [loading, setLoading] = useState(true);

  const fetchData = async () => {
    setLoading(true);
    try {
      const [usersRes, consultRes] = await Promise.all([
        api.get('/api/admin/users'),
        api.get('/api/consultations?limit=50'),
      ]);
      const users = usersRes.data || [];
      const consultations = Array.isArray(consultRes.data) ? consultRes.data : [];
      setStats({
        totalUsers: users.length,
        totalConsultations: consultations.length,
        recentConsultations: consultations.slice(0, 20),
      });
    } catch {
      // fallback
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => { fetchData(); }, []);

  const statCards = [
    { icon: Users, label: 'Utilisateurs', value: stats.totalUsers, color: '#00897b' },
    { icon: FileText, label: 'Consultations', value: stats.totalConsultations, color: '#ffb300' },
  ];

  return (
    <div>
      <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '24px' }}>
        <h1 style={{ fontSize: '24px', fontWeight: 700, color: '#004d40' }}>
          Tableau de bord - Chef d'antenne
        </h1>
        <button
          onClick={fetchData}
          style={{
            display: 'flex', alignItems: 'center', gap: '6px', padding: '8px 16px',
            background: '#00897b', color: '#fff', border: 'none', borderRadius: '10px',
            cursor: 'pointer', fontSize: '13px', fontWeight: 600,
          }}
        >
          <RefreshCw size={14} /> Actualiser
        </button>
      </div>

      {/* Stats cards */}
      <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(200px, 1fr))', gap: '16px', marginBottom: '28px' }}>
        {statCards.map((card, i) => (
          <div key={i} style={{
            background: '#fff', borderRadius: '16px', padding: '20px',
            boxShadow: '0 2px 8px rgba(0,0,0,0.06)', display: 'flex', alignItems: 'center', gap: '14px',
          }}>
            <div style={{
              width: '48px', height: '48px', borderRadius: '12px',
              background: `${card.color}18`, display: 'flex', alignItems: 'center', justifyContent: 'center',
            }}>
              <card.icon size={22} color={card.color} />
            </div>
            <div>
              <div style={{ fontSize: '26px', fontWeight: 700, color: '#004d40' }}>{loading ? '...' : card.value}</div>
              <div style={{ fontSize: '13px', color: '#666' }}>{card.label}</div>
            </div>
          </div>
        ))}
      </div>

      {/* Consultations recentes */}
      <div style={{
        background: '#fff', borderRadius: '16px', padding: '24px',
        boxShadow: '0 2px 8px rgba(0,0,0,0.06)',
      }}>
        <h2 style={{ fontSize: '18px', fontWeight: 700, color: '#004d40', marginBottom: '16px', display: 'flex', alignItems: 'center', gap: '8px' }}>
          <BarChart3 size={18} /> Consultations recentes
        </h2>
        {loading ? (
          <p style={{ color: '#999', textAlign: 'center', padding: '40px' }}>Chargement...</p>
        ) : stats.recentConsultations.length === 0 ? (
          <p style={{ color: '#999', textAlign: 'center', padding: '40px' }}>Aucune consultation pour le moment.</p>
        ) : (
          <div style={{ overflowX: 'auto' }}>
            <table style={{ width: '100%', borderCollapse: 'collapse', fontSize: '13px' }}>
              <thead>
                <tr style={{ borderBottom: '2px solid #e0f2f1' }}>
                  <th style={{ textAlign: 'left', padding: '10px 8px', color: '#00695c', fontWeight: 600 }}>ID</th>
                  <th style={{ textAlign: 'left', padding: '10px 8px', color: '#00695c', fontWeight: 600 }}>Culture</th>
                  <th style={{ textAlign: 'left', padding: '10px 8px', color: '#00695c', fontWeight: 600 }}>Environnement</th>
                  <th style={{ textAlign: 'left', padding: '10px 8px', color: '#00695c', fontWeight: 600 }}>Date</th>
                </tr>
              </thead>
              <tbody>
                {stats.recentConsultations.map((c) => (
                  <tr key={c.id} style={{ borderBottom: '1px solid #f0f0f0' }}>
                    <td style={{ padding: '10px 8px', fontWeight: 600, color: '#004d40' }}>#{c.id}</td>
                    <td style={{ padding: '10px 8px' }}>{c.crop}</td>
                    <td style={{ padding: '10px 8px' }}>{c.environment}</td>
                    <td style={{ padding: '10px 8px', color: '#666' }}>
                      {c.created_at ? new Date(c.created_at).toLocaleDateString('fr-FR') : '—'}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </div>
    </div>
  );
}
