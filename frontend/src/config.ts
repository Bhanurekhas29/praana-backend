import { Platform } from 'react-native';

// The Android emulator reaches your computer at 10.0.2.2. Everything else uses localhost.
// A real phone needs EXPO_PUBLIC_API_URL set to your computer's address (see .env.example).
const fallback = Platform.OS === 'android' ? 'http://10.0.2.2:8000' : 'http://localhost:8000';

export const API_ORIGIN = (process.env.EXPO_PUBLIC_API_URL || fallback).replace(/\/+$/, '');
export const API_BASE = `${API_ORIGIN}/api/v1`;
