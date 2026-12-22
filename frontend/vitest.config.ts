import react from '@vitejs/plugin-react';
import { defineConfig } from 'vitest/config';

export default defineConfig({
  plugins: [react()],
  envDir: './tests',
  test: {
    environment: 'jsdom',
    setupFiles: ['./tests/setupTests.ts'],
    include: ['tests/**/*.test.tsx'],
    clearMocks: true,
    env: {
      VITE_API_BASE_URL: 'http://127.0.0.1:8000',
    },
  },
});
