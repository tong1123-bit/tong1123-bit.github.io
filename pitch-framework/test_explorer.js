// Dependency-free V2 UI smoke test with local snapshot files and mock DOM.
const fs=require('fs'),vm=require('vm'),assert=require('assert'),path=require('path');
const root=path.join(__dirname,'..'),callbacks={},nodes={},doc={documentElement:{lang:'en'}};
function element(id){
  if(!nodes[id]){
    const ctx=new Proxy({}, {get:(_,k)=>()=>{},set:()=>true});
    const node={id,value:'',textContent:'',hidden:false,attrs:{},
      addEventListener(ev,fn){(callbacks[id+':'+ev]??=[]).push(fn)},
      getBoundingClientRect(){return {width:760,height:302}},getContext(){return ctx},
      setAttribute(k,v){this.attrs[k]=v}};
    Object.defineProperty(node,'innerHTML',{get(){return this.html||''},set(v){this.html=v;const m=v.match(/<option(?: value="([^"]+)")?>([^<]+)<\/option>/); if(m)this.value=m[1]||m[2]}});
    nodes[id]=node;
  }
  return nodes[id];
}
doc.getElementById=element;element('caseStance').value='R';
const run=(id,ev)=>Promise.all((callbacks[id+':'+ev]||[]).map(f=>f()));
const sandbox={document:doc,window:{devicePixelRatio:1,addEventListener(){}},fetch:async url=>({ok:true,json:async()=>JSON.parse(fs.readFileSync(path.join(root,url)))}),console,Error,Number,Math};
vm.runInNewContext(fs.readFileSync(path.join(root,'pitcher-framework.js'),'utf8'),sandbox);
(async()=>{
 await new Promise(r=>setTimeout(r,50));
 assert.equal((element('cohortBody').innerHTML.match(/<tr>/g)||[]).length,20);
 assert(element('casePitcher').innerHTML.includes('Yoshinobu Yamamoto'));
 assert(element('caseYear').innerHTML.includes('2026'));
 element('casePitcher').value='yamamoto';await run('casePitcher','change');
 assert(!element('caseYear').innerHTML.includes('2022'));
 assert(element('caseStatus').textContent.includes('2022, 2023'));
 element('caseYear').value='2024';await run('caseYear','change');
 assert(element('caseSummary').innerHTML.includes('1,469'));
 assert(element('gapBody').innerHTML.includes('→'));
 doc.documentElement.lang='zh-Hant';await run('zh','click');
 assert(element('caseSummary').innerHTML.includes('有效投球'));
 assert(element('caseJson').attrs.href.endsWith('yamamoto.json'));
 console.log('PASS V2: twenty cases, lazy pitcher fetch, missing-year handling, year/language changes, per-player download');
})().catch(e=>{console.error(e);process.exitCode=1});
