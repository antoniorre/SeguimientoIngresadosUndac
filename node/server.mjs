import http from 'node:http';
import {pathToFileURL} from 'node:url';
const hop = new Set(['connection','keep-alive','proxy-authenticate','proxy-authorization','te','trailer','transfer-encoding','upgrade']);
function clean(headers) {
  const blocked = new Set([...hop, ...(headers.connection || '').split(',').map(x => x.trim().toLowerCase())]);
  return Object.fromEntries(Object.entries(headers).filter(([key]) => !blocked.has(key) && !key.startsWith('x-forwarded-') && key !== 'forwarded'));
}
export function createGateway(upstream = 'http://flask:5000') {
  const target = new URL(upstream);
  const attempts = new Map();
  const timer = setInterval(() => {for(const [key, value] of attempts) if(value.until < Date.now()) attempts.delete(key);}, 60000).unref();
  const server = http.createServer({maxHeaderSize:16384}, (req,res) => {
    res.setHeader('X-Content-Type-Options','nosniff');
    if (!req.url.startsWith('/') || req.url.startsWith('//')) {res.writeHead(400).end();return;}
    const path = new URL(req.url, 'http://localhost').pathname;
    if (path === '/api/status' && req.method === 'GET') {
      res.writeHead(200, {'Content-Type':'application/json','Cache-Control':'no-store'}).end(JSON.stringify({service:'egresados',status:'ok'}));return;
    }
    if (!['GET','HEAD','POST','OPTIONS'].includes(req.method)) {res.writeHead(405).end();return;}
    if (req.method === 'POST' && /^\/(login|login-personal|verificar|registro|crear-cuenta|confirmar-correo|mi-cuenta\/verificar-correo|recuperar-contrasena|restablecer-contrasena)(\/|$)/.test(path)) {
      const key = req.socket.remoteAddress;
      const now = Date.now();
      let limit = attempts.get(key);
      if (!limit || limit.until < now) {limit = {count:0, until:now+600000};attempts.set(key,limit);}
      if (++limit.count > 20) {res.writeHead(429, {'Retry-After':String(Math.ceil((limit.until-now)/1000))}).end('Demasiados intentos. Intenta en unos minutos.');return;}
    }
    const headers = clean(req.headers);
    if (process.env.PUBLIC_HTTPS === 'true') headers['x-forwarded-proto'] = 'https';
    const proxy = http.request({hostname:target.hostname,port:target.port || 80,path:req.url,method:req.method,headers}, response => {
      res.writeHead(response.statusCode, clean(response.headers));response.pipe(res);
      response.on('error', () => res.destroy());
    });
    proxy.setTimeout(60000, () => proxy.destroy());
    proxy.on('error', () => {if(!res.headersSent)res.writeHead(502, {'Content-Type':'text/plain; charset=utf-8'}).end('Servicio temporalmente no disponible.');else res.destroy();});
    let bytes = 0;
    req.on('data', chunk => {bytes += chunk.length;if(bytes > 5*1024*1024){res.writeHead(413).end();proxy.destroy();req.unpipe(proxy);}});
    req.on('aborted', () => proxy.destroy());
    req.pipe(proxy);
  });
  server.requestTimeout = 65000;
  server.headersTimeout = 10000;
  server.on('close', () => clearInterval(timer));
  return server;
}
if (process.argv[1] && import.meta.url === pathToFileURL(process.argv[1]).href) {
  const server = createGateway(process.env.FLASK_URL);
  server.listen(Number(process.env.PORT || 3000), '0.0.0.0');
  process.on('SIGTERM', () => server.close());
}
