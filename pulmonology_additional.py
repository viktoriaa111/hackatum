"""Adult pulmonology interview histories and corresponding assessment findings."""


ADDITIONAL_SCENARIOS = {
    "acute-bronchitis": {
        "Cough_After_Cold": {
            "age": 24,
            "history": {
                "chief-complaint": "My cold is mostly gone, but the cough is keeping me up.",
                "symptom-history": (
                    "I had a sore throat and a runny nose about a week ago. Those got better, "
                    "but I've had a dry cough for five days. I didn't have a cough before the cold."
                ),
                "triggers": "I cough more when I lie down at night or talk for a long time.",
                "daily-impact": "I've been waking up a few times a night and feel tired in class.",
                "exposure-history": (
                    "My roommate had a cold last week. I've never smoked or vaped."
                ),
                "associated-symptoms": (
                    "My throat is scratchy. I haven't had a fever, trouble breathing, or blood in the cough."
                ),
            },
            "results": {
                "8310-5": 36.8,
                "8867-4": 76,
                "9279-1": 14,
                "59408-5": 99,
                "lung-exam": "Clear breath sounds bilaterally, with no focal crackles or egophony.",
            },
            "diagnosis": ("10509002", "Acute bronchitis"),
        },
        "Household_Respiratory_Illness": {
            "age": 36,
            "history": {
                "chief-complaint": "I've been coughing up mucus for almost two weeks.",
                "symptom-history": (
                    "It started with a stuffy nose 12 days ago. The cough went from dry to wet "
                    "a few days later. I still bring up a little yellow mucus, but each day it's a bit better."
                ),
                "triggers": "I cough hardest first thing in the morning and when I laugh.",
                "daily-impact": "I sometimes mute myself to cough on calls. I'm still doing my usual walks.",
                "exposure-history": (
                    "Both kids had runny noses the week before I got sick. I don't smoke or vape."
                ),
                "associated-symptoms": (
                    "My ribs feel sore after a coughing fit. I haven't had shaking chills, shortness "
                    "of breath, or blood in the mucus."
                ),
            },
            "results": {
                "8310-5": 37.1,
                "8867-4": 84,
                "9279-1": 16,
                "59408-5": 98,
                "lung-exam": "Scattered rhonchi clear after coughing. No focal crackles or egophony.",
            },
            "diagnosis": ("10509002", "Acute bronchitis"),
        },
        "Cough_With_Chest_Soreness": {
            "age": 44,
            "history": {
                "chief-complaint": "I'm coughing so much that my chest feels sore afterward.",
                "symptom-history": (
                    "I started coughing nine days ago after a couple of days of a runny nose and a sore "
                    "throat. The cough comes in bursts. Sometimes I bring up clear mucus."
                ),
                "triggers": "Taking a deep breath in cold air can set off a coughing spell.",
                "daily-impact": "I skipped choir practice because my cough kept interrupting the songs.",
                "exposure-history": "A coworker had a cough recently. I don't smoke or work around fumes.",
                "associated-symptoms": (
                    "The soreness goes away between coughing fits. I can walk at my usual pace, "
                    "and I haven't had a fever or coughed up any blood."
                ),
            },
            "results": {
                "8310-5": 37.3,
                "8867-4": 88,
                "9279-1": 17,
                "59408-5": 97,
                "lung-exam": "Equal air entry on both sides, with no focal crackles or increased fremitus.",
            },
            "diagnosis": ("10509002", "Acute bronchitis"),
        },
    },
    "cystic-fibrosis": {
        "Childhood_Cough_And_Poor_Weight_Gain": {
            "age": 19,
            "history": {
                "chief-complaint": "I cough up thick mucus every day, and I can't seem to put on weight.",
                "symptom-history": (
                    "I've had this morning cough for as long as I can remember. I had several chest infections "
                    "growing up. The cough would get better after antibiotics, but it never went away."
                ),
                "triggers": "The mucus is hardest to clear when I wake up or when I've had a cold.",
                "daily-impact": "I get tired toward the end of soccer practice and have to sit out some drills.",
                "exposure-history": "I've never smoked or vaped, and nobody smokes at home.",
                "associated-symptoms": (
                    "I've always been thin even though I eat well. My stools are often greasy and hard to flush."
                ),
            },
            "results": {"2077-6": 92},
            "diagnosis": ("190905008", "Cystic fibrosis"),
        },
        "Recurrent_Sinus_And_Chest_Infections": {
            "age": 32,
            "history": {
                "chief-complaint": "My sinuses are always blocked, and I keep getting chest infections.",
                "symptom-history": (
                    "I've had sinus infections since primary school and had nasal polyps removed in my "
                    "twenties. I've had three chest infections in the last two years. Even between "
                    "infections I cough up mucus most mornings."
                ),
                "triggers": "After a cold, my nose stays blocked and I cough more for weeks.",
                "daily-impact": "I miss work when the cough flares up. My sense of smell comes and goes.",
                "exposure-history": "I've never smoked. I work in an office without dust or fumes.",
                "associated-symptoms": (
                    "My older sister also had frequent chest infections growing up. After a long run, "
                    "I sometimes see white salt marks on my shirt and my sweat tastes very salty."
                ),
            },
            "results": {"2077-6": 74},
            "diagnosis": ("190905008", "Cystic fibrosis"),
        },
        "Recurrent_Pneumonia_And_Pancreatitis": {
            "age": 41,
            "history": {
                "chief-complaint": "I've had pneumonia twice in two years, and the cough never clears completely.",
                "symptom-history": (
                    "I used to get a lot of sinus infections in my teens. Over the past five years I've "
                    "started bringing up thick mucus most mornings, even when I feel well otherwise."
                ),
                "triggers": "Colds bring on more mucus and leave me coughing for weeks.",
                "daily-impact": "I start my morning earlier so I have time to clear the mucus before work.",
                "exposure-history": (
                    "I've never smoked or vaped. I haven't worked around dust or chemical fumes."
                ),
                "associated-symptoms": (
                    "I've been to the hospital twice for pancreatitis. They told me there were no gallstones "
                    "and they never found a clear cause."
                ),
            },
            "results": {"2077-6": 68},
            "diagnosis": ("190905008", "Cystic fibrosis"),
        },
    },
    "lung-cancer": {
        "Progressive_Cough_And_Weight_Loss": {
            "age": 60,
            "history": {
                "chief-complaint": "My cough has been getting worse, and lately there has been blood in the mucus.",
                "symptom-history": (
                    "For about ten weeks I've had a cough that's different from my old morning cough. "
                    "It's there all day now. This week I saw red streaks in the mucus three times."
                ),
                "triggers": "The cough can start even when I'm sitting still. Stairs leave me more winded now.",
                "daily-impact": "I have to stop halfway up the stairs and have cut my usual walks short.",
                "exposure-history": "I smoked about a pack a day for 35 years and quit four years ago.",
                "associated-symptoms": (
                    "I've lost about six kilos in three months without trying. My appetite is down, "
                    "and I haven't had a fever."
                ),
            },
            "results": {
                "chest-ct": (
                    "A 3.6 cm right upper lobe mass narrows the right upper lobe bronchus. "
                    "The right hilar lymph nodes are enlarged."
                ),
                "lung-pathology": (
                    "Bronchoscopic biopsy of the right upper lobe mass shows invasive squamous cell carcinoma."
                ),
            },
            "diagnosis": ("254637007", "Non-small cell lung cancer"),
        },
        "Incidental_Lung_Nodule": {
            "age": 54,
            "history": {
                "chief-complaint": "They saw a spot on my lung when they scanned me after a bike crash.",
                "symptom-history": (
                    "I fell off my bike and went to the emergency department with sore ribs. The doctor "
                    "said there was a spot on the scan and asked me to have it checked. I haven't had a "
                    "persistent cough or shortness of breath."
                ),
                "triggers": "My ribs hurt when I twist since the fall. Before that I had no chest symptoms.",
                "daily-impact": "I'm back to my regular activities now that my ribs feel better.",
                "exposure-history": "I've never smoked or vaped. I've spent most of my career teaching.",
                "associated-symptoms": "I haven't noticed blood in my mucus, a change in appetite, or weight loss.",
            },
            "results": {
                "chest-ct": (
                    "A 2.0 cm spiculated solid nodule is present in the peripheral left upper lobe. "
                    "No enlarged hilar or mediastinal lymph nodes are seen."
                ),
                "lung-pathology": (
                    "CT-guided core biopsy of the left upper lobe nodule shows invasive pulmonary adenocarcinoma."
                ),
            },
            "diagnosis": ("254637007", "Non-small cell lung cancer"),
        },
        "Rapidly_Progressive_Breathlessness": {
            "age": 62,
            "history": {
                "chief-complaint": "My breathing has gotten worse fast, and my voice has gone hoarse.",
                "symptom-history": (
                    "A dry cough started five weeks ago. At first I just got winded carrying groceries. "
                    "Now I have to stop for breath walking from the parking lot to the store. "
                    "My voice has sounded rough for the last two weeks."
                ),
                "triggers": "Walking fast or carrying anything makes the breathlessness worse.",
                "daily-impact": "I ask my partner to do the shopping because even short walks wear me out.",
                "exposure-history": "I still smoke a pack a day and have smoked for about 40 years.",
                "associated-symptoms": "I've been eating less and lost four kilos since this started. No fever.",
            },
            "results": {
                "chest-ct": (
                    "A 5.1 cm left hilar mass narrows the left main bronchus. There are bulky "
                    "left paratracheal and subcarinal lymph nodes."
                ),
                "lung-pathology": (
                    "Bronchoscopic biopsy of the left hilar mass shows small cell carcinoma "
                    "with nuclear molding and frequent mitoses."
                ),
            },
            "diagnosis": ("254632001", "Small cell carcinoma of lung"),
        },
    },
}
