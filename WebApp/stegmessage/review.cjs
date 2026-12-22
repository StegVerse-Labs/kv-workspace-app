'use strict'
const fs=require('node:fs'), path=require('node:path'), crypto=require('node:crypto'), assert=require('node:assert/strict')
const {spawnSync}=require('node:child_process')
process.chdir(__dirname)
const manifest=JSON.parse(fs.readFileSync('manifest.json'))
const hash=bytes=>crypto.createHash('sha256').update(bytes).digest('hex')
const digest=hash(fs.readFileSync('manifest.json'))
console.log('Manifest SHA-256',digest)
if(process.env.MANIFEST_SHA256)assert.equal(digest,process.env.MANIFEST_SHA256,'External manifest pin mismatch')
const allow=new Set(['manifest.json'])
for(const f of manifest.files){
 assert(!path.isAbsolute(f.path)&&!f.path.split('/').includes('..')&&!allow.has(f.path))
 assert(fs.lstatSync(f.path).isFile(),f.path)
 const b=fs.readFileSync(f.path)
 assert.equal(b.length,f.bytes,f.path)
 assert.equal(hash(b),f.sha256,f.path)
 allow.add(f.path)
}
console.log('PASS payload integrity',manifest.files.length,'files')
const sources=['dist/chain.js','dist/messaging.js']
const text=f=>fs.readFileSync(f,'utf8')
function run(name,files){
 const r=spawnSync(process.execPath,['-'],{input:files.map(text).join('\n'),encoding:'utf8',timeout:20000})
 console.log(name,r.stdout.trim())
 if(r.error)throw r.error
 if(r.stderr)console.error(r.stderr)
 assert.equal(r.status,0,name)
 assert(r.stdout.includes('PASS'),name)
}
run('Replay suite',['tests/bootstrap.cjs',...sources,'tests/replay.cjs'])
run('Independent suite',['tests/bootstrap.cjs',...sources,'tests/independent.cjs'])
if(!process.argv.includes('--serve')){
 console.log('BROWSER NOT RUN. Run node review.cjs --serve and open the printed loopback URL to use the app face.')
}else{
 const mime={'.html':'text/html','.js':'text/javascript','.css':'text/css','.json':'application/json'}
 const http=require('node:http').createServer((req,res)=>{
  const f=req.url==='/'?'index.html':req.url.slice(1)
  if(!allow.has(f)||req.method!=='GET'){res.writeHead(404);res.end();return}
  res.writeHead(200,{'Content-Type':(mime[path.extname(f)]||'text/plain')+'; charset=utf-8','Cache-Control':'no-store'})
  res.end(fs.readFileSync(f))
 }).listen(0,'127.0.0.1',()=>console.log('Open http://127.0.0.1:'+http.address().port+'/ in a current browser. Ctrl+C stops the server.'))
}
