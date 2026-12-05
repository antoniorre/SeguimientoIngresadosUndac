import test from 'node:test';
import assert from 'node:assert/strict';
import http from 'node:http';
import {createGateway} from './server.mjs';
test('proxy preserves cookies and POST, strips spoofed headers and limits attempts', async () => {
    const upstream = http.createServer((req,res) => {
        let body=''; req.on('data', chunk => body+=chunk);
        req.on('end', () => {res.setHeader('Set-Cookie',['session=test; HttpOnly']);res.end(JSON.stringify({method:req.method,body,headers:req.headers}));});
    });
    await new Promise(r => upstream.listen(0,'127.0.0.1',r));
    const gateway = createGateway(`http://127.0.0.1:${upstream.address().port}`);
    await new Promise(r => gateway.listen(0,'127.0.0.1',r));
    const base=`http://127.0.0.1:${gateway.address().port}`;
    try {
        const result = await fetch(base+'/perfil',{method:'POST',headers:{'X-Forwarded-For':'spoof','X-CSRFToken':'token'},body:'hello'});
        assert.match(result.headers.get('set-cookie'), /session=test/);
        const data = await result.json();
        assert.equal(data.body,'hello');assert.equal(data.headers['x-forwarded-for'],undefined);assert.equal(data.headers['x-csrftoken'],'token');
        for(let i=0;i<20;i++) assert.equal((await fetch(base+'/login',{method:'POST'})).status,200);
        assert.equal((await fetch(base+'/login',{method:'POST'})).status,429);
        assert.equal((await fetch(base+'/api/status')).status,200);
        assert.equal((await fetch(base+'/x',{method:'DELETE'})).status,405);
    } finally {gateway.closeAllConnections();upstream.closeAllConnections();await Promise.all([new Promise(r=>gateway.close(r)),new Promise(r=>upstream.close(r))]);}
});
