import { defineConfig } from 'vite';
import react from '@vitejs/plugin-react';

const api = 'http://localhost:8000';

export default defineConfig(({ mode }) => ({
  plugins: [react()],
  // `npm run dev:mock` is the same as setting VITE_MOCK=1. Production builds never include the mock.
  define: mode === 'mock' ? { 'import.meta.env.VITE_MOCK': JSON.stringify('1') } : {},
  server: { proxy: { '/api': api, '/img': api } },
  preview: { proxy: { '/api': api, '/img': api } },
  build: { sourcemap: false },
}));
