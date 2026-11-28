import unittest

from pulmonology_ds_creation.pulmonology_context import (
    HARD_CONTEXT_FIELDS,
    clarification_for,
    generate_hard_context,
)


HISTORY = {
    "symptom-history": "I've been coughing for weeks. It was intermittent at first.",
    "triggers": "Cold air makes it worse. It eases when I come back inside.",
    "daily-impact": "I stop to cough during calls. I can finish the call after a pause.",
    "exposure-history": "I've never smoked. I worked around wood dust for 18 years.",
    "associated-symptoms": "I've had several sinus infections over the years. They kept coming back.",
}
TOPICS = tuple(HISTORY)


class PulmonologyContextTest(unittest.TestCase):
    def test_four_distinct_answers_per_history_topic(self):
        context = generate_hard_context(HISTORY, 12)
        self.assertEqual(
            context.keys(),
            {f"hard-context-{topic}-{number}" for topic in TOPICS for number in range(1, 5)},
        )
        self.assertEqual(context.keys(), HARD_CONTEXT_FIELDS.keys())
        self.assertEqual(len(set(context.values())), 20)
        for topic in TOPICS:
            for number in range(1, 5):
                code = f"hard-context-{topic}-{number}"
                with self.subTest(code=code):
                    field_topic, label = HARD_CONTEXT_FIELDS[code]
                    self.assertEqual(field_topic, topic)
                    self.assertTrue(label.strip())
                    clarification = clarification_for(topic, context[code], HISTORY[topic])
                    self.assertTrue(clarification["question"].endswith("?"))
                    self.assertTrue(clarification["answer"])
                    self.assertIn(clarification["answer"], HISTORY[topic])
                    self.assertNotIn(context[code], HISTORY[topic])

    def test_seed_reproduces_answers_and_varies_each_topic(self):
        first = generate_hard_context(HISTORY, 12)
        self.assertEqual(first, generate_hard_context(HISTORY, 12))
        samples = [generate_hard_context(HISTORY, seed) for seed in range(50)]
        for topic in TOPICS:
            with self.subTest(topic=topic):
                values = {
                    value
                    for context in samples
                    for code, value in context.items()
                    if HARD_CONTEXT_FIELDS[code][0] == topic
                }
                self.assertGreaterEqual(len(values), 12)

    def test_sinus_deflection_requires_matching_honest_answer(self):
        context = generate_hard_context(HISTORY, 12)
        topic = "associated-symptoms"
        replies = [reply for code, reply in context.items() if HARD_CONTEXT_FIELDS[code][0] == topic]
        reply = next(reply for reply in replies if "nose" in reply)
        clarification = clarification_for(topic, reply, HISTORY[topic])
        self.assertIn("sinuses", clarification["question"])
        self.assertEqual(clarification["answer"], "I've had several sinus infections over the years.")
        with self.assertRaisesRegex(ValueError, "does not match"):
            clarification_for(topic, reply, "I have a bit of a sore throat. It came on with the cough.")

    def test_leaky_nose_guess_requires_a_runny_nose_or_sinus_infection(self):
        topic = "associated-symptoms"
        deflection = "I remember putting it down to a leaky nose. I'm probably mixing the details up."
        current = "I get seasonal sneezing and a stuffy nose. My eyes can itch on those days too."
        with self.assertRaisesRegex(ValueError, "does not match"):
            clarification_for(topic, deflection, current)
        clarification = clarification_for(topic, deflection, HISTORY[topic])
        self.assertEqual(clarification["answer"], "I've had several sinus infections over the years.")


if __name__ == "__main__":
    unittest.main()
