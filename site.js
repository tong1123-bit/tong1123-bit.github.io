(function(){
  "use strict";
  let language='en';
  try{if(localStorage.getItem('aaron-portfolio-language')==='zh')language='zh';}catch(_){}
  const $=id=>document.getElementById(id), data=window.PORTFOLIO_DATA||{};
  const lang=(en,zh)=>language==='zh'?zh:en;
  const colors={light:['#1b66b8','#c56a1a'],dark:['#72baff','#f5ae64']};
  const directions=['FF → KC','KC → FF'];
  function setLanguage(code){
    language=code==='zh'?'zh':'en';document.documentElement.lang=language==='zh'?'zh-Hant':'en';
    document.title=document.documentElement.dataset[language==='zh'?'titleZh':'titleEn'];
    ['en','zh'].forEach(id=>{const b=$(id);if(b)b.setAttribute('aria-pressed',String(id===language));});
    try{localStorage.setItem('aaron-portfolio-language',language);}catch(_){}
    redraw();
  }
  $('en')?.addEventListener('click',()=>setLanguage('en'));$('zh')?.addEventListener('click',()=>setLanguage('zh'));
  function hexAlpha(hex,alpha){const v=parseInt(hex.slice(1),16);return 'rgba('+[(v>>16)&255,(v>>8)&255,v&255,alpha].join(',')+')';}
  function canvasPlot(canvas,season,selected,dark,plane){
    if(!canvas||!data.trajectories)return;
    const rect=canvas.getBoundingClientRect(),w=Math.floor(rect.width),h=Math.floor(rect.height);
    if(w<100||h<100)return;
    const dpr=Math.min(window.devicePixelRatio||1,2);canvas.width=Math.round(w*dpr);canvas.height=Math.round(h*dpr);
    const c=canvas.getContext('2d');c.scale(dpr,dpr);c.clearRect(0,0,w,h);
    const small=w<390,pad={l:small?34:42,r:13,t:22,b:43},cw=w-pad.l-pad.r,ch=h-pad.t-pad.b;
    const Y=30, X=ft=>pad.l+(50-ft)/50*cw, V=y=>pad.t+ch*(1-y/Y);
    const fg=dark?'#b9cde0':'#587087',grid=dark?'#36516c':'#e0e8f0',palette=dark?colors.dark:colors.light;
    c.font='11px system-ui, sans-serif';c.fillStyle=fg;c.textAlign='right';c.textBaseline='middle';
    for(let y=0;y<=Y;y+=5){c.strokeStyle=grid;c.lineWidth=1;c.beginPath();c.moveTo(pad.l,V(y));c.lineTo(w-pad.r,V(y));c.stroke();c.fillText(y,pad.l-7,V(y));}
    c.textAlign='left';c.fillText(lang('Gap (in)','距離 (in)'),pad.l,8);
    c.textAlign='center';for(let x=50;x>=0;x-=10)c.fillText(x,X(x),h-pad.b+15);
    c.fillText(lang('Feet before plate front','距本壘前緣（英尺）'),pad.l+cw/2,h-7);
    const series=selected==='both'?directions:[selected];
    const rowsFor=d=>data.trajectories[season+'|'+d];
    if(!dark){
      for(const d of series){const rows=rowsFor(d),color=palette[directions.indexOf(d)];c.beginPath();rows.forEach((v,i)=>i?c.lineTo(X(v.ft),V(v.q75)):c.moveTo(X(v.ft),V(v.q75)));[...rows].reverse().forEach(v=>c.lineTo(X(v.ft),V(v.q25)));c.closePath();c.fillStyle=hexAlpha(color,.15);c.fill();}
    }
    for(const d of series){const rows=rowsFor(d),color=palette[directions.indexOf(d)];c.beginPath();rows.forEach((v,i)=>i?c.lineTo(X(v.ft),V(v.median)):c.moveTo(X(v.ft),V(v.median)));c.lineWidth=dark?2.6:3;c.strokeStyle=color;c.stroke();}
    if(plane!==null){
      c.save();c.setLineDash([4,4]);c.strokeStyle=dark?'#adc9e2':'#7895ae';c.lineWidth=1.5;c.beginPath();c.moveTo(X(plane),pad.t);c.lineTo(X(plane),pad.t+ch);c.stroke();c.restore();
      for(const d of series){const y=rowsFor(d).find(row=>row.ft===plane).median;c.beginPath();c.arc(X(plane),V(y),4.5,0,2*Math.PI);c.fillStyle=palette[directions.indexOf(d)];c.fill();c.lineWidth=2;c.strokeStyle=dark?'#102b46':'#fff';c.stroke();}
    }
    canvas.setAttribute('aria-label',lang('Flight separation chart for '+season+'; median geometric gap in inches, from 50 feet to the front of home plate.','飛行分離圖表 '+season+'：本壘前 50 英尺至前緣，中位幾何距離（英吋）。'));
    if(dark)canvas.setAttribute('aria-label',lang('2023 median flight separation; 155 FF to KC and 156 KC to FF pairs.','2023 年中位飛行分離：FF 至 KC 155 組，KC 至 FF 156 組。'));
  }
  function drawHero(){canvasPlot($('heroPlot'),'2023','both',true,null);}
  function drawTrajectory(){
    const plot=$('trajectoryPlot');if(!plot||!data.trajectories)return;
    const year=$('trajectorySeason').value,order=$('trajectoryOrder').value,plane=+$('planeRange').value;
    $('planeOutput').textContent=plane+' ft';
    $('trajectoryLegend').innerHTML=(order==='both'?directions:[order]).map(d=>'<span><i style="--key:'+colors.light[directions.indexOf(d)]+'"></i> '+d+'</span>').join('');
    $('trajectoryValues').innerHTML=(order==='both'?directions:[order]).map(d=>{
      const row=data.trajectories[year+'|'+d].find(x=>x.ft===plane);
      return '<div class="trajectory-stat" style="--series:'+colors.light[directions.indexOf(d)]+'"><b>'+year+' · '+d+' · n = '+row.n+'</b><strong>'+row.median.toFixed(2)+' in</strong><small>'+lang('Median · middle 50%: ','中位數・中間 50%：')+row.q25.toFixed(2)+'–'+row.q75.toFixed(2)+' in</small></div>';
    }).join('');
    canvasPlot(plot,year,order,false,plane);
  }
  function drawHeat(){
    const grid=$('heatGrid');if(!grid||!data.counts)return;
    const stand=$('heatStance').value,pitch=$('heatPitch').value;
    let html='<div class="heat-axis">'+lang('B / S','壞 / 好')+'</div>';
    for(let s=0;s<3;s++)html+='<div class="heat-axis">'+s+' '+lang(s===1?'strike':'strikes','好球')+'</div>';
    for(let b=0;b<4;b++){
      html+='<div class="heat-axis">'+b+' '+lang(b===1?'ball':'balls','壞球')+'</div>';
      for(let s=0;s<3;s++){
        const row=data.counts.find(r=>r.stand===stand&&r.count===b+'-'+s),n=row.pitches[pitch],v=100*n/row.n,t=v/100;
        const a=[228,238,249],z=[21,90,155],rgb=a.map((x,i)=>Math.round(x+(z[i]-x)*t));
        html+='<div class="heat-cell" style="background:rgb('+rgb.join(',')+');color:'+(t>.58?'#fff':'#102b46')+'" aria-label="'+row.count+' · '+pitch+' '+v.toFixed(1)+'%, '+n+' / '+row.n+'"><strong>'+v.toFixed(1)+'%</strong><small>'+n+' / '+row.n+'</small></div>';
      }
    }
    grid.innerHTML=html;
  }
  function redraw(){drawHero();drawTrajectory();drawHeat();}
  ['trajectorySeason','trajectoryOrder','heatStance','heatPitch'].forEach(id=>$(id)?.addEventListener('change',redraw));
  $('planeRange')?.addEventListener('input',drawTrajectory);
  if('ResizeObserver' in window){const observer=new ResizeObserver(()=>{drawHero();drawTrajectory();});['heroPlot','trajectoryPlot'].forEach(id=>{if($(id))observer.observe($(id));});}
  else window.addEventListener('resize',redraw);
  setLanguage(language);
})();
