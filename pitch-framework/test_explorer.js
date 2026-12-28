// Dependency-free smoke test for DOM rendering, filters, and language state.
// It does not substitute for testing a real browser renderer.
const fs=require('fs'),vm=require('vm'),assert=require('assert'),path=require('path');
const root=path.join(__dirname,'..');
const result=JSON.parse(fs.readFileSync(path.join(__dirname,'results/cohort-results.json')));
const callbacks={}, nodes={}, doc={documentElement:{lang:'en'}};
function element(id){
  if(!nodes[id]){
    const ctx=new Proxy({}, {get:(_,k)=>()=>{},set:()=>true});
    nodes[id]={id,value:'',innerHTML:'',textContent:'',hidden:false,
      addEventListener(ev,fn){(callbacks[id+':'+ev]??=[]).push(fn)},
      getBoundingClientRect(){return {width:760,height:302}},getContext(){return ctx},
      setAttribute(){}};
  }
  return nodes[id];
}
doc.getElementById=element;
Object.entries({cohortYear:'2023',casePitcher:'cole',caseYear:'2023',caseStance:'R',caseType:'FF'}).forEach(([k,v])=>element(k).value=v);
const run=(id,ev)=>callbacks[id+':'+ev].forEach(f=>f());
const sandbox={document:doc,window:{devicePixelRatio:1,addEventListener(){}},fetch:async()=>({ok:true,json:async()=>result}),console,Error,Number,Math};
vm.runInNewContext(fs.readFileSync(path.join(root,'pitcher-framework.js'),'utf8'),sandbox);
setTimeout(()=>{
  assert.equal((element('cohortBody').innerHTML.match(/<tr>/g)||[]).length,5);
  assert(element('caseSummary').innerHTML.includes('3,281'));
  element('casePitcher').value='webb';element('caseType').value='CH';run('casePitcher','change');
  assert(element('caseSummary').innerHTML.includes('CH/SI'));
  assert(element('gapBody').innerHTML.includes('363'));
  element('caseYear').value='2022';run('caseYear','change');
  assert(element('caseSummary').innerHTML.includes('3,006'));
  element('caseStance').value='L';run('caseStance','change');
  assert(element('countBody').innerHTML.includes('/'));
  doc.documentElement.lang='zh-Hant';run('zh','click');
  assert(element('caseSummary').innerHTML.includes('有效投球'));
  console.log('PASS: cohort render, pitcher/year/stance filters, trajectory table, language mutation (mock DOM).');
},0);
