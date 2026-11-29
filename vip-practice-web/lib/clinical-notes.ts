/** Only structured results already received in this interview may enter the notes. */
const vitalTests = new Set(['temperature', 'heart_rate', 'respiratory_rate', 'oxygen_saturation', 'blood_pressure', 'systolic_blood_pressure', 'diastolic_blood_pressure']);
type NoteMessage = { speaker: string; test?: string; label?: string; text: string };
type NoteResult = { test: string; label: string; text: string };

/** Every test result received in this interview, latest value per test. Refused requests ('unavailable') are left out. */
export function collectedResults(messages: readonly NoteMessage[]): NoteResult[] {
 const latest = new Map<string, NoteResult>();
 for (const message of messages) {
  if (message.speaker === 'result' && message.test && message.test !== 'unavailable') {
   latest.set(message.test, {test: message.test, label: message.label ?? message.test, text: message.text});
  }
 }
 return [...latest.values()];
}

export function collectedVitals(messages: readonly NoteMessage[]) {
 return collectedResults(messages).filter(result => vitalTests.has(result.test));
}

/** Every other requested result (spirometry, sweat chloride, chest CT, …), latest value per test. */
export function collectedTestResults(messages: readonly NoteMessage[]) {
 return collectedResults(messages).filter(result => !vitalTests.has(result.test));
}
