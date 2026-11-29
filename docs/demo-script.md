# Live demo with Anna

Start the web app with `OPENAI_API_KEY` set on the server. The demo uses a built-in simulated patient and runs without a generated cohort. Set `VIP_VOICE=off` if you want to present with text only. [Web app setup](../vip-practice-web/README.md)

## Interview

Click **Demo** below **Profile**, leave **Easy** selected, and click **Start examination**. Let Anna, 34, describe the wheeze, breathlessness, and nighttime cough in her opening. Ask the questions in order and use her replies to bridge to the next one.

| Ask Anna | Listen for |
| --- | --- |
| “When did this start?” | About four months ago, after a bad cold. |
| “Does it come and go? How do you feel between episodes?” | She feels completely normal between episodes. |
| “You mentioned coughing at night. How often does it wake you?” | About twice a week, usually early in the morning. |
| “What makes it worse?” | Cold air, running, and visits to her sister, who has a cat. |
| “Have you ever smoked?” | She has never smoked. |
| “Did you have eczema growing up? Does anyone in your family have hay fever?” | She had childhood eczema and her mother has hay fever. |
| “Do you take any regular medication? Has anything helped?” | She takes no regular medication. A friend’s inhaler helped quickly. |

For one more question, ask “Any fever, weight loss, or phlegm?” Anna reports none. If you want to show the limits of the case record, ask about drug allergies, which the fixture leaves unknown. To show **Hard**, start a separate demo and follow “How has the cough been?” with “How often does it wake you at night?”

## Test and visit note

Click **Request medical test**, choose **Spirometry**, and click **Request selected test**. Point to the result in the transcript, then open **Clinical notes** to show the same finding. You can record a short observation in **My notes** and retrieve it when you write the visit note.

Click **Assess patient**. Use these entries and adjust them to match what came up in your interview. **Findings** already contains the result you requested.

| Field | Sample entry |
| --- | --- |
| History | Four months of intermittent wheeze, breathlessness, and nighttime cough after a cold. Symptoms occur with cold air, running, and at her sister’s home. She feels well between episodes, has never smoked, and had childhood eczema. Her mother has hay fever. |
| Working diagnosis | Asthma. Select **Suspected**. |
| Assessment | Episodic symptoms, nighttime cough, and symptom-free intervals support asthma. FEV₁ rose 15% (0.32 L) after bronchodilator. |
| Plan | Review the spirometry with the supervising clinician and agree on management and follow-up. |

## Reveal and close

Click **Submit visit note**. The answer key is **Asthma**, supported by the symptom pattern and the recorded bronchodilator response. Show **Expected diagnosis**, **Tests reviewed**, and a point from the feedback. Click the **Past cases** link below **Back to medical fields** to show how the student can review the interview and practice the same patient again.

Close with “The same workflow applies to other cases. Take the history, request a test, document your reasoning, and use the feedback to prepare for your next interview.”
