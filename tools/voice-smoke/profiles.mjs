// Perceived age/gender are acting directions, not guarantees about a synthetic voice.
export const SAMPLE_TEXT = "Hello, I've had a cough for a few days.";
export const PROFILES = [
  { id: 'woman-under-50', label: 'Woman — under 50', voice: 'marin', age: 35, delivery: 'feminine' },
  { id: 'woman-50-plus', label: 'Woman — 50 and over', voice: 'shimmer', age: 65, delivery: 'feminine' },
  { id: 'man-under-50', label: 'Man — under 50', voice: 'ash', age: 35, delivery: 'masculine' },
  { id: 'man-50-plus', label: 'Man — 50 and over', voice: 'cedar', age: 65, delivery: 'masculine' },
];
export function profileInstructions(profile) {
  return `This is a short synthetic voice comparison, not a medical consultation. Portray a ${profile.age}-year-old adult with a natural ${profile.delivery}-sounding voice. Use a calm, conversational delivery appropriate to this adult. Avoid exaggerated age effects or stereotypes. Say exactly this sentence and nothing else: ${SAMPLE_TEXT}`;
}
