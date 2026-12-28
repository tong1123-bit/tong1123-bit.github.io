(function(){
 "use strict";
 const $=id=>document.getElementById(id), zh=()=>document.documentElement.lang.startsWith("zh");
 const fmt=(v,n=1)=>v==null?"—":Number(v).toFixed(n);
 const tr=(en,tw)=>zh()?tw:en, int=v=>Number(v).toLocaleString("en-US");
 const root="pitch-framework/results-v2/";
 let index=null,active=null,request=0;
 const cache=new Map();
 const season=(p,y)=>p?.seasons.find(s=>s.year===Number(y));
 const row=(cells)=>"<tr>"+cells.map(v=>"<td>"+v+"</td>").join("")+"</tr>";
 function cohort(){
   const y=Number($("cohortYear").value);
   $("cohortBody").innerHTML=index.cases.map(p=>{
     const s=season(p,y);
     return s?row([p.name,int(s.valid),s.games,p.target_pair||"—",int(s.qualified_pairs),s.plate_gaps.map(x=>x.order+" "+fmt(x.median_in,2)).join(" · ")||"—"])
     :row([p.name,tr("No recorded rows","無逐球紀錄"),"—",p.target_pair||"—","—","—"]);
   }).join("");
 }
 function profile(p,s){
  $("caseSummary").innerHTML=[
   [int(s.qa.valid),tr("Valid pitches","有效投球")],
   [int(s.qa.adjacent_pairs),tr("Adjacent pairs","相鄰球對")],
   [p.target_pair_selected||"—",tr("Candidate pair","候選球對")]
  ].map(x=>'<div class="metric"><strong>'+x[0]+'</strong><span>'+x[1]+'</span></div>').join("");
  $("profileBody").innerHTML=s.profile.map(x=>row([x.pitch,'<div class="bar-cell">'+fmt(x.usage_pct,1)+'%<div class="usage-track"><span style="width:'+x.usage_pct+'%"></span></div></div>',int(x.n),fmt(x.mph),fmt(x.arm_movement_in),fmt(x.vertical_movement_in),fmt(x.release_height_in)])).join("");
  const t=p.target_pair_selected?.split("/")||[];
  const target=s.pairs.filter(x=>t.includes(x.order.split("→")[0])&&t.includes(x.order.split("→")[1])&&x.order.split("→")[0]!==x.order.split("→")[1]);
  $("pairBody").innerHTML=target.map(x=>row([x.order,int(x.n),fmt(x.velocity_diff_mph),fmt(x.release_gap_in,2),fmt(x.vertical_diff_in,2),x.overlap_pct==null?"—":fmt(x.overlap_pct,1)+"% ("+x.overlap_games+" G)"])).join("")||row([tr("No candidate","無候選球對"),"—","—","—","—","—"]);
  const before=$("caseType").value;
  $("caseType").innerHTML=s.profile.map(x=>'<option value="'+x.pitch+'">'+x.pitch+'</option>').join("");
  if(s.profile.some(x=>x.pitch===before))$("caseType").value=before;
 }
 function counts(s){
  const stance=$("caseStance").value,pt=$("caseType").value;
  $("countBody").innerHTML=[0,1,2,3].map(b=>row([b,...[0,1,2].map(k=>{
    const x=s.counts.find(z=>z.stand===stance&&z.pitch===pt&&z.balls===b&&z.strikes===k);
    return x?"<strong>"+fmt(x.usage_pct)+"%</strong><br><small>"+x.n+" / "+x.denom+(x.denom<30?" *":"")+"</small>":"—";
  })])).join("");
 }
 const names={two_strikes_minus_first:["Two strikes − first pitch","兩好球 − 首球"],full_minus_1_2:["3–2 − 1–2","3–2 − 1–2"],opposite_minus_same_first:["Opposite − same hand, first pitch","首球：異側打者 − 同側打者"],opposite_minus_same_two_strikes:["Opposite − same hand, two strikes","兩好球：異側打者 − 同側打者"]};
 function contrasts(p){
  const pitch=$("caseType").value;
  $("contrastBody").innerHTML=Object.entries(names).map(([key,labels])=>row([tr(...labels),...index.year_range.map(y=>{
   const x=season(p,y)?.contrasts.find(z=>z.pitch===pitch&&z.contrast===key);
   return x?fmt(x.delta_pp)+" ["+fmt(x.lo95_pp)+", "+fmt(x.hi95_pp)+"]<br><small>n="+x.denom_a+" / "+x.denom_b+"</small>":"—";
  })])).join("");
 }
 function gap(p,s){
  $("gapBody").innerHTML=s.trajectory.map(x=>row([x.order,int(x.n),fmt(x.planes["50"][1],2),fmt(x.planes["25"][1],2),fmt(x.planes["0"][1],2),fmt(x.growth_median_in,2)+" ["+fmt(x.growth_lo95_in,2)+", "+fmt(x.growth_hi95_in,2)+"]"])).join("")||row([tr("No qualified pair","無合格球對"),"—","—","—","—","—"]);
  const e=$("gapChart"),rect=e.getBoundingClientRect(),w=rect.width,h=rect.height;if(w<30||h<30)return;
  const scale=Math.min(window.devicePixelRatio||1,2);e.width=w*scale;e.height=h*scale;const ctx=e.getContext("2d");ctx.scale(scale,scale);ctx.clearRect(0,0,w,h);
  ctx.font="11px system-ui";ctx.fillStyle="#536b84";
  if(!s.trajectory.length){ctx.textAlign="center";ctx.fillText(tr("No qualified target pairs in this season","本季無合格候選球對"),w/2,h/2);return}
  const pad={l:42,r:20,t:35,b:43},cw=w-pad.l-pad.r,ch=h-pad.t-pad.b,colors=["#1b66b8","#c56a1a"];
  const max=Math.max(25,...s.trajectory.flatMap(x=>Object.values(x.planes).map(q=>q[1]))),Y=Math.ceil(max/5)*5;
  const X=ft=>pad.l+(50-ft)/50*cw,V=v=>pad.t+ch*(1-v/Y);
  ctx.strokeStyle="#e0e8f0";ctx.textAlign="right";ctx.textBaseline="middle";
  for(let v=0;v<=Y;v+=5){ctx.beginPath();ctx.moveTo(pad.l,V(v));ctx.lineTo(w-pad.r,V(v));ctx.stroke();ctx.fillText(v,pad.l-6,V(v));}
  ctx.textAlign="center";for(let ft=50;ft>=0;ft-=10)ctx.fillText(ft,X(ft),h-pad.b+12);
  ctx.fillText(tr("Feet before plate front","距本壘前緣（英尺）"),pad.l+cw/2,h-9);
  ctx.textAlign="left";ctx.fillText(tr("Median gap (in)","中位距離（in）"),pad.l,10);
  s.trajectory.forEach((series,i)=>{
   const pts=Object.keys(series.planes).map(Number).sort((a,b)=>b-a);
   ctx.strokeStyle=colors[i];ctx.lineWidth=3;ctx.beginPath();pts.forEach((ft,j)=>j?ctx.lineTo(X(ft),V(series.planes[String(ft)][1])):ctx.moveTo(X(ft),V(series.planes[String(ft)][1])));ctx.stroke();
   ctx.fillStyle=colors[i];ctx.fillText(series.order+"  n="+series.n,pad.l+Math.floor(cw/2)*i,24);
   for(const ft of pts){ctx.beginPath();ctx.arc(X(ft),V(series.planes[String(ft)][1]),3,0,2*Math.PI);ctx.fill();}
  });
  e.setAttribute("aria-label",p.name+" "+s.year+" "+tr("median reconstructed flight gap, inches","重建飛行距離中位數，英吋"));
 }
 function details(reset=true){
  if(!active)return;
  const s=season(active,$("caseYear").value);if(!s)return;
  if(reset)profile(active,s);counts(s);contrasts(active);gap(active,s);
  $("caseStatus").textContent=tr("Observed seasons: ","有資料球季：")+active.seasons.map(s=>s.year).join(", ")+(active.missing_seasons.length?tr(" · No recorded rows: ","・無逐球紀錄：")+active.missing_seasons.join(", "):"");
 }
 async function activate(){
   const key=$("casePitcher").value,p=index.cases.find(x=>x.key===key),token=++request,old=Number($("caseYear").value);
   $("caseStatus").textContent=tr("Loading pitcher data…","載入投手資料…");
   try{
     if(!cache.has(key)){const r=await fetch(root+p.file);if(!r.ok)throw Error(r.status);cache.set(key,await r.json())}
     if(token!==request)return;
     active=cache.get(key);const years=active.seasons.map(x=>x.year).sort((a,b)=>b-a);
     $("caseYear").innerHTML=years.map(y=>'<option>'+y+'</option>').join("");
     $("caseYear").value=String(years.includes(old)?old:years[0]);
     $("caseJson").setAttribute("href",root+p.file);
     details();
   }catch(e){if(token===request){active=null;$("caseStatus").textContent=tr("Could not load pitcher data. Try again.","無法載入投手資料，請重試。")}}
 }
 fetch(root+"cohort-index.json").then(r=>{if(!r.ok)throw Error(r.status);return r.json()}).then(d=>{
   if(d.schema_version!==2||!d.cases.length)throw Error("Invalid index");
   index=d;$("dataStatus").hidden=true;$("totalCases").textContent=int(d.case_count);$("totalPitches").textContent=int(d.total_pitches);
   const years=[...d.year_range].reverse();$("cohortYear").innerHTML=years.map(y=>'<option>'+y+'</option>').join("");
   $("casePitcher").innerHTML=d.cases.map(p=>'<option value="'+p.key+'">'+p.name+' ('+p.hand+')'+'</option>').join("");
   $("cohortYear").addEventListener("change",cohort);$("casePitcher").addEventListener("change",activate);
   $("caseYear").addEventListener("change",()=>details());["caseStance","caseType"].forEach(id=>$(id).addEventListener("change",()=>details(false)));
   ["en","zh"].forEach(id=>$(id).addEventListener("click",()=>{cohort();details()}));
   window.addEventListener("resize",()=>{const s=season(active,$("caseYear").value);if(s)gap(active,s)});
   cohort();activate();
 }).catch(()=>{$("dataStatus").hidden=false;$("dataStatus").textContent=tr("Could not load analysis. Use the CSV downloads below.","無法載入分析結果，請使用下方 CSV。")});
})();
