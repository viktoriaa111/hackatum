import unittest

from pulmonology_ds_creation.pulmonology_context import generate_hard_context


TOPIC_LINES = {
    "complaint": ("I can't seem to shake this cough.", "It's the cough I mainly wanted to ask about."),
    "courses": ("I've been coughing for weeks.", "It was intermittent at first."),
    "triggers": ("Cold air makes it worse.", "It eases when I come back inside."),
    "impacts": ("I stop to cough during calls.", "I can finish the call after a pause."),
    "exposures": ("I've never smoked.", "I worked around wood dust for 18 years."),
    "associated": ("I've had several sinus infections over the years.", "They kept coming back."),
}
DIAGNOSES = ("asthma", "copd", "acute-bronchitis", "cystic-fibrosis", "lung-cancer")
HISTORY = {
    topic: [{"id": f"{topic}-{index}", "answer": answer} for index, answer in enumerate(lines, start=1)]
    for topic, lines in TOPIC_LINES.items()
}


class PulmonologyContextTest(unittest.TestCase):
    def test_every_hard_reply_has_one_distinct_truthful_partner_in_the_same_topic(self):
        for diagnosis in DIAGNOSES:
            context = generate_hard_context(diagnosis, HISTORY, seed=12)
            self.assertEqual(context.keys(), HISTORY.keys())
            for topic, hard_answers in context.items():
                with self.subTest(diagnosis=diagnosis, topic=topic):
                    self.assertEqual(
                        [item["history_answer_id"] for item in hard_answers],
                        [item["id"] for item in HISTORY[topic]],
                    )
                    self.assertGreaterEqual(len(hard_answers), 2)
                    self.assertEqual(len({item["answer"] for item in hard_answers}), len(hard_answers))
                    for item in hard_answers:
                        self.assertEqual(item.keys(), {"answer", "history_answer_id", "follow_up_question"})
                        self.assertTrue(item["answer"].strip())
                        self.assertNotIn(item["answer"], TOPIC_LINES[topic])
                        self.assertTrue(item["follow_up_question"].endswith("?"))

    def test_seed_reproduces_replies_and_varies_each_topic(self):
        first = generate_hard_context("asthma", HISTORY, seed=12)
        self.assertEqual(first, generate_hard_context("asthma", HISTORY, seed=12))
        samples = [generate_hard_context("asthma", HISTORY, seed=seed) for seed in range(50)]
        for topic in HISTORY:
            with self.subTest(topic=topic):
                used = {item["answer"] for context in samples for item in context[topic]}
                self.assertGreaterEqual(len(used), 6)

    def test_disease_specific_sinus_deflection_pairs_with_the_sinus_answer_only(self):
        history = {
            **HISTORY,
            "associated": [
                {"id": "associated-1", "answer": "I get seasonal sneezing and a stuffy nose."},
                {"id": "associated-2", "answer": "I've had several sinus infections over the years."},
            ],
        }
        replies = [generate_hard_context("cystic-fibrosis", history, seed)["associated"] for seed in range(40)]
        leaky_nose_replies = [item for pair in replies for item in pair if "leaky nose" in item["answer"]]
        self.assertTrue(leaky_nose_replies)
        for item in leaky_nose_replies:
            self.assertEqual(item["history_answer_id"], "associated-2")
            self.assertIn("sinus", item["follow_up_question"])

    def test_source_cues_do_not_cross_over_between_answers(self):
        for seed in range(30):
            replies = generate_hard_context("copd", HISTORY, seed)["exposures"]
            self.assertIn("smok", replies[0]["follow_up_question"])
            self.assertIn("work", replies[1]["follow_up_question"])

    def test_downplaying_current_smoking_targets_only_the_current_amount(self):
        history = {
            **HISTORY,
            "exposures": [
                {"id": "exposures-1", "answer": "I smoked about a pack a day for years."},
                {"id": "exposures-2", "answer": "I still get through about a pack a day."},
            ],
        }
        replies = [generate_hard_context("copd", history, seed)["exposures"] for seed in range(40)]
        minimized = [item for pair in replies for item in pair if "here and there" in item["answer"]]
        self.assertTrue(minimized)
        for item in minimized:
            self.assertEqual(item["history_answer_id"], "exposures-2")
            self.assertIn("cigarettes", item["follow_up_question"])


if __name__ == "__main__":
    unittest.main()
