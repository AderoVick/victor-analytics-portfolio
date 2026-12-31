'use strict';
const el=id=>document.getElementById(id);
const dims=['region','product','channel'];
const currency=v=>(v/100).toLocaleString('en-GB',{minimumFractionDigits:2,maximumFractionDigits:2});
const count=x=>x.toLocaleString('en-GB');
const pct=(a,b)=>b?(a*100/b).toFixed(1)+'%':'—';
const names=['Jan','Feb','Mar','Apr','May','Jun','Jul','Aug','Sep','Oct','Nov','Dec'];
let rows,selection,headers,downloadUrl;
function label(id,value){el(id).textContent=value;}
function scenario(){
  const cap=Number(el('limit').value),loss=Number(el('loss').value);
  const v=aggregate(selection,cap,loss);
  label('pct',cap+'%');
  label('losspct',loss+'%');
  label('affected',count(v.changed)+' of '+count(selection.length)+' sales lines affected.');
  label('revised',currency(v.scenario));
  const change=v.scenario-v.net;
  const volume=loss?' if capped lines sell '+loss+'% fewer units':' at constant volume';
  label('delta',v.changed?(change<0?'Decrease of ':'Increase of ')+currency(Math.abs(change))+volume+'.':'No change.');
  const be=breakEvenLoss(v);
  label('breakeven',be===null?'No line has a discount above this cap.':
    'The cap adds net revenue only if capped lines lose less than '+(100*be).toFixed(1)+'% of their units.');
}
function rank(){
  const items=grouped(selection,el('group').value).sort((a,b)=>b.net-a.net);
  const root=el('ranking'),total=aggregate(selection);
  root.replaceChildren();
  for(const v of items){
    const node=document.createElement('div');
    node.className='item';
    node.innerHTML='<div><b></b><span></span></div><i><em></em></i>';
    node.querySelector('b').textContent=v.name;
    node.querySelector('span').textContent=currency(v.net)+' · '+pct(v.net,total.net);
    node.querySelector('em').style.width=pct(v.net,total.net);
    root.append(node);
  }
  label('share',items.length===1?'A single group matches the filters.':items[0].name+' accounts for '+pct(items[0].net,total.net)+' of selected net revenue.');
}
function writeRow(target,title,v){
  const tr=el(target).insertRow();
  for(const text of [title,count(v.units),currency(v.gross),currency(v.discount),currency(v.net),pct(v.discount,v.gross)])tr.insertCell().textContent=text;
}
function render(){
  const opts=Object.fromEntries(dims.map(k=>[k,el(k).value]));
  opts.period=Number(el('period').value);
  selection=filterRows(rows,opts);
  const v=aggregate(selection);
  for(const field of ['net','gross','discount'])label(field,currency(v[field]));
  label('units',count(v.units));
  const monthly=grouped(selection,'month');
  const high=Math.max(...monthly.map(m=>m.gross));
  el('months').replaceChildren();
  el('rows').replaceChildren();
  el('total').replaceChildren();
  const desc=m=>names[m.name-1]+' · '+currency(m.net)+' net, '+currency(m.discount)+' in discounts.';
  for(const m of monthly){
    const node=document.createElement('div');
    node.className='col';
    node.innerHTML='<div><i></i><b></b></div><span></span>';
    node.querySelector('i').style.height=m.discount/high*100+'%';
    node.querySelector('b').style.height=m.net/high*100+'%';
    node.querySelector('span').textContent=names[m.name-1];
    node.tabIndex=0;
    node.setAttribute('aria-label',desc(m));
    node.onpointerenter=node.onfocus=node.onclick=()=>label('reading',desc(m));
    el('months').append(node);
    writeRow('rows',names[m.name-1],m);
  }
  writeRow('total','Total',v);
  label('reading','Highest net revenue in '+desc(monthly.reduce((a,b)=>a.net>b.net?a:b)));
  rank();scenario();
  if(downloadUrl)URL.revokeObjectURL(downloadUrl);
  downloadUrl=URL.createObjectURL(new Blob([[headers,...selection.map(r=>r.line)].join('\r\n')],{type:'text/csv'}));
  el('download').href=downloadUrl;
  el('download').download='sales-selection-2025.csv';
  el('download').hidden=false;
}
async function init(){
  const res=await fetch('data/sales_report.csv');
  if(!res.ok)throw Error('Missing ledger');
  const lines=(await res.text()).trim().split(/\r?\n/);
  headers=lines.shift();
  const keys=headers.split(',');
  // This bundled export has no quoted fields and no free-form text.
  rows=lines.map(line=>{
    const r={line};
    line.split(',').forEach((value,i)=>{const k=keys[i];r[k]=k==='date'||dims.includes(k)?value:Number(value);});
    r.month=Number(r.date.slice(5,7));
    return r;
  });
  for(const k of dims)for(const opt of [...new Set(rows.map(r=>r[k]))].sort())el(k).add(new Option(opt,opt));
  for(const k of ['period',...dims])el(k).onchange=render;
  el('limit').oninput=el('loss').oninput=scenario;
  el('group').onchange=rank;
  el('reset').onclick=()=>{
    for(const id of [...dims,'period','group'])el(id).selectedIndex=0;
    el('limit').value=5;el('loss').value=0;render();
  };
  render();
  el('loading').hidden=true;el('report').hidden=false;
}
init().catch(()=>label('loading','The sales ledger could not load. Open the report over HTTP and refresh the page.'));
