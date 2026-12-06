import { useState, useRef, useEffect } from 'react';
import { Mic, MicOff, Upload, Camera, FileText, Download, Loader2, AlertCircle, CheckCircle2, ChevronDown, MapPin, Navigation } from 'lucide-react';
import { Capacitor } from '@capacitor/core';
import { useT } from '../useT';
import api from '../api';

const isNative = Capacitor.isNativePlatform();

async function recordWithCapacitor() {
  return null;
}

async function stopCapacitor() {
  return null;
}

const CROPS = [
  'Ble', 'Orge', 'Mais', 'Riz', 'Tournesol', 'Colza', 'Pomme de terre',
  'Tomate', 'Vigne', 'Agrumes', 'Olivier', 'Coton', 'Cafe', 'Canne a sucre',
  'Soja', 'Arachide', 'Banane', 'Mangue', 'Papaye', 'Ananas'
];

const ENVIRONMENTS = [
  'Plaine', 'Montagne', 'Zone semi-aride', 'Zone humide', 'Peri-urbain',
  'Zone irriguee', 'Savane', 'Foret', 'Zone costiere'
];

const SPEECH_LANGUAGES = [
  { code: 'fr', label: 'Francais' },
  { code: 'en', label: 'English' },
  { code: 'sw', label: 'Kiswahili' },
  { code: 'yo', label: 'Yoruba' },
  { code: 'ha', label: 'Hausa' },
  { code: 'ig', label: 'Igbo' },
  { code: 'am', label: 'Amharique' },
  { code: 'zu', label: 'Zulu' },
  { code: 'xh', label: 'Xhosa' },
  { code: 'so', label: 'Somali' },
  { code: 'wo', label: 'Wolof' },
  { code: 'ln', label: 'Lingala' },
  { code: 'bm', label: 'Bambara' },
  { code: 'sn', label: 'Shona' },
  { code: 'st', label: 'Sesotho' },
  { code: 'tn', label: 'Tswana' },
  { code: 'mg', label: 'Malagasy' },
  { code: 'rw', label: 'Kinyarwanda' },
  { code: 'lg', label: 'Luganda' },
  { code: 'om', label: 'Oromo' },
  { code: 'ti', label: 'Tigrinya' },
  { code: 'ff', label: 'Fulani' },
  { code: 'af', label: 'Afrikaans' },
];


export default function Diagnostic({ user }) {
  const [crop, setCrop] = useState('');
  const [environment, setEnvironment] = useState('');
  const [location, setLocation] = useState('');
  const [userNotes, setUserNotes] = useState('');
  const [language, setLanguage] = useState('fr');
  const [image, setImage] = useState(null);
  const [imagePreview, setImagePreview] = useState(null);
  const [loading, setLoading] = useState(false);
  const [result, setResult] = useState(null);
  const [error, setError] = useState('');
  const [isListening, setIsListening] = useState(false);
  const [transcribing, setTranscribing] = useState(false);
  const [speechLanguage, setSpeechLanguage] = useState('fr');
  const [geoLoading, setGeoLoading] = useState(false);
  const [coordinates, setCoordinates] = useState({ lat: null, lon: null });
  const [locationDetails, setLocationDetails] = useState(null);
  const { t } = useT();
  const fileInputRef = useRef(null);
  const cameraInputRef = useRef(null);
  const mediaRecorderRef = useRef(null);
  const chunksRef = useRef([]);

  // Geolocalisation automatique au chargement
  useEffect(() => {
    requestGeolocation();
  }, []);

  const requestGeolocation = () => {
    if (!navigator.geolocation) return;

    setGeoLoading(true);

    navigator.geolocation.getCurrentPosition(
      async (position) => {
        const { latitude, longitude } = position.coords;
        setCoordinates({ lat: latitude, lon: longitude });

        try {
          const res = await api.get('/api/weather/reverse-geocode', {
            params: { lat: latitude, lon: longitude }
          });
          const data = res.data;
          setLocation(data.short_name || `${latitude.toFixed(4)}, ${longitude.toFixed(4)}`);
          setLocationDetails(data);
        } catch (err) {
          setLocation(`${latitude.toFixed(4)}, ${longitude.toFixed(4)}`);
          setLocationDetails(null);
        } finally {
          setGeoLoading(false);
        }
      },
      () => {
        setGeoLoading(false);
      },
      {
        enableHighAccuracy: true,
        timeout: 8000,
        maximumAge: 300000,
      }
    );
  };

  const handleImageChange = (e) => {
    const file = e.target.files?.[0];
    if (file) {
      setImage(file);
      const reader = new FileReader();
      reader.onload = (ev) => setImagePreview(ev.target.result);
      reader.readAsDataURL(file);
    }
  };

  const toggleSpeech = async () => {
    if (isListening) {
      setIsListening(false);
      if (mediaRecorderRef.current && mediaRecorderRef.current.state !== 'inactive') {
        mediaRecorderRef.current.stop();
      }
      return;
    }

    setError('');
    if (!navigator.mediaDevices || !navigator.mediaDevices.getUserMedia) {
      setError('Micro non disponible. Ouvrez sur localhost ou utilisez HTTPS.');
      return;
    }
    try {
      const stream = await navigator.mediaDevices.getUserMedia({ audio: true });
      const mediaRecorder = new MediaRecorder(stream, {
        mimeType: MediaRecorder.isTypeSupported('audio/webm;codecs=opus') ? 'audio/webm;codecs=opus' : 'audio/webm',
      });
      chunksRef.current = [];

      mediaRecorder.ondataavailable = (e) => {
        if (e.data.size > 0) chunksRef.current.push(e.data);
      };

      mediaRecorder.onstop = async () => {
        stream.getTracks().forEach((t) => t.stop());
        const blob = new Blob(chunksRef.current, { type: mediaRecorder.mimeType || 'audio/webm' });
        if (!blob || blob.size < 100) {
          setError('Aucun audio enregistre. Reessayez.');
          setTranscribing(false);
          return;
        }
        setTranscribing(true);
        try {
          const formData = new FormData();
          formData.append('audio', blob, 'audio.webm');
          formData.append('language', speechLanguage);
          const res = await api.post('/api/speech-to-text', formData, {
            headers: { 'Content-Type': 'multipart/form-data' },
            timeout: 60000,
          });
          if (res.data.text) {
            setUserNotes((prev) => prev ? prev + ' ' + res.data.text : res.data.text);
          } else {
            setError('Aucun texte detecte. Parlez plus clairement.');
          }
        } catch (err) {
          setError('Erreur transcription: ' + (err.response?.data?.detail || err.message));
        } finally {
          setTranscribing(false);
        }
      };

      mediaRecorderRef.current = mediaRecorder;
      mediaRecorder.start(250);
      setIsListening(true);
    } catch (err) {
      setError('Acces au microphone refuse: ' + (err.message || 'erreur'));
    }
  };

  const sendAudioToServer = async (base64Data, mimeType) => {
    setTranscribing(true);
    setError('');
    try {
      const byteCharacters = atob(base64Data);
      const byteNumbers = new Array(byteCharacters.length);
      for (let i = 0; i < byteCharacters.length; i++) {
        byteNumbers[i] = byteCharacters.charCodeAt(i);
      }
      const byteArray = new Uint8Array(byteNumbers);
      const ext = mimeType.includes('aac') ? '.aac' : mimeType.includes('webm') ? '.webm' : '.m4a';
      const blob = new Blob([byteArray], { type: mimeType });

      const formData = new FormData();
      formData.append('audio', blob, `audio${ext}`);
      const res = await api.post('/api/speech-to-text', formData, {
        headers: { 'Content-Type': 'multipart/form-data' },
        timeout: 60000,
      });
      if (res.data.text) {
        setUserNotes((prev) => prev ? prev + ' ' + res.data.text : res.data.text);
      } else {
        setError('Aucun texte detecte. Parlez plus clairement.');
      }
    } catch (err) {
      setError('Erreur transcription: ' + (err.response?.data?.detail || err.message));
    } finally {
      setTranscribing(false);
    }
  };

  const handleSubmit = async (e) => {
    e.preventDefault();
    if (!crop) {
      setError('Veuillez selectionner une culture');
      return;
    }
    setError('');
    setLoading(true);
    setResult(null);

    const formData = new FormData();
    formData.append('crop', crop);
    formData.append('environment', environment);
    formData.append('user_notes', userNotes);
    formData.append('location', location);
    formData.append('language', language);
    formData.append('user_id', user.id);
    if (coordinates.lat) formData.append('latitude', coordinates.lat);
    if (coordinates.lon) formData.append('longitude', coordinates.lon);
    if (image) formData.append('image', image);

    try {
      const res = await api.post('/api/diagnostic', formData, {
        headers: { 'Content-Type': 'multipart/form-data' },
      });
      setResult(res.data);
    } catch (err) {
      setError(err.response?.data?.detail || 'Erreur lors du diagnostic. Verifiez que le serveur est actif.');
    } finally {
      setLoading(false);
    }
  };

  const downloadPdf = async () => {
    if (!result?.pdf_path) return;
    try {
      const baseUrl = api.defaults.baseURL || '';
      if (isNative) {
        window.open(`${baseUrl}/api/consultations/${result.id}/pdf`, '_system');
        return;
      }
      const res = await api.get(`/api/consultations/${result.id}/pdf`, { responseType: 'blob' });
      const url = URL.createObjectURL(res.data);
      const a = document.createElement('a');
      a.href = url;
      a.download = `diagnostic_${crop}_${Date.now()}.pdf`;
      a.click();
      URL.revokeObjectURL(url);
    } catch {
      setError('Erreur lors du telechargement du PDF');
    }
  };

  const confidenceColor = (score) => {
    if (score >= 0.7) return '#22c55e';
    if (score >= 0.4) return '#ffd54f';
    return '#ef4444';
  };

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
    marginBottom: '20px',
  };

  return (
    <div style={{ display: 'flex', gap: '24px', flexWrap: 'wrap' }}>
      <div style={{ flex: '1 1 400px', minWidth: 0 }}>
        <div style={cardStyle}>
          <h2 style={{ fontSize: '18px', fontWeight: 700, color: '#004d40', marginBottom: '20px', display: 'flex', alignItems: 'center', gap: '8px' }}>
            <div style={{ width: '8px', height: '8px', borderRadius: '50%', background: '#00897b' }} />
            {t('diagTitle')}
          </h2>

          {error && (
            <div style={{ padding: '12px 16px', borderRadius: '10px', background: '#fee2e2', color: '#dc2626', fontSize: '13px', fontWeight: 500, marginBottom: '16px', display: 'flex', alignItems: 'center', gap: '8px' }}>
              <AlertCircle size={16} /> {error}
            </div>
          )}

          <form onSubmit={handleSubmit}>
            <div
              onClick={() => fileInputRef.current?.click()}
              style={{
                border: '2px dashed #00897b',
                borderRadius: '14px',
                padding: '24px',
                textAlign: 'center',
                cursor: 'pointer',
                background: imagePreview ? 'transparent' : '#e0f2f1',
                marginBottom: '16px',
                position: 'relative',
                overflow: 'hidden',
              }}
            >
              {imagePreview ? (
                <img src={imagePreview} alt="Apercu" style={{ width: '100%', maxHeight: '200px', objectFit: 'contain', borderRadius: '10px' }} />
              ) : (
                <div>
                  <Upload size={32} color="#00897b" style={{ margin: '0 auto 8px', display: 'block' }} />
                  <p style={{ color: '#004d40', fontWeight: 600, fontSize: '14px' }}>{t('diagUpload')}</p>
                  <p style={{ color: '#9ca3af', fontSize: '12px' }}>{t('diagUploadHint')}</p>
                </div>
              )}
              <input ref={fileInputRef} type="file" accept="image/*" onChange={handleImageChange} style={{ display: 'none' }} />
            </div>

            <div style={{ display: 'flex', gap: '10px', marginBottom: '16px' }}>
              <button
                type="button"
                onClick={() => cameraInputRef.current?.click()}
                style={{
                  flex: 1,
                  padding: '12px',
                  border: '2px solid #b2dfdb',
                  borderRadius: '12px',
                  background: '#fff',
                  color: '#004d40',
                  fontSize: '13px',
                  fontWeight: 600,
                  cursor: 'pointer',
                  display: 'flex',
                  alignItems: 'center',
                  justifyContent: 'center',
                  gap: '6px',
                  fontFamily: 'var(--font)',
                }}
              >
                <Camera size={18} /> {t('diagCamera')}
              </button>
              <input ref={cameraInputRef} type="file" accept="image/*" capture="environment" onChange={handleImageChange} style={{ display: 'none' }} />
            </div>

            <div style={{ marginBottom: '14px' }}>
              <label style={{ display: 'block', fontSize: '13px', fontWeight: 600, color: '#004d40', marginBottom: '6px' }}>{t('diagCrop')}</label>
              <div style={{ position: 'relative' }}>
                <select value={crop} onChange={(e) => setCrop(e.target.value)} required style={{ ...inputStyle, appearance: 'none', paddingRight: '36px' }}>
                  <option value="">{t('diagCropPlaceholder')}</option>
                  {CROPS.map((c) => <option key={c} value={c}>{c}</option>)}
                </select>
                <ChevronDown size={16} color="#9ca3af" style={{ position: 'absolute', right: '12px', top: '50%', transform: 'translateY(-50%)', pointerEvents: 'none' }} />
              </div>
            </div>

            <div style={{ marginBottom: '14px' }}>
              <label style={{ display: 'block', fontSize: '13px', fontWeight: 600, color: '#004d40', marginBottom: '6px' }}>{t('diagEnvironment')}</label>
              <div style={{ position: 'relative' }}>
                <select value={environment} onChange={(e) => setEnvironment(e.target.value)} style={{ ...inputStyle, appearance: 'none', paddingRight: '36px' }}>
                  <option value="">{t('diagEnvPlaceholder')}</option>
                  {ENVIRONMENTS.map((env) => <option key={env} value={env}>{env}</option>)}
                </select>
                <ChevronDown size={16} color="#9ca3af" style={{ position: 'absolute', right: '12px', top: '50%', transform: 'translateY(-50%)', pointerEvents: 'none' }} />
              </div>
            </div>

            <div style={{ marginBottom: '14px' }}>
              <label style={{ display: 'flex', alignItems: 'center', gap: '6px', fontSize: '13px', fontWeight: 600, color: '#004d40', marginBottom: '6px' }}>
                <MapPin size={14} />
                {t('diagLocation')}
              </label>
              <input
                type="text"
                placeholder={t('diagLocationPlaceholder')}
                value={location}
                onChange={(e) => setLocation(e.target.value)}
                style={inputStyle}
              />
              {/* Details de localisation */}
              <div style={{ marginTop: '6px', display: 'flex', alignItems: 'center', gap: '6px', flexWrap: 'wrap' }}>
                {geoLoading && <Loader2 size={12} className="spin" color="#00897b" />}
                {coordinates.lat ? (
                  <span style={{ fontSize: '11px', color: '#16a34a', display: 'flex', alignItems: 'center', gap: '4px' }}>
                    <Navigation size={10} /> GPS active
                  </span>
                ) : null}
                {locationDetails && (
                  <span style={{ fontSize: '11px', color: '#6b7280' }}>
                    {[
                      locationDetails.city,
                      locationDetails.territory,
                      locationDetails.province,
                      locationDetails.country
                    ].filter(Boolean).join(' • ')}
                  </span>
                )}
              </div>
            </div>

            <div style={{ marginBottom: '14px' }}>
              <label style={{ display: 'block', fontSize: '13px', fontWeight: 600, color: '#004d40', marginBottom: '6px' }}>{t('diagNotes')}</label>
              <div style={{ position: 'relative' }}>
                <textarea
                  placeholder={t('diagNotesPlaceholder')}
                  value={userNotes}
                  onChange={(e) => setUserNotes(e.target.value)}
                  rows={4}
                  style={{ ...inputStyle, resize: 'vertical', minHeight: '100px', paddingRight: '120px' }}
                />
                <div style={{ position: 'absolute', bottom: '8px', right: '8px', display: 'flex', gap: '6px', alignItems: 'center' }}>
                  <select
                    value={speechLanguage}
                    onChange={(e) => setSpeechLanguage(e.target.value)}
                    style={{
                      padding: '4px 6px',
                      borderRadius: '6px',
                      border: '1px solid #c8e6c9',
                      fontSize: '11px',
                      background: '#f1f8e9',
                      color: '#333',
                      maxWidth: '80px',
                    }}
                  >
                    {SPEECH_LANGUAGES.map((l) => (
                      <option key={l.code} value={l.code}>{l.label}</option>
                    ))}
                  </select>
                  <button
                    type="button"
                    onClick={toggleSpeech}
                    title={transcribing ? 'Transcription...' : isListening ? 'Arreter' : 'Parler'}
                    disabled={transcribing}
                    style={{
                      width: '34px',
                      height: '34px',
                      borderRadius: '50%',
                      border: 'none',
                      background: transcribing ? '#ffb300' : isListening ? '#ef4444' : 'linear-gradient(135deg, #00897b, #004d40)',
                      color: '#fff',
                      cursor: transcribing ? 'wait' : 'pointer',
                      display: 'flex',
                      alignItems: 'center',
                      justifyContent: 'center',
                      boxShadow: '0 2px 6px rgba(0,0,0,0.15)',
                      transition: 'all 0.2s',
                      flexShrink: 0,
                    }}
                  >
                    {transcribing ? <Loader2 size={14} className="spin" /> : isListening ? <MicOff size={14} /> : <Mic size={14} />}
                  </button>
                </div>
              </div>
              {isListening && (
                <div style={{ display: 'flex', alignItems: 'center', gap: '6px', marginTop: '6px', color: '#ef4444', fontSize: '12px', fontWeight: 500 }}>
                  <span style={{ width: '8px', height: '8px', borderRadius: '50%', background: '#ef4444', animation: 'pulse 1s infinite' }} />
                  Ecoute en cours...
                </div>
              )}
              {transcribing && (
                <div style={{ display: 'flex', alignItems: 'center', gap: '6px', marginTop: '6px', color: '#ffb300', fontSize: '12px', fontWeight: 500 }}>
                  <span style={{ width: '8px', height: '8px', borderRadius: '50%', background: '#ffb300', animation: 'pulse 1s infinite' }} />
                  Transcription en cours...
                </div>
              )}
            </div>

            <div style={{ marginBottom: '20px' }}>
              <label style={{ display: 'block', fontSize: '13px', fontWeight: 600, color: '#004d40', marginBottom: '6px' }}>{t('diagLanguage')}</label>
              <div style={{ position: 'relative' }}>
                <select value={language} onChange={(e) => setLanguage(e.target.value)} style={{ ...inputStyle, appearance: 'none', paddingRight: '36px' }}>
                  <option value="fr">Francais</option>
                  <option value="en">English</option>
                  <option value="wo">Wolof</option>
                  <option value="ar">Arabe</option>
                </select>
                <ChevronDown size={16} color="#9ca3af" style={{ position: 'absolute', right: '12px', top: '50%', transform: 'translateY(-50%)', pointerEvents: 'none' }} />
              </div>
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
                fontSize: '16px',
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
              {loading ? <Loader2 size={20} className="spin" /> : null}
              {loading ? t('diagLoading') : t('diagAnalyze')}
            </button>
          </form>
        </div>
      </div>

      <div style={{ flex: '1 1 400px', minWidth: 0 }}>
        {result && (
          <>
            <div style={cardStyle}>
              <h2 style={{ fontSize: '18px', fontWeight: 700, color: '#004d40', marginBottom: '16px', display: 'flex', alignItems: 'center', gap: '8px' }}>
                <CheckCircle2 size={20} color="#22c55e" /> {t('diagResult')}
              </h2>

              {result.confidence_score != null && (
                <div style={{ marginBottom: '16px' }}>
                  <div style={{ display: 'flex', justifyContent: 'space-between', marginBottom: '6px' }}>
                    <span style={{ fontSize: '13px', fontWeight: 600, color: '#004d40' }}>Confiance</span>
                    <span style={{ fontSize: '13px', fontWeight: 700, color: confidenceColor(result.confidence_score) }}>
                      {Math.round(result.confidence_score * 100)}%
                    </span>
                  </div>
                  <div style={{ width: '100%', height: '10px', borderRadius: '5px', background: '#e0f2f1', overflow: 'hidden' }}>
                    <div style={{
                      width: `${result.confidence_score * 100}%`,
                      height: '100%',
                      borderRadius: '5px',
                      background: confidenceColor(result.confidence_score),
                      transition: 'width 0.5s ease',
                    }} />
                  </div>
                </div>
              )}

              {result.final_answer && (
                <div style={{
                  background: '#f0fdf4',
                  border: '1px solid #bbf7d0',
                  borderRadius: '12px',
                  padding: '16px',
                  fontSize: '14px',
                  color: '#1a1a1a',
                  lineHeight: 1.7,
                  whiteSpace: 'pre-wrap',
                }}>
                  {result.final_answer}
                </div>
              )}
            </div>

            {result.hypotheses && result.hypotheses.length > 0 && (
              <div style={cardStyle}>
                <h3 style={{ fontSize: '15px', fontWeight: 700, color: '#004d40', marginBottom: '12px' }}>Hypotheses</h3>
                <div style={{ display: 'flex', flexWrap: 'wrap', gap: '8px' }}>
                  {result.hypotheses.map((h, i) => (
                    <span key={i} style={{
                      padding: '6px 14px',
                      borderRadius: '20px',
                      background: '#e0f2f1',
                      color: '#004d40',
                      fontSize: '13px',
                      fontWeight: 500,
                      border: '1px solid #b2dfdb',
                    }}>
                      {typeof h === 'string' ? h : h.name || JSON.stringify(h)}
                    </span>
                  ))}
                </div>
              </div>
            )}

            {result.pdf_path && (
              <div style={cardStyle}>
                <button
                  onClick={downloadPdf}
                  style={{
                    width: '100%',
                    padding: '14px',
                    border: 'none',
                    borderRadius: '50px',
                    background: 'linear-gradient(135deg, #ffd54f, #ffb300)',
                    color: '#004d40',
                    fontSize: '15px',
                    fontWeight: 700,
                    cursor: 'pointer',
                    minHeight: '52px',
                    display: 'flex',
                    alignItems: 'center',
                    justifyContent: 'center',
                    gap: '8px',
                    fontFamily: 'var(--font)',
                  }}
                >
                   <Download size={18} /> {t('diagDownloadPdf')}
                </button>
              </div>
            )}
          </>
        )}

        {!result && !loading && (
          <div style={{ ...cardStyle, textAlign: 'center', padding: '48px 24px' }}>
            <FileText size={48} color="#b2dfdb" style={{ margin: '0 auto 16px', display: 'block' }} />
            <p style={{ color: '#9ca3af', fontSize: '14px', fontWeight: 500 }}>
              Remplissez le formulaire et lancez l'analyse pour obtenir un diagnostic.
            </p>
          </div>
        )}
      </div>

      <style>{`
        @keyframes spin { from { transform: rotate(0deg); } to { transform: rotate(360deg); } }
        @keyframes pulse { 0%, 100% { opacity: 1; } 50% { opacity: 0.4; } }
        .spin { animation: spin 1s linear infinite; }
        select option { background: #fff; color: #004d40; }
        textarea::placeholder, input::placeholder { color: #9ca3af; }
      `}</style>
    </div>
  );
}
