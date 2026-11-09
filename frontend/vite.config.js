import { defineConfig } from 'vite';
import react from '@vitejs/plugin-react';

// Vite build/dev-server configuration. The React plugin enables JSX and fast refresh.
//
// host: true  -> the dev server listens on every network interface, so phones and
//                laptops on the same Wi-Fi can open http://<this-PC's-IP>:5173
// proxy       -> requests to /api are forwarded to the FastAPI backend on this PC.
//                The backend itself stays private (127.0.0.1); other devices only
//                ever talk to this dev server.
export default defineConfig({
  plugins: [react()],
  server: {
    host: true,
    port: 5173,
    strictPort: true,
    open: false,
    proxy: {
      '/api': { target: 'http://127.0.0.1:8000', changeOrigin: true },
    },
  },
});
