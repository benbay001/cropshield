import { useLocation } from 'react-router-dom';
import { User, LogOut } from 'lucide-react';
import { useT } from '../useT';

const pageTitles = {
  '/diagnostic': 'Diagnostic',
  '/history': 'Historique',
  '/weather': 'Meteo',
  '/settings': 'Parametres',
  '/admin': 'Administration',
};

export default function Header({ user, onLogout }) {
  const { t } = useT();
  const location = useLocation();
  const title = pageTitles[location.pathname] || 'Diagnostic';

  return (
    <header style={{
      background: 'linear-gradient(135deg, #00897b 0%, #00695c 100%)',
      padding: '14px 20px',
      display: 'flex',
      alignItems: 'center',
      justifyContent: 'space-between',
      borderBottom: '1px solid rgba(0,0,0,0.06)',
    }}>
      <div style={{ display: 'flex', alignItems: 'center', gap: '10px', marginLeft: '48px' }}>
        <h1 style={{ color: '#fff', fontSize: '18px', fontWeight: 700, letterSpacing: '-0.3px', margin: 0 }}>
          {title}
        </h1>
        <span className="header-badge" style={{ color: '#ffd54f', fontSize: '11px', fontWeight: 600, background: 'rgba(255,255,255,0.12)', padding: '3px 10px', borderRadius: '20px' }}>CropShield</span>
      </div>
      <div style={{ display: 'flex', alignItems: 'center', gap: '8px', color: '#fff' }}>
        <span className="header-username" style={{ fontWeight: 500, fontSize: '13px' }}>{user?.name}</span>
        <div style={{
          width: '34px',
          height: '34px',
          borderRadius: '50%',
          background: 'rgba(255,255,255,0.2)',
          display: 'flex',
          alignItems: 'center',
          justifyContent: 'center',
        }}>
          <User size={16} />
        </div>
        <button
          onClick={onLogout}
          title={t('navLogout')}
          style={{
            width: '34px',
            height: '34px',
            borderRadius: '50%',
            background: 'rgba(255,255,255,0.15)',
            border: 'none',
            color: '#fff',
            cursor: 'pointer',
            display: 'flex',
            alignItems: 'center',
            justifyContent: 'center',
          }}
        >
          <LogOut size={16} />
        </button>
      </div>
    </header>
  );
}
