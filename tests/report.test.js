const {test}=require('node:test');
const assert=require('node:assert/strict');
const {readFileSync}=require('node:fs');
const {aggregate,filterRows,grouped}=require('../sales.js');
const sample=[{date:'2025-03-31',region:'Nairobi',units:1,gross_cents:105,discount_cents:21,net_cents:84},
{date:'2025-04-01',region:'Mombasa',units:2,gross_cents:150,discount_cents:3,net_cents:147}];
test('cap rounds half cents up on each line and never raises a smaller discount',()=>{
  assert.equal(aggregate(sample,10).scenario,241);
  assert.equal(aggregate(sample,0).scenario,255);
  assert.equal(aggregate(sample,100).scenario,231);
  assert.throws(()=>aggregate(sample,101));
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
});
