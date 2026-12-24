'use strict';
// Calculations use integer cents throughout. The original CSV stores discounts
// as fractions, while the simulator accepts a whole percentage from 0 to 100.
function aggregate(rows, limit = 100) {
  if (!Number.isInteger(limit) || limit<0 || limit>100) throw RangeError('Invalid cap');
  const totals = {gross:0,discount:0,net:0,units:0,scenario:0,changed:0};
  for (const r of rows) {
    const cap = Math.floor((r.gross_cents*limit+50)/100);
    if (r.gross_cents-r.discount_cents!==r.net_cents) throw Error('Unreconciled sales row');
    totals.gross+=r.gross_cents;
    totals.discount+=r.discount_cents;
    totals.net+=r.net_cents;
    totals.units+=r.units;
    totals.scenario+=r.gross_cents-Math.min(r.discount_cents,cap);
    if(cap<r.discount_cents) totals.changed++;
  }
  return totals;
}
function filterRows(rows,filters) {
  return rows.filter(r=>(!filters.period||Math.ceil(Number(r.date.slice(5,7))/3)===filters.period)
    && ['region','product','channel'].every(k=>!filters[k]||r[k]===filters[k]));
}
function grouped(rows,key) {
  const sets = new Map();
  for(const r of rows) {
    if(!sets.has(r[key]))sets.set(r[key],[]);
    sets.get(r[key]).push(r);
  }
  return [...sets].map(([name,items])=>({name,...aggregate(items)}));
}
if(typeof module!=='undefined')module.exports={aggregate,filterRows,grouped};
