import { NavLink } from 'react-router-dom';
import { LayoutDashboard, History, Settings, Shield, LogOut, Menu, X, Users, BarChart3, CloudSun } from 'lucide-react';
import { useState, useEffect } from 'react';
import { useT } from '../useT';
import api from '../api';

const linkStyle = ({ isActive }) => ({
  display: 'flex',
  alignItems: 'center',
  gap: '12px',
  padding: '12px 20px',
  borderRadius: '12px',
  color: isActive ? '#fff' : 'rgba(255,255,255,0.7)',
  background: isActive ? 'rgba(255,255,255,0.18)' : 'transparent',
  fontWeight: isActive ? 600 : 400,
  fontSize: '15px',
  textDecoration: 'none',
  transition: 'all 0.2s',
});

export default function Sidebar({ user, onLogout }) {
  const { t } = useT();
  const [open, setOpen] = useState(false);
  const [stats, setStats] = useState(null);

  useEffect(() => {
    const fetchStats = () => {
      if (user?.role === 'admin') {
        api.get('/api/admin/stats').then((r) => setStats(r.data)).catch(() => {});
      }
    };
    fetchStats();
    const interval = setInterval(fetchStats, 30000);
    return () => clearInterval(interval);
  }, [user]);

  useEffect(() => {
    const onResize = () => { if (window.innerWidth > 768) setOpen(false); };
    window.addEventListener('resize', onResize);
    return () => window.removeEventListener('resize', onResize);
  }, []);

  useEffect(() => {
    document.body.style.overflow = open ? 'hidden' : '';
    return () => { document.body.style.overflow = ''; };
  }, [open]);

  return (
    <>
      <button
        onClick={() => setOpen(true)}
        className="hamburger-btn"
        style={{
          display: 'none',
          position: 'fixed',
          top: '14px',
          left: '14px',
          zIndex: 200,
          width: '42px',
          height: '42px',
          borderRadius: '12px',
          border: 'none',
          background: 'linear-gradient(135deg, #00897b, #004d40)',
          color: '#fff',
          cursor: 'pointer',
          alignItems: 'center',
          justifyContent: 'center',
          boxShadow: '0 2px 12px rgba(0,0,0,0.2)',
        }}
      >
        <Menu size={22} />
      </button>

      {open && (
        <div
          onClick={() => setOpen(false)}
          style={{
            position: 'fixed',
            inset: 0,
            background: 'rgba(0,0,0,0.4)',
            zIndex: 150,
          }}
        />
      )}

      <aside className={`sidebar ${open ? 'sidebar-open' : ''}`} style={{
        position: 'fixed',
        top: 0,
        width: '260px',
        height: '100vh',
        background: 'linear-gradient(180deg, #004d40 0%, #00897b 100%)',
        display: 'flex',
        flexDirection: 'column',
        zIndex: 160,
        overflow: 'auto',
        transition: 'left 0.3s ease',
      }}>
        <div style={{ padding: '28px 24px 20px', borderBottom: '1px solid rgba(255,255,255,0.12)' }}>
          <div style={{ display: 'flex', alignItems: 'center', gap: '12px', marginBottom: '16px' }}>
            <img
              src="/logo.png"
              alt="CropShield"
              style={{
                width: '48px',
                height: '48px',
                borderRadius: '14px',
                objectFit: 'cover',
              }}
            />
            <div style={{ flex: 1 }}>
              <div style={{ color: '#fff', fontWeight: 700, fontSize: '18px', lineHeight: 1.2, letterSpacing: '0.5px' }}>CROPSHIELD</div>
              <div style={{ color: '#ffd54f', fontWeight: 500, fontSize: '11px', lineHeight: 1.2, letterSpacing: '0.3px' }}>Protection intelligente</div>
            </div>
            <button
              onClick={() => setOpen(false)}
              className="sidebar-close-btn"
              style={{
                display: 'none',
                background: 'rgba(255,255,255,0.15)',
                border: 'none',
                borderRadius: '8px',
                width: '32px',
                height: '32px',
                color: '#fff',
                cursor: 'pointer',
                alignItems: 'center',
                justifyContent: 'center',
              }}
            >
              <X size={18} />
            </button>
          </div>
          <div style={{
            background: 'rgba(255,255,255,0.1)',
            borderRadius: '10px',
            padding: '10px 14px',
          }}>
            <div style={{ color: '#fff', fontWeight: 600, fontSize: '14px' }}>{user?.name}</div>
            <div style={{ color: 'rgba(255,255,255,0.6)', fontSize: '12px', textTransform: 'capitalize' }}>{user?.role}</div>
          </div>
          {user?.role === 'admin' && stats && (
            <div style={{
              display: 'flex',
              gap: '8px',
              marginTop: '10px',
            }}>
              <div style={{
                flex: 1,
                background: 'rgba(255,215,79,0.15)',
                borderRadius: '8px',
                padding: '8px 10px',
                textAlign: 'center',
              }}>
                <div style={{ color: '#ffd54f', fontSize: '18px', fontWeight: 800 }}>{stats.total_users}</div>
                <div style={{ color: 'rgba(255,255,255,0.6)', fontSize: '10px' }}>Users</div>
              </div>
              <div style={{
                flex: 1,
                background: 'rgba(255,255,255,0.1)',
                borderRadius: '8px',
                padding: '8px 10px',
                textAlign: 'center',
              }}>
                <div style={{ color: '#fff', fontSize: '18px', fontWeight: 800 }}>{stats.total_consultations}</div>
                <div style={{ color: 'rgba(255,255,255,0.6)', fontSize: '10px' }}>Diags</div>
              </div>
            </div>
          )}
        </div>

        <nav style={{ flex: 1, padding: '16px 12px', display: 'flex', flexDirection: 'column', gap: '4px' }}>
          <NavLink to="/diagnostic" style={linkStyle} onClick={() => setOpen(false)}>
            <LayoutDashboard size={20} />
            {t('navDiagnostic')}
          </NavLink>
          <NavLink to="/history" style={linkStyle} onClick={() => setOpen(false)}>
            <History size={20} />
            {t('navHistory')}
          </NavLink>
          <NavLink to="/weather" style={linkStyle} onClick={() => setOpen(false)}>
            <CloudSun size={20} />
            {t('navWeather')}
          </NavLink>
          <NavLink to="/settings" style={linkStyle} onClick={() => setOpen(false)}>
            <Settings size={20} />
            {t('navSettings')}
          </NavLink>
          {user?.role === 'admin' && (
            <NavLink to="/admin" style={linkStyle} onClick={() => setOpen(false)}>
              <Shield size={20} />
              {t('navAdmin')}
            </NavLink>
          )}
          {user?.role === 'chef_d_antenne' && (
            <NavLink to="/chef-antenne" style={linkStyle} onClick={() => setOpen(false)}>
              <BarChart3 size={20} />
              {t('navChefAntenne')}
            </NavLink>
          )}
        </nav>

        <div style={{ padding: '12px' }}>
          <button
            onClick={onLogout}
            style={{
              width: '100%',
              display: 'flex',
              alignItems: 'center',
              justifyContent: 'center',
              gap: '8px',
              padding: '12px',
              borderRadius: '12px',
              border: '1px solid rgba(255,255,255,0.2)',
              background: 'transparent',
              color: '#fff',
              fontSize: '14px',
              fontWeight: 500,
              cursor: 'pointer',
              transition: 'all 0.2s',
              fontFamily: 'var(--font)',
            }}
            onMouseEnter={(e) => { e.target.style.background = 'rgba(255,255,255,0.1)'; }}
            onMouseLeave={(e) => { e.target.style.background = 'transparent'; }}
          >
            <LogOut size={18} />
            {t('navLogout')}
          </button>
        </div>
      </aside>
    </>
  );
}
