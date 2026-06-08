// Minimal proxy: serves dashboard static files and forwards /api/* to the FastAPI process
const http = require('http');
const fs = require('fs');
const path = require('path');
const { execSync, spawn } = require('child_process');

const PORT = 8000;
const DASHBOARD = path.join(__dirname, 'dashboard');

// MIME types for static files
const MIME = {
  '.html': 'text/html',
  '.js': 'application/javascript',
  '.css': 'text/css',
  '.json': 'application/json',
  '.png': 'image/png',
  '.ico': 'image/x-icon',
};

// Start FastAPI on an internal port
const API_PORT = 8001;
const api = spawn('python3', [
  '-c',
  `
import sys, os
sys.path.insert(0, '${__dirname}')
os.chdir('${__dirname}')
import uvicorn
uvicorn.run('api.main:app', host='127.0.0.1', port=${API_PORT}, loop='asyncio', log_level='warning')
`
], { stdio: 'inherit' });

api.on('error', (e) => console.error('API process error:', e.message));

// Give FastAPI a moment to start
setTimeout(() => {
  const server = http.createServer((req, res) => {
    // Proxy /api/* to FastAPI
    if (req.url.startsWith('/api/')) {
      const options = {
        hostname: '127.0.0.1',
        port: API_PORT,
        path: req.url,
        method: req.method,
        headers: req.headers,
      };
      const proxy = http.request(options, (apiRes) => {
        res.writeHead(apiRes.statusCode, {
          ...apiRes.headers,
          'Access-Control-Allow-Origin': '*',
        });
        apiRes.pipe(res);
      });
      proxy.on('error', () => res.writeHead(503).end('API unavailable'));
      req.pipe(proxy);
      return;
    }

    // Serve dashboard static files
    let filePath = req.url === '/' ? '/index.html' : req.url;
    filePath = path.join(DASHBOARD, filePath);

    fs.readFile(filePath, (err, data) => {
      if (err) {
        // Fall back to index.html for SPA
        fs.readFile(path.join(DASHBOARD, 'index.html'), (e, d) => {
          if (e) { res.writeHead(404).end('Not found'); return; }
          res.writeHead(200, { 'Content-Type': 'text/html' });
          res.end(d);
        });
        return;
      }
      const ext = path.extname(filePath);
      res.writeHead(200, { 'Content-Type': MIME[ext] || 'application/octet-stream' });
      res.end(data);
    });
  });

  server.listen(PORT, '0.0.0.0', () => {
    console.log(`AXIS running on http://0.0.0.0:${PORT}`);
  });
}, 2000);

process.on('exit', () => api.kill());
process.on('SIGINT', () => { api.kill(); process.exit(); });
