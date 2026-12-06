import { useState, useRef } from 'react';
import { User, Mail, Shield, Lock, Loader2, CheckCircle2, AlertCircle, Camera, Globe } from 'lucide-react';
import api from '../api';
import { useT, setGlobalLang } from '../useT';

export default function Settings({ user, setUser }) {
  const [oldPassword, setOldPassword] = useState('');
  const [newPassword, setNewPassword] = useState('');
  const [confirmPassword, setConfirmPassword] = useState('');
  const [loading, setLoading] = useState(false);
  const [message, setMessage] = useState('');
  const [error, setError] = useState('');
  const [uploadingAvatar, setUploadingAvatar] = useState(false);
  const fileInputRef = useRef(null);

  const { t } = useT();

  const handleChangePassword = async (e) => {
    e.preventDefault();
    setError('');
    setMessage('');

    if (newPassword !== confirmPassword) {
      setError('Les mots de passe ne correspondent pas');
      return;
    }
    if (newPassword.length < 6) {
      setError('Le mot de passe doit contenir au moins 6 caracteres');
      return;
    }

    setLoading(true);
    try {
      await api.post(`/api/auth/change-password/${user.id}`, {
        old_password: oldPassword,
        new_password: newPassword,
      });
      setMessage(t('commonSuccess'));
      setOldPassword('');
      setNewPassword('');
      setConfirmPassword('');
    } catch (err) {
      setError(err.response?.data?.detail || 'Erreur lors du changement de mot de passe');
    } finally {
      setLoading(false);
    }
  };

  const handleAvatarUpload = async (e) => {
    const file = e.target.files?.[0];
    if (!file) return;
    setUploadingAvatar(true);
    setError('');
    try {
      const formData = new FormData();
      formData.append('avatar', file);
      const res = await api.post(`/api/auth/avatar/${user.id}`, formData, {
        headers: { 'Content-Type': 'multipart/form-data' },
      });
      const newAvatar = res.data.avatar_path;
      setUser({ ...user, avatar: newAvatar });
      localStorage.setItem('user', JSON.stringify({ ...user, avatar: newAvatar }));
      setMessage('Photo de profil mise a jour');
    } catch (err) {
      setError(err.response?.data?.detail || "Erreur lors de l'upload");
    } finally {
      setUploadingAvatar(false);
      if (fileInputRef.current) fileInputRef.current.value = '';
    }
  };

  const inputStyle = {
    width: '100%',
    padding: '14px 16px 14px 44px',
    border: '2px solid #b2dfdb',
    borderRadius: '12px',
    fontSize: '15px',
    color: '#004d40',
    background: '#f5f5f5',
    outline: 'none',
    fontFamily: 'var(--font)',
  };

  const cardStyle = {
    background: '#fff',
    borderRadius: '20px',
    padding: '28px',
    boxShadow: '0 4px 24px rgba(0,77,64,0.08)',
    marginBottom: '20px',
    maxWidth: '520px',
  };

  return (
    <div>
      <div style={cardStyle}>
        <h2 style={{ fontSize: '18px', fontWeight: 700, color: '#004d40', marginBottom: '20px', display: 'flex', alignItems: 'center', gap: '8px' }}>
          <div style={{ width: '8px', height: '8px', borderRadius: '50%', background: '#00897b' }} />
          {t('settingsProfile')}
        </h2>

        <div style={{ display: 'flex', alignItems: 'center', gap: '16px', marginBottom: '20px' }}>
          <div
            onClick={() => fileInputRef.current?.click()}
            style={{
              width: '80px',
              height: '80px',
              borderRadius: '50%',
              background: user?.avatar ? 'none' : 'linear-gradient(135deg, #00897b, #004d40)',
              display: 'flex',
              alignItems: 'center',
              justifyContent: 'center',
              cursor: 'pointer',
              overflow: 'hidden',
              position: 'relative',
              flexShrink: 0,
              border: '3px solid #b2dfdb',
            }}
            title="Changer la photo de profil"
          >
            {user?.avatar ? (
              <img
                src={`file:///${user.avatar.replace(/\\/g, '/')}`}
                alt="avatar"
                style={{ width: '100%', height: '100%', objectFit: 'cover' }}
                onError={(e) => { e.target.style.display = 'none'; }}
              />
            ) : (
              <span style={{ color: '#fff', fontSize: '28px', fontWeight: 700 }}>
                {user?.name ? user.name.substring(0, 2).toUpperCase() : '??'}
              </span>
            )}
            <div style={{
              position: 'absolute',
              bottom: 0,
              left: 0,
              right: 0,
              height: '24px',
              background: 'rgba(0,0,0,0.5)',
              display: 'flex',
              alignItems: 'center',
              justifyContent: 'center',
            }}>
              {uploadingAvatar ? (
                <Loader2 size={14} color="#fff" className="spin" />
              ) : (
                <Camera size={14} color="#fff" />
              )}
            </div>
          </div>
          <input ref={fileInputRef} type="file" accept="image/*" onChange={handleAvatarUpload} style={{ display: 'none' }} />
          <div>
            <div style={{ fontWeight: 700, fontSize: '16px', color: '#004d40' }}>{user?.name}</div>
            <div style={{ fontSize: '13px', color: '#9ca3af' }}>{user?.email}</div>
            <div style={{ fontSize: '12px', color: '#00897b', fontWeight: 500, textTransform: 'capitalize', marginTop: '2px' }}>{user?.role}</div>
          </div>
        </div>
      </div>

      <div style={cardStyle}>
        <h2 style={{ fontSize: '18px', fontWeight: 700, color: '#004d40', marginBottom: '20px', display: 'flex', alignItems: 'center', gap: '8px' }}>
          <div style={{ width: '8px', height: '8px', borderRadius: '50%', background: '#00897b' }} />
          <Globe size={18} /> {t('settingsLanguage')}
        </h2>
        <p style={{ fontSize: '13px', color: '#666', marginBottom: '14px' }}>
          {t('settingsLanguageDesc')}
        </p>
        <select
          value={user?.language || 'fr'}
          onChange={async (e) => {
            const lang = e.target.value;
            try {
              await api.put(`/api/auth/language/${user.id}`, { language: lang });
              const updated = { ...user, language: lang };
              setUser(updated);
              localStorage.setItem('user', JSON.stringify(updated));
              setGlobalLang(lang);
              setMessage(t('commonSuccess'));
            } catch (err) {
              setError('Erreur lors du changement de langue');
            }
          }}
          style={{
            width: '100%',
            padding: '14px 16px',
            border: '2px solid #b2dfdb',
            borderRadius: '12px',
            fontSize: '15px',
            color: '#004d40',
            background: '#f5f5f5',
            cursor: 'pointer',
            fontFamily: 'var(--font)',
          }}
        >
          <option value="fr">Francais</option>
          <option value="en">English</option>
        </select>
      </div>

      <div style={cardStyle}>
        <h2 style={{ fontSize: '18px', fontWeight: 700, color: '#004d40', marginBottom: '20px', display: 'flex', alignItems: 'center', gap: '8px' }}>
          <div style={{ width: '8px', height: '8px', borderRadius: '50%', background: '#00897b' }} />
          {t('settingsPassword')}
        </h2>

        {message && (
          <div style={{ padding: '12px 16px', borderRadius: '10px', background: '#dcfce7', color: '#16a34a', fontSize: '13px', fontWeight: 500, marginBottom: '16px', display: 'flex', alignItems: 'center', gap: '8px' }}>
            <CheckCircle2 size={16} /> {message}
          </div>
        )}

        {error && (
          <div style={{ padding: '12px 16px', borderRadius: '10px', background: '#fee2e2', color: '#dc2626', fontSize: '13px', fontWeight: 500, marginBottom: '16px', display: 'flex', alignItems: 'center', gap: '8px' }}>
            <AlertCircle size={16} /> {error}
          </div>
        )}

        <form onSubmit={handleChangePassword}>
          <div style={{ marginBottom: '14px', position: 'relative' }}>
            <Lock size={18} color="#9ca3af" style={{ position: 'absolute', left: '14px', top: '50%', transform: 'translateY(-50%)' }} />
            <input
              type="password"
              placeholder={t('settingsPasswordOld')}
              value={oldPassword}
              onChange={(e) => setOldPassword(e.target.value)}
              required
              style={inputStyle}
            />
          </div>

          <div style={{ marginBottom: '14px', position: 'relative' }}>
            <Lock size={18} color="#9ca3af" style={{ position: 'absolute', left: '14px', top: '50%', transform: 'translateY(-50%)' }} />
            <input
              type="password"
              placeholder={t('settingsPasswordNew')}
              value={newPassword}
              onChange={(e) => setNewPassword(e.target.value)}
              required
              minLength={6}
              style={inputStyle}
            />
          </div>

          <div style={{ marginBottom: '20px', position: 'relative' }}>
            <Lock size={18} color="#9ca3af" style={{ position: 'absolute', left: '14px', top: '50%', transform: 'translateY(-50%)' }} />
            <input
              type="password"
              placeholder={t('settingsPasswordConfirm')}
              value={confirmPassword}
              onChange={(e) => setConfirmPassword(e.target.value)}
              required
              minLength={6}
              style={inputStyle}
            />
          </div>

          <button
            type="submit"
            disabled={loading}
            style={{
              width: '100%',
              padding: '14px',
              border: 'none',
              borderRadius: '50px',
              background: 'linear-gradient(135deg, #00897b, #004d40)',
              color: '#fff',
              fontSize: '15px',
              fontWeight: 700,
              cursor: 'pointer',
              minHeight: '52px',
              display: 'flex',
              alignItems: 'center',
              justifyContent: 'center',
              gap: '8px',
              opacity: loading ? 0.7 : 1,
              fontFamily: 'var(--font)',
            }}
          >
            {loading ? <Loader2 size={18} className="spin" /> : null}
            {t('settingsSave')}
          </button>
        </form>
      </div>

      <style>{`
        @keyframes spin { from { transform: rotate(0deg); } to { transform: rotate(360deg); } }
        .spin { animation: spin 1s linear infinite; }
      `}</style>
    </div>
  );
}
