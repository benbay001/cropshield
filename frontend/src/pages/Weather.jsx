import { useState, useEffect, useCallback } from 'react';
import { CloudSun, Search, MapPin, AlertTriangle, Droplets, Wind, Thermometer, Sun, CloudRain, Loader2, RefreshCw } from 'lucide-react';
import { useT } from '../useT';
import api from '../api';

const cardStyle = {
  background: '#fff',
  borderRadius: '20px',
  padding: '24px',
  boxShadow: '0 4px 24px rgba(0,77,64,0.08)',
  marginBottom: '20px',
};

const inputStyle = {
  flex: 1,
  padding: '12px 14px',
  border: '2px solid #b2dfdb',
  borderRadius: '12px',
  fontSize: '14px',
  color: '#004d40',
  background: '#fff',
  outline: 'none',
  fontFamily: 'var(--font)',
};

const btnPrimary = {
  padding: '12px 24px',
  background: 'linear-gradient(135deg, #00897b, #004d40)',
  color: '#fff',
  border: 'none',
  borderRadius: '50px',
  fontSize: '14px',
  fontWeight: 600,
  cursor: 'pointer',
  fontFamily: 'var(--font)',
  display: 'flex',
  alignItems: 'center',
  gap: '8px',
};

const severityColors = {
  critical: { bg: '#fee2e2', text: '#dc2626', border: '#fca5a5' },
  high: { bg: '#fff7ed', text: '#ea580c', border: '#fdba74' },
  medium: { bg: '#fefce8', text: '#ca8a04', border: '#fde047' },
  low: { bg: '#eff6ff', text: '#2563eb', border: '#93c5fd' },
};

const dayCardStyle = {
  flex: '1 1 100px',
  background: '#f8fffe',
  borderRadius: '16px',
  padding: '16px 12px',
  textAlign: 'center',
  border: '1px solid #e0f2f1',
  minWidth: '90px',
};

export default function Weather({ user }) {
  const { t } = useT();
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState('');
  const [searchQuery, setSearchQuery] = useState('');
  const [location, setLocation] = useState({ lat: -4.3276, lon: 15.3113, name: 'Kinshasa, RDC' });
  const [forecast, setForecast] = useState(null);
  const [alerts, setAlerts] = useState([]);
  const [advice, setAdvice] = useState(null);
  const [selectedCrop, setSelectedCrop] = useState('tomate');

  const crops = [
    'tomate', 'mais', 'manioc', 'riz', 'arachide',
    'mil', 'sorgho', 'feve', 'haricot', 'legumes',
    'pomme de terre', 'oignon', 'piment', 'aubergine', 'courge',
  ];

  const fetchWeather = useCallback(async (lat, lon, crop) => {
    setLoading(true);
    setError('');
    try {
      const [forecastRes, alertsRes, adviceRes] = await Promise.all([
        api.get('/api/weather/forecast', { params: { lat, lon, days: 7 } }),
        api.get('/api/weather/alerts', { params: { lat, lon } }),
        api.get('/api/weather/agricultural', { params: { lat, lon, crop, language: t('weatherToday') === 'Today' ? 'en' : 'fr' } }),
      ]);
      setForecast(forecastRes.data);
      setAlerts(alertsRes.data.alerts || []);
      setAdvice(adviceRes.data);
    } catch (err) {
      setError(err.response?.data?.detail || 'Erreur lors du chargement des previsions');
    } finally {
      setLoading(false);
    }
  }, [t]);

  useEffect(() => {
    fetchWeather(location.lat, location.lon, selectedCrop);
  }, []);

  const handleSearch = async () => {
    if (!searchQuery.trim()) return;
    setLoading(true);
    try {
      const res = await api.get('/api/weather/geocode', { params: { location: searchQuery } });
      const results = res.data.results || [];
      if (results.length > 0) {
        const r = results[0];
        const newLoc = { lat: r.latitude, lon: r.longitude, name: `${r.name}, ${r.country}` };
        setLocation(newLoc);
        await fetchWeather(newLoc.lat, newLoc.lon, selectedCrop);
      } else {
        setError('Lieu non trouve. Essayez un autre nom.');
      }
    } catch (err) {
      setError('Erreur lors de la recherche du lieu');
    } finally {
      setLoading(false);
    }
  };

  const handleCropChange = async (crop) => {
    setSelectedCrop(crop);
    await fetchWeather(location.lat, location.lon, crop);
  };

  const handleRefresh = () => {
    fetchWeather(location.lat, location.lon, selectedCrop);
  };

  const today = forecast?.forecast?.[0] || null;
  const tomorrow = forecast?.forecast?.[1] || null;
  const weekDays = forecast?.forecast?.slice(0, 7) || [];

  const getDayName = (dateStr, idx) => {
    if (idx === 0) return t('weatherToday');
    if (idx === 1) return t('weatherTomorrow');
    const d = new Date(dateStr);
    const days = ['Dim', 'Lun', 'Mar', 'Mer', 'Jeu', 'Ven', 'Sam'];
    return days[d.getDay()];
  };

  return (
    <div style={{ maxWidth: '900px', margin: '0 auto' }}>
      {/* Barre de recherche */}
      <div style={{ ...cardStyle, display: 'flex', gap: '12px', alignItems: 'center', padding: '16px 20px' }}>
        <MapPin size={20} color="#00897b" />
        <input
          type="text"
          value={searchQuery}
          onChange={(e) => setSearchQuery(e.target.value)}
          onKeyDown={(e) => e.key === 'Enter' && handleSearch()}
          placeholder={t('weatherSearch')}
          style={inputStyle}
        />
        <button onClick={handleSearch} style={btnPrimary}>
          <Search size={16} />
          {t('weatherSearchBtn')}
        </button>
        <button onClick={handleRefresh} style={{ ...btnPrimary, background: '#f5f5f5', color: '#004d40' }} title="Refresh">
          <RefreshCw size={16} className={loading ? 'spin' : ''} />
        </button>
      </div>

      {/* Localisation */}
      <div style={{ display: 'flex', alignItems: 'center', gap: '8px', marginBottom: '16px', color: '#6b7280', fontSize: '14px' }}>
        <MapPin size={14} />
        <span>{location.name}</span>
        {forecast?.updated_at && (
          <span style={{ marginLeft: 'auto' }}>
            {t('weatherUpdated')}: {new Date(forecast.updated_at).toLocaleTimeString()}
          </span>
        )}
      </div>

      {/* Loading */}
      {loading && (
        <div style={{ textAlign: 'center', padding: '60px 0' }}>
          <Loader2 size={40} color="#00897b" className="spin" />
          <p style={{ color: '#6b7280', marginTop: '12px' }}>{t('weatherLoading')}</p>
        </div>
      )}

      {/* Error */}
      {error && (
        <div style={{ padding: '12px 16px', borderRadius: '10px', background: '#fee2e2', color: '#dc2626', marginBottom: '20px', fontSize: '14px' }}>
          {error}
        </div>
      )}

      {/* Alertes */}
      {!loading && alerts.length > 0 && (
        <div style={{ ...cardStyle, borderLeft: '4px solid #ef4444' }}>
          <h3 style={{ margin: '0 0 12px', fontSize: '16px', color: '#1a1a1a', display: 'flex', alignItems: 'center', gap: '8px' }}>
            <AlertTriangle size={18} color="#ef4444" />
            {t('weatherAlerts')}
          </h3>
          <div style={{ display: 'flex', flexDirection: 'column', gap: '8px' }}>
            {alerts.map((alert, i) => {
              const sev = severityColors[alert.severity] || severityColors.medium;
              return (
                <div key={i} style={{ padding: '10px 14px', borderRadius: '10px', background: sev.bg, color: sev.text, border: `1px solid ${sev.border}`, display: 'flex', alignItems: 'center', gap: '10px', fontSize: '14px' }}>
                  <span style={{ fontSize: '18px' }}>{alert.icon}</span>
                  <span>{t('lang') === 'en' ? alert.message_en : alert.message_fr}</span>
                </div>
              );
            })}
          </div>
        </div>
      )}

      {/* Previsions 7 jours */}
      {!loading && weekDays.length > 0 && (
        <div style={cardStyle}>
          <h3 style={{ margin: '0 0 16px', fontSize: '16px', color: '#1a1a1a', display: 'flex', alignItems: 'center', gap: '8px' }}>
            <CloudSun size={18} color="#00897b" />
            {t('weatherForecast')}
          </h3>
          <div style={{ display: 'flex', gap: '10px', overflowX: 'auto', paddingBottom: '8px' }}>
            {weekDays.map((day, i) => (
              <div key={i} style={dayCardStyle}>
                <div style={{ fontSize: '12px', fontWeight: 600, color: '#6b7280', marginBottom: '8px' }}>
                  {getDayName(day.date, i)}
                </div>
                <div style={{ fontSize: '28px', marginBottom: '8px' }}>{day.weather_icon}</div>
                <div style={{ fontSize: '11px', color: '#6b7280', marginBottom: '4px', minHeight: '16px' }}>
                  {day.weather_desc}
                </div>
                <div style={{ fontSize: '16px', fontWeight: 700, color: '#004d40' }}>
                  {day.temp_max != null ? `${Math.round(day.temp_max)}°` : '?'}
                </div>
                <div style={{ fontSize: '13px', color: '#9ca3af' }}>
                  {day.temp_min != null ? `${Math.round(day.temp_min)}°` : '?'}
                </div>
                <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'center', gap: '4px', marginTop: '8px', fontSize: '12px', color: '#6b7280' }}>
                  <CloudRain size={12} />
                  {day.precipitation != null ? `${day.precipitation}mm` : '0mm'}
                </div>
                {day.humidity_avg != null && (
                  <div style={{ fontSize: '11px', color: '#9ca3af', marginTop: '2px' }}>
                    💧 {Math.round(day.humidity_avg)}%
                  </div>
                )}
              </div>
            ))}
          </div>
        </div>
      )}

      {/* Details du jour */}
      {!loading && today && (
        <div style={cardStyle}>
          <h3 style={{ margin: '0 0 16px', fontSize: '16px', color: '#1a1a1a', display: 'flex', alignItems: 'center', gap: '8px' }}>
            <Thermometer size={18} color="#00897b" />
            {t('weatherDetail')} - {t('weatherToday')}
          </h3>
          <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(140px, 1fr))', gap: '12px' }}>
            {/* Temperature */}
            <div style={{ padding: '14px', borderRadius: '12px', background: '#f0fdfa', textAlign: 'center' }}>
              <Thermometer size={20} color="#00897b" style={{ margin: '0 auto 6px' }} />
              <div style={{ fontSize: '12px', color: '#6b7280' }}>{t('weatherFeelsLike')}</div>
              <div style={{ fontSize: '18px', fontWeight: 700, color: '#004d40' }}>
                {today.temp_min != null && today.temp_max != null
                  ? `${Math.round(today.temp_min)}° - ${Math.round(today.temp_max)}°`
                  : '?'}
              </div>
            </div>
            {/* Humidite */}
            <div style={{ padding: '14px', borderRadius: '12px', background: '#eff6ff', textAlign: 'center' }}>
              <Droplets size={20} color="#2563eb" style={{ margin: '0 auto 6px' }} />
              <div style={{ fontSize: '12px', color: '#6b7280' }}>{t('weatherHumidity')}</div>
              <div style={{ fontSize: '18px', fontWeight: 700, color: '#1e40af' }}>
                {today.humidity_avg != null ? `${Math.round(today.humidity_avg)}%` : 'N/A'}
              </div>
            </div>
            {/* Vent */}
            <div style={{ padding: '14px', borderRadius: '12px', background: '#f5f5f4', textAlign: 'center' }}>
              <Wind size={20} color="#78716c" style={{ margin: '0 auto 6px' }} />
              <div style={{ fontSize: '12px', color: '#6b7280' }}>{t('weatherWind')}</div>
              <div style={{ fontSize: '18px', fontWeight: 700, color: '#44403c' }}>
                {today.wind_speed != null ? `${Math.round(today.wind_speed)} km/h` : 'N/A'}
              </div>
            </div>
            {/* UV */}
            <div style={{ padding: '14px', borderRadius: '12px', background: '#fefce8', textAlign: 'center' }}>
              <Sun size={20} color="#ca8a04" style={{ margin: '0 auto 6px' }} />
              <div style={{ fontSize: '12px', color: '#6b7280' }}>{t('weatherUV')}</div>
              <div style={{ fontSize: '18px', fontWeight: 700, color: '#a16207' }}>
                {today.uv_index != null ? today.uv_index.toFixed(1) : 'N/A'}
              </div>
            </div>
            {/* Precipitations */}
            <div style={{ padding: '14px', borderRadius: '12px', background: '#ede9fe', textAlign: 'center' }}>
              <CloudRain size={20} color="#7c3aed" style={{ margin: '0 auto 6px' }} />
              <div style={{ fontSize: '12px', color: '#6b7280' }}>{t('weatherPrecipitation')}</div>
              <div style={{ fontSize: '18px', fontWeight: 700, color: '#5b21b6' }}>
                {today.precipitation != null ? `${today.precipitation} mm` : '0 mm'}
              </div>
            </div>
            {/* Probabilite pluie */}
            <div style={{ padding: '14px', borderRadius: '12px', background: '#fdf2f8', textAlign: 'center' }}>
              <CloudRain size={20} color="#db2777" style={{ margin: '0 auto 6px' }} />
              <div style={{ fontSize: '12px', color: '#6b7280' }}>{t('weatherProbPrecip')}</div>
              <div style={{ fontSize: '18px', fontWeight: 700, color: '#9d174d' }}>
                {today.precipitation_probability != null ? `${today.precipitation_probability}%` : 'N/A'}
              </div>
            </div>
          </div>
        </div>
      )}

      {/* Conseils agricoles */}
      {!loading && advice && (
        <div style={cardStyle}>
          <h3 style={{ margin: '0 0 16px', fontSize: '16px', color: '#1a1a1a', display: 'flex', alignItems: 'center', gap: '8px' }}>
            <Sun size={18} color="#00897b" />
            {t('weatherAdvice')}
          </h3>

          {/* Selecteur de culture */}
          <div style={{ marginBottom: '16px' }}>
            <select
              value={selectedCrop}
              onChange={(e) => handleCropChange(e.target.value)}
              style={{
                padding: '10px 14px',
                borderRadius: '12px',
                border: '2px solid #b2dfdb',
                fontSize: '14px',
                color: '#004d40',
                background: '#fff',
                fontFamily: 'var(--font)',
                outline: 'none',
                cursor: 'pointer',
              }}
            >
              {crops.map((c) => (
                <option key={c} value={c}>{c.charAt(0).toUpperCase() + c.slice(1)}</option>
              ))}
            </select>
          </div>

          {/* Conseils */}
          <div style={{ display: 'flex', flexDirection: 'column', gap: '10px' }}>
            {(advice.advice || []).map((a, i) => (
              <div key={i} style={{ padding: '12px 16px', borderRadius: '10px', background: '#f0fdf4', border: '1px solid #bbf7d0', fontSize: '14px', color: '#166534', display: 'flex', alignItems: 'flex-start', gap: '10px' }}>
                <span style={{ fontSize: '16px', flexShrink: 0 }}>🌾</span>
                <span>{a}</span>
              </div>
            ))}
          </div>

          {/* Irrigation */}
          {advice.irrigation_needed !== undefined && (
            <div style={{ marginTop: '12px', padding: '10px 14px', borderRadius: '10px', background: advice.irrigation_needed ? '#eff6ff' : '#f0fdf4', fontSize: '14px', display: 'flex', alignItems: 'center', gap: '8px' }}>
              <Droplets size={16} color={advice.irrigation_needed ? '#2563eb' : '#16a34a'} />
              {advice.irrigation_needed ? t('weatherIrrigationNeeded') : t('weatherNoIrrigation')}
            </div>
          )}

          {/* Fenetre de traitement */}
          {advice.treatment_window && (
            <div style={{ marginTop: '8px', padding: '10px 14px', borderRadius: '10px', background: '#fefce8', border: '1px solid #fde047', fontSize: '14px', display: 'flex', alignItems: 'center', gap: '8px' }}>
              <Sun size={16} color="#ca8a04" />
              {t('weatherTreatmentWindow')}: {advice.treatment_window.date} ({advice.treatment_window.day_name})
            </div>
          )}
        </div>
      )}

      {/* Selecteur de culture en bas pour mobil */}
      {!loading && (
        <div style={{ ...cardStyle, padding: '16px 20px' }}>
          <div style={{ display: 'flex', alignItems: 'center', gap: '12px' }}>
            <span style={{ fontSize: '14px', color: '#6b7280', whiteSpace: 'nowrap' }}>Culture :</span>
            <div style={{ display: 'flex', gap: '8px', overflowX: 'auto', flex: 1, paddingBottom: '4px' }}>
              {crops.slice(0, 8).map((c) => (
                <button
                  key={c}
                  onClick={() => handleCropChange(c)}
                  style={{
                    padding: '6px 14px',
                    borderRadius: '20px',
                    border: selectedCrop === c ? '2px solid #00897b' : '1px solid #e5e7eb',
                    background: selectedCrop === c ? '#e0f2f1' : '#fff',
                    color: selectedCrop === c ? '#004d40' : '#6b7280',
                    fontSize: '12px',
                    fontWeight: selectedCrop === c ? 600 : 400,
                    cursor: 'pointer',
                    fontFamily: 'var(--font)',
                    whiteSpace: 'nowrap',
                  }}
                >
                  {c.charAt(0).toUpperCase() + c.slice(1)}
                </button>
              ))}
            </div>
          </div>
        </div>
      )}

      <style>{`
        @keyframes spin { from { transform: rotate(0deg); } to { transform: rotate(360deg); } }
        .spin { animation: spin 1s linear infinite; }
      `}</style>
    </div>
  );
}
