import {test, expect} from '@playwright/test';
import {chaseWinChance, mergeChat, nextPredictionOver, projectedScore, sequenceDisposition} from '../match-utils';

test('prediction window closes on the first attempted delivery including an extra',()=>{
  expect(nextPredictionOver(null)).toBe(1);
  expect(nextPredictionOver({legal_balls:0,over_started:false})).toBe(1);
  expect(nextPredictionOver({legal_balls:0,over_started:true})).toBe(2);
  expect(nextPredictionOver({legal_balls:6,over_started:false})).toBe(2);
  expect(nextPredictionOver({legal_balls:119,over_started:true})).toBe(21);
});

test('sequence acceptance rejects duplicate and missing deliveries',()=>{
  expect(sequenceDisposition(42,42)).toBe('duplicate');
  expect(sequenceDisposition(42,41)).toBe('duplicate');
  expect(sequenceDisposition(42,43)).toBe('next');
  expect(sequenceDisposition(42,44)).toBe('gap');
});

test('chat history merges out-of-order updates, deduplicates and remains bounded',()=>{
  expect(mergeChat([{id:2},{id:4}],[{id:1},{id:2},{id:3}]).map(x=>x.id)).toEqual([1,2,3,4]);
  expect(mergeChat([],Array.from({length:120},(_,i)=>({id:i+1}))).map(x=>x.id)).toEqual(Array.from({length:100},(_,i)=>i+21));
});

test('win estimate is decided at the extremes and moves with the chase',()=>{
  const base={target:160,runs:80,wickets:2,legal_balls:60};
  expect(chaseWinChance({...base,target:null})).toBeNull();
  expect(chaseWinChance({...base,runs:160})).toBe(100);
  expect(chaseWinChance({...base,wickets:10})).toBe(0);
  expect(chaseWinChance({...base,runs:110})!).toBeGreaterThan(chaseWinChance(base)!);
  expect(chaseWinChance({...base,wickets:8})!).toBeLessThan(chaseWinChance(base)!);
  expect(projectedScore({...base,target:null})).toBe(Math.round(80+60*1.46));
});
