// The simulator shares the Mac's localhost. On a real phone, set
// EXPO_PUBLIC_API_URL to the Mac's network address.
export const API_URL = process.env.EXPO_PUBLIC_API_URL ?? 'http://127.0.0.1:8000/api';
