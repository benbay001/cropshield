import axios from 'axios';
import { Capacitor } from '@capacitor/core';

const isNative = Capacitor.isNativePlatform();

const api = axios.create({
  baseURL: isNative
    ? 'http://10.132.100.179:8001'
    : (window.location.hostname === 'localhost' || window.location.hostname === '127.0.0.1'
      ? 'http://localhost:8001'
      : `http://${window.location.hostname}:8001`),
  headers: {
    'Content-Type': 'application/json',
  },
});

export default api;
