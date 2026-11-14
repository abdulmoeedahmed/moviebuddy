import React from 'react';
import ReactDOM from 'react-dom/client';
import App from './App.jsx';
// Fonts are bundled with the site (no Google Fonts request, so visitors' IP
// addresses are not sent to a third party). All three are SIL OFL licensed.
import '@fontsource/manrope/latin-400.css';
import '@fontsource/manrope/latin-500.css';
import '@fontsource/manrope/latin-600.css';
import '@fontsource/manrope/latin-700.css';
import '@fontsource/inter/latin-900.css';
import '@fontsource/cormorant-garamond/latin-500-italic.css';
import './index.css';

// Entry point: mounts the React tree into <div id="root"> in index.html.
ReactDOM.createRoot(document.getElementById('root')).render(
  <React.StrictMode>
    <App />
  </React.StrictMode>
);
