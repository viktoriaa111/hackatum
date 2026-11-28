export type Difficulty = "Easy" | "Hard";
export const rules = [
  {
    "keywords": [
      "spread",
      "radiat",
      "arm",
      "jaw",
      "back",
      "anywhere else"
    ],
    "topic": "spread",
    "easy": "A few times it’s gone into my left arm. It doesn’t happen every time.",
    "hard": "Sometimes I feel something in my arm too, I think."
  },
  {
    "keywords": [
      "rest",
      "stop",
      "reliev",
      "better",
      "ease",
      "last"
    ],
    "topic": "relief",
    "easy": "If I stop and rest, it settles after about five minutes. It hasn’t happened while I’m sitting still.",
    "hard": "I usually stop for a bit. Then it goes away."
  },
  {
    "keywords": [
      "start",
      "when",
      "how long",
      "duration",
      "began",
      "first"
    ],
    "topic": "timing",
    "easy": "I first noticed it around two months ago. It’s been coming back mostly when I’m walking uphill or hurrying.",
    "hard": "Maybe a couple of months? I’m not good with dates."
  },
  {
    "keywords": [
      "medication",
      "medicine",
      "drug",
      "tablet",
      "prescription",
      "take",
      "blood pressure"
    ],
    "topic": "medication",
    "easy": "I take a tablet for my blood pressure—ramipril, I think. I forget it a couple of mornings a week.",
    "hard": "Just some blood pressure pills. I don’t remember the name."
  },
  {
    "keywords": [
      "smok",
      "cigarette",
      "tobacco"
    ],
    "topic": "smoking",
    "easy": "I smoke about a pack a day. I’ve done that for around thirty years. I know, not ideal.",
    "hard": "I smoke. Quite a bit, I suppose."
  },
  {
    "keywords": [
      "history",
      "illness",
      "condition",
      "health",
      "medical",
      "operation",
      "family"
    ],
    "topic": "history",
    "easy": "I’ve had high blood pressure for years. My older brother had a heart problem in his early sixties.",
    "hard": "High blood pressure. That’s about it, I think."
  },
  {
    "keywords": [
      "fever",
      "breath",
      "sweat",
      "nausea",
      "sick",
      "dizzy"
    ],
    "topic": "symptom",
    "easy": "No fever or nausea. I do get a little out of breath walking uphill, but I’m fine once I rest.",
    "hard": "No, nothing like that. I get a bit puffed going uphill."
  },
  {
    "keywords": [
      "feel",
      "describe",
      "what is",
      "symptom",
      "tight",
      "pain",
      "chest"
    ],
    "topic": "symptom",
    "easy": "It’s a tight, heavy feeling in the middle of my chest. It usually starts when I’m walking quickly or carrying groceries.",
    "hard": "It feels sort of tight here. Mostly when I’m doing something."
  }
];
export function reply(question: string, difficulty: Difficulty) {
 const rule = rules.find(rule => rule.keywords.some(word => question.toLowerCase().includes(word)));
 return { text: rule ? (difficulty === "Easy" ? rule.easy : rule.hard) : difficulty === "Easy" ? "I’m not sure. The main thing I’ve noticed is that tight feeling when I’m walking uphill." : "I’m not sure what you mean. It just feels uncomfortable sometimes.", topic: rule?.topic };
}
export function opening(difficulty: Difficulty) { return difficulty === "Easy" ? "Hi, I’m Michael. My chest has been feeling tight when I walk up the hill to my apartment. It’s been happening for a while now." : "Hi. My wife said I should come in. I get this tight feeling sometimes."; }
export function isCorrect(answer: string) { return ["angina", "coronary", "ischemi", "cardiac", "heart"].some(word => answer.toLowerCase().includes(word)); }
