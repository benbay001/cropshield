import { useState } from 'react';
import { Mail, Lock, User, Loader2, Eye, EyeOff, AlertCircle, Globe } from 'lucide-react';
import api from '../api';
import { useT } from '../useT';

export default function Login({ onLogin }) {
  const [tab, setTab] = useState('login');
  const [email, setEmail] = useState('');
  const [password, setPassword] = useState('');
  const [name, setName] = useState('');
  const [registerLanguage, setRegisterLanguage] = useState('fr');
  const [error, setError] = useState('');
  const [loading, setLoading] = useState(false);
  const [showPassword, setShowPassword] = useState(false);
  const { t } = useT();

  const handleLogin = async (e) => {
    e.preventDefault();
    setError('');
    setLoading(true);
    try {
      const res = await api.post('/api/auth/login', { email, password });
      onLogin(res.data);
    } catch (err) {
      setError(err.response?.data?.detail || t('loginError'));
    } finally {
      setLoading(false);
    }
  };

  const handleRegister = async (e) => {
    e.preventDefault();
    setError('');
    setLoading(true);
    try {
      const res = await api.post('/api/auth/register', { email, password, name, language: registerLanguage });
      onLogin(res.data);
    } catch (err) {
      setError(err.response?.data?.detail || t('registerError'));
    } finally {
      setLoading(false);
    }
  };

  const inputStyle = {
    width: '100%',
    padding: '14px 16px 14px 44px',
    border: '2px solid #b2dfdb',
    borderRadius: '12px',
    fontSize: '15px',
    color: '#004d40',
    background: '#fff',
    outline: 'none',
    transition: 'border-color 0.2s',
    fontFamily: 'var(--font)',
  };

  const btnPrimary = {
    width: '100%',
    padding: '14px',
    border: 'none',
    borderRadius: '50px',
    background: 'linear-gradient(135deg, #00897b, #004d40)',
    color: '#fff',
    fontSize: '16px',
    fontWeight: 700,
    cursor: 'pointer',
    minHeight: '52px',
    display: 'flex',
    alignItems: 'center',
    justifyContent: 'center',
    gap: '8px',
    fontFamily: 'var(--font)',
    transition: 'opacity 0.2s',
  };

  return (
    <div style={{
      minHeight: '100vh',
      display: 'flex',
      alignItems: 'center',
      justifyContent: 'center',
      background: 'linear-gradient(135deg, #e0f2f1 0%, #b2dfdb 50%, #e0f2f1 100%)',
      padding: '20px',
      width: '100%',
    }}>
      <div style={{
        width: '100%',
        maxWidth: '420px',
        background: '#fff',
        borderRadius: '20px',
        boxShadow: '0 20px 60px rgba(0,77,64,0.12)',
        overflow: 'hidden',
      }}>
        <div style={{
          background: 'linear-gradient(135deg, #00897b, #004d40)',
          padding: '32px 24px 28px',
          textAlign: 'center',
        }}>
          <img
            src="/logo.png"
            alt="CropShield"
            style={{ width: '64px', height: '64px', borderRadius: '16px', objectFit: 'cover', marginBottom: '12px' }}
          />
          <h1 style={{ color: '#fff', fontSize: '24px', fontWeight: 700, margin: 0, lineHeight: 1.2 }}>
            {t('appName')}
          </h1>
          <p style={{ color: 'rgba(255,255,255,0.7)', fontSize: '13px', margin: '4px 0 0' }}>
            {t('appTagline')}
          </p>
        </div>

        <div style={{ display: 'flex', borderBottom: '2px solid #e0f2f1' }}>
          <button
            onClick={() => { setTab('login'); setError(''); }}
            style={{
              flex: 1,
              padding: '14px',
              border: 'none',
              background: tab === 'login' ? '#fff' : '#f5f5f5',
              color: tab === 'login' ? '#004d40' : '#9ca3af',
              fontWeight: tab === 'login' ? 700 : 500,
              fontSize: '14px',
              cursor: 'pointer',
              fontFamily: 'var(--font)',
              borderBottom: tab === 'login' ? '3px solid #00897b' : '3px solid transparent',
              transition: 'all 0.2s',
            }}
          >
            {t('loginTab')}
          </button>
          <button
            onClick={() => { setTab('register'); setError(''); }}
            style={{
              flex: 1,
              padding: '14px',
              border: 'none',
              background: tab === 'register' ? '#fff' : '#f5f5f5',
              color: tab === 'register' ? '#004d40' : '#9ca3af',
              fontWeight: tab === 'register' ? 700 : 500,
              fontSize: '14px',
              cursor: 'pointer',
              fontFamily: 'var(--font)',
              borderBottom: tab === 'register' ? '3px solid #00897b' : '3px solid transparent',
              transition: 'all 0.2s',
            }}
          >
            {t('registerTab')}
          </button>
        </div>

        <div style={{ padding: '28px 24px 32px' }}>
          {error && (
            <div style={{
              padding: '12px 16px',
              borderRadius: '10px',
              background: '#fee2e2',
              color: '#dc2626',
              fontSize: '13px',
              fontWeight: 500,
              marginBottom: '16px',
              display: 'flex',
              alignItems: 'center',
              gap: '8px',
            }}>
              <AlertCircle size={16} /> {error}
            </div>
          )}

          <form onSubmit={tab === 'login' ? handleLogin : handleRegister}>
            {tab === 'register' && (
              <>
                <div style={{ marginBottom: '14px', position: 'relative' }}>
                  <User size={18} color="#9ca3af" style={{ position: 'absolute', left: '14px', top: '50%', transform: 'translateY(-50%)' }} />
                  <input
                    type="text"
                    placeholder={t('loginName')}
                    value={name}
                    onChange={(e) => setName(e.target.value)}
                    required
                    style={inputStyle}
                    onFocus={(e) => e.target.style.borderColor = '#00897b'}
                    onBlur={(e) => e.target.style.borderColor = '#b2dfdb'}
                  />
                </div>
                <div style={{ marginBottom: '14px', position: 'relative' }}>
                  <Globe size={18} color="#9ca3af" style={{ position: 'absolute', left: '14px', top: '50%', transform: 'translateY(-50%)' }} />
                  <select
                    value={registerLanguage}
                    onChange={(e) => setRegisterLanguage(e.target.value)}
                    style={{ ...inputStyle, cursor: 'pointer', appearance: 'auto' }}
                  >
                    <option value="fr">Francais</option>
                    <option value="en">English</option>
                  </select>
                </div>
              </>
            )}

            <div style={{ marginBottom: '14px', position: 'relative' }}>
              <Mail size={18} color="#9ca3af" style={{ position: 'absolute', left: '14px', top: '50%', transform: 'translateY(-50%)' }} />
              <input
                type="email"
                placeholder={t('loginEmail')}
                value={email}
                onChange={(e) => setEmail(e.target.value)}
                required
                style={inputStyle}
                onFocus={(e) => e.target.style.borderColor = '#00897b'}
                onBlur={(e) => e.target.style.borderColor = '#b2dfdb'}
              />
            </div>

            <div style={{ marginBottom: '20px', position: 'relative' }}>
              <Lock size={18} color="#9ca3af" style={{ position: 'absolute', left: '14px', top: '50%', transform: 'translateY(-50%)' }} />
              <input
                type={showPassword ? 'text' : 'password'}
                placeholder={t('loginPassword')}
                value={password}
                onChange={(e) => setPassword(e.target.value)}
                required
                minLength={6}
                style={{ ...inputStyle, paddingRight: '44px' }}
                onFocus={(e) => e.target.style.borderColor = '#00897b'}
                onBlur={(e) => e.target.style.borderColor = '#b2dfdb'}
              />
              <button
                type="button"
                onClick={() => setShowPassword(!showPassword)}
                style={{
                  position: 'absolute',
                  right: '12px',
                  top: '50%',
                  transform: 'translateY(-50%)',
                  background: 'none',
                  border: 'none',
                  cursor: 'pointer',
                  padding: '4px',
                  display: 'flex',
                  color: '#9ca3af',
                }}
              >
                {showPassword ? <EyeOff size={18} /> : <Eye size={18} />}
              </button>
            </div>

            <button type="submit" disabled={loading} style={{ ...btnPrimary, opacity: loading ? 0.7 : 1 }}>
              {loading ? <Loader2 size={20} className="spin" /> : null}
              {tab === 'login' ? t('loginBtn') : t('registerBtn')}
            </button>
          </form>
        </div>
      </div>

      <style>{`
        @keyframes spin {
          from { transform: rotate(0deg); }
          to { transform: rotate(360deg); }
        }
        .spin { animation: spin 1s linear infinite; }
        input::placeholder { color: #9ca3af; }
        input:focus { outline: none; border-color: #00897b !important; }
      `}</style>
    </div>
  );
}
