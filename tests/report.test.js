const {test}=require('node:test');
const assert=require('node:assert/strict');
const {readFileSync}=require('node:fs');
const {aggregate,breakEvenLoss,filterRows,grouped}=require('../sales.js');
const sample=[{date:'2025-03-31',region:'Nairobi',units:1,gross_cents:105,discount_cents:21,net_cents:84},
{date:'2025-04-01',region:'Mombasa',units:2,gross_cents:150,discount_cents:3,net_cents:147}];
test('cap rounds half cents up on each line and never raises a smaller discount',()=>{
  assert.equal(aggregate(sample,10).scenario,241);
  assert.equal(aggregate(sample,0).scenario,255);
  assert.equal(aggregate(sample,100).scenario,231);
  assert.throws(()=>aggregate(sample,101));
});
test('units lost on capped lines lower the scenario, and the break-even loss marks the crossover',()=>{
  assert.equal(aggregate(sample,10,0).scenario,241);
  assert.equal(aggregate(sample,10,10).scenario,232);
  assert.equal(aggregate(sample,10,11).scenario,231);
  assert.equal(aggregate(sample,10,12).scenario,230);
  assert.ok(Math.abs(breakEvenLoss(aggregate(sample,10))-(1-84/94))<1e-12);
  assert.equal(breakEvenLoss(aggregate(sample,100)),null);
  assert.throws(()=>aggregate(sample,10,101));
  assert.throws(()=>aggregate(sample,10,1.5));
});
test('quarter boundaries and region changes select the right lines',()=>{
  assert.deepEqual(filterRows(sample,{period:2}),[sample[1]]);
  assert.deepEqual(filterRows(sample,{region:'Nairobi',period:1}),[sample[0]]);
});
test('the shipped ledger reconciles across dimensions',()=>{
  const [header,...lines]=readFileSync('data/sales_report.csv','utf8').trim().split(/\r?\n/);
  const keys=header.split(',');
  const data=lines.map(l=>Object.fromEntries(l.split(',').map((v,i)=>[keys[i],i<4?v:Number(v)])));
  assert.equal(data.length,8760);
  const total=aggregate(data,5);
  assert.ok(total.gross>=total.scenario&&total.scenario>=total.net&&total.net>0);
  for(const k of ['product','region','channel'])assert.equal(grouped(data,k).reduce((s,v)=>s+v.net,0),total.net);
  // the default ceiling of 5% caps exactly the 84 lines of the November promotion
  assert.equal(total.changed,84);
  assert.ok(data.filter(r=>Math.floor((r.gross_cents*5+50)/100)<r.discount_cents).every(r=>r.discount_pct===0.125));
  const loss=breakEvenLoss(total);
  assert.ok(loss>0&&loss<0.2);
  assert.ok(aggregate(data,5,Math.floor(100*loss)).scenario>=total.net&&aggregate(data,5,Math.ceil(100*loss)).scenario<=total.net);
});
