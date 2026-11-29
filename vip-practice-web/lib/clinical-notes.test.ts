import test from 'node:test';
import assert from 'node:assert/strict';
import { collectedResults, collectedVitals } from './clinical-notes.ts';
test('notes include only received vital results, not questions, dialogue or other tests', () => {
 assert.deepEqual(collectedVitals([
  {speaker:'student',test:'temperature',text:'Temperature?'},
  {speaker:'patient',text:'My temperature is 37'},
  {speaker:'result',test:'spirometry',label:'Spirometry',text:'Recorded'},
  {speaker:'result',test:'unavailable',label:'Pulse',text:'Unavailable'},
  {speaker:'result',test:'temperature',label:'Temperature',text:'37 °C'},
 ]), [{test:'temperature',label:'Temperature',text:'37 °C'}]);
});
test('repeated vitals replace their earlier value and a new transcript starts empty', () => {
 assert.deepEqual(collectedVitals([
  {speaker:'result',test:'heart_rate',label:'Pulse',text:'80 bpm'},
  {speaker:'result',test:'heart_rate',label:'Pulse',text:'82 bpm'},
 ]), [{test:'heart_rate',label:'Pulse',text:'82 bpm'}]);
 assert.deepEqual(collectedVitals([]), []);
});
test('findings list every received result once, newest value, without refused requests or dialogue', () => {
 assert.deepEqual(collectedResults([
  {speaker:'student',test:'spirometry',text:'Can we do spirometry?'},
  {speaker:'result',test:'spirometry',label:'Spirometry',text:'FEV1/FVC 0.62'},
  {speaker:'result',test:'unavailable',label:'CT scan',text:'This test isn’t available in this exercise.'},
  {speaker:'result',test:'temperature',label:'Temperature',text:'37 °C'},
  {speaker:'result',test:'spirometry',label:'Spirometry',text:'FEV1/FVC 0.65'},
 ]), [
  {test:'spirometry',label:'Spirometry',text:'FEV1/FVC 0.65'},
  {test:'temperature',label:'Temperature',text:'37 °C'},
 ]);
});
