"""Patient interview answers for acute bronchitis."""

from .common import (
    CALLS,
    COLD_AIR_COUGH,
    Exposure,
    FORMER_LIGHT_SMOKER,
    LYING_DOWN_COUGH,
    NEVER_SMOKED,
    PERSISTENT_COUGH,
    PHLEGM,
    Presentation,
    SLEEP_COUGH,
    TALKING_COUGH,
)

HOUSEHOLD_COLD = Exposure(
    "Someone I live with had a runny nose and a cough the week before I got sick. I don't smoke."
)
WORKPLACE_COLD = Exposure(
    "A coworker I sit beside was coughing for a few days before I fell ill. I don't smoke."
)


PRESENTATIONS = (
    Presentation(
        complaint=(SLEEP_COUGH, "The coughing has been waking me at night since I got sick."),
        courses=(
            "I started coughing 4 days ago, just as a runny nose and sore throat were clearing. "
            "It's a dry cough that has woken me on several nights. I wasn't coughing before I got sick.",
            "I've been coughing for 8 days. I was stuffy and achy at first, but now the "
            "dry cough is the main thing bothering me. It's quieter during the day than when I try to sleep.",
            "A scratchy throat started about a week and a half ago, and I started coughing a few days later. "
            "The throat feels better, but the dry coughing fits still wake me up and take a few minutes to pass.",
            "I started with a runny nose about 2 weeks ago and developed a cough soon afterward. "
            "I'm starting to have longer stretches without coughing during the day, but I'm still waking up at night.",
            "The cough showed up about 10 days ago, a few days after I started feeling stuffy. "
            "It comes in dry bursts and is bad enough to wake me. In between fits I breathe comfortably.",
            "I didn't have a cough until I got a sore throat late last week. "
            "What started as a few dry coughs is now a string of coughs that wakes me and leaves my throat raw for a while.",
            "For 13 days I've had this dry cough. It started after my nose began to run, but the nose "
            "symptoms have mostly settled and the cough still interrupts my sleep.",
            "My throat started getting scratchy about a week ago and I began coughing the next day. "
            "The cough now comes in dry bursts at night, even though swallowing is much more "
            "comfortable.",
        ),
        triggers=(
            LYING_DOWN_COUGH,
            COLD_AIR_COUGH,
            TALKING_COUGH,
            "The dry air in my room seems to set it off when the heat is running. "
            "A few sips of water can quiet the tickle for a little while.",
            "A burst of laughter can turn into a coughing fit. It usually passes after I stop "
            "talking and take a minute to breathe quietly.",
            "I sometimes wake with a dry throat and start coughing as I sit up. "
            "A drink of water eases the raw feeling for a while.",
            "Smoke in the air sets off the tickle in my throat more quickly since I've been sick. "
            "The coughing settles once I've stepped away for a bit.",
            "If I take a sudden deep breath when my throat feels tickly, I can start coughing. A few "
            "quieter breaths help the urge pass without starting another fit.",
            "Stepping from a warm room into a cool hallway can start the cough since I got sick. My "
            "throat still feels scratchy for a few moments after I go back inside.",
        ),
        impacts=(
            "I wake up several times at night and feel worn out the next day. "
            "I've put off some early errands so I can get a bit more sleep.",
            "The coughing keeps me up, so I take a nap if I can. I still get my usual jobs done, "
            "but I need more breaks than I did before I got sick.",
            "I've been sleeping in another room so the cough won't wake anyone else. "
            "I sometimes sit there for a few minutes before I can lie down again.",
            "I keep water right next to the bed now. After a fit I take a few sips and wait "
            "for the tickle to pass before I try to fall asleep.",
            "I went to bed earlier hoping to make up for the sleep I've lost. After a bad night "
            "I still find it harder to pay attention the next morning.",
            "I skipped my early exercise one morning because I'd barely slept. "
            "I felt up to taking a short walk later once I had rested.",
            "I leave extra time to get ready after a rough night because I'm moving more slowly. "
            "By the afternoon I usually have more energy.",
            "I set aside a little more time for breakfast after being up coughing. On the worst "
            "mornings I need a quiet start before I feel ready to get going.",
            "I've had to pause a book or a show at bedtime to wait out the cough. By the time I feel "
            "ready to lie down again, it's later than I planned.",
        ),
        exposures=(NEVER_SMOKED, HOUSEHOLD_COLD, WORKPLACE_COLD),
        associated=(
            "My throat feels raw after a coughing fit. The soreness eases when I go a while without "
            "coughing.",
            "I had some mild aches at the start, but they have gone away. The aches faded before the "
            "cough started letting up.",
            "I'm still a little congested. When I walk around during the day, I can still breathe "
            "comfortably.",
        ),
    ),
    Presentation(
        complaint=(PHLEGM, "It's the cough with mucus that's bothering me most right now."),
        courses=(
            "About 9 days ago I came down with a runny nose. A dry cough followed, and "
            "now I'm bringing up a little mucus during the day. The runny nose has mostly stopped.",
            "I started coughing about 15 days ago. It became a wet cough after the first "
            "few days, but I'm bringing up less mucus now than I did last week. "
            "There are stretches when I can go for a while without coughing.",
            "I was fine until about 6 days ago, when my nose got blocked and I started coughing. "
            "Over the last couple of days the cough has sounded wetter, with a little mucus each time.",
            "It started with a scratchy throat and stuffy nose about 12 days ago. "
            "The throat has settled, but the cough still brings up mucus. My chest feels clearer for a while afterward.",
            "I started coughing nearly 3 weeks ago, a few days into a cold. "
            "At its worst I brought up mucus throughout the day. Now it comes up in smaller amounts and less often.",
            "I came down with what felt like a cold about 11 days ago. The first few days I mostly "
            "had a dry tickle, and now I can feel the mucus loosen after a few coughs.",
            "For about 2 weeks I've had a cough that now brings up a little mucus. It used to "
            "interrupt me throughout the day, but lately I can go longer before I need to clear my "
            "chest again.",
            "I first felt poorly 10 days ago, with a stuffy nose and a sore throat. A few days later "
            "the cough began bringing up mucus, and that's the part I'm still noticing now.",
        ),
        triggers=(
            TALKING_COUGH,
            COLD_AIR_COUGH,
            "The cough is most noticeable when I get up in the morning. It takes a few coughs "
            "to clear the mucus, and then I can get on with breakfast.",
            "Taking a big breath suddenly can start a fit, especially when my chest feels full of mucus. "
            "Once I clear it, breathing feels more comfortable for a while.",
            "Dry heated air makes me cough more since I got sick. It eases if I go "
            "somewhere cooler and give the tickle a few minutes to settle.",
            "I can start coughing when I laugh hard. I usually stop for a moment to clear "
            "the mucus before I can talk again.",
            "I notice it after I've been still for a while and start moving around again. "
            "The first few coughs bring up the most mucus.",
            "Taking several quick steps just after getting up can bring on a round of coughing. Once "
            "I've shifted a little mucus, I can go back to what I was doing.",
            "When I try to talk right after a cough that hasn't cleared my chest, I can set it going "
            "again. A brief pause to clear the mucus makes it easier to finish what I was saying.",
        ),
        impacts=(
            CALLS,
            "I cut a visit short because I kept having to step away to cough. "
            "I felt well enough to be out, but I couldn't keep up a conversation.",
            "I skipped my usual exercise class while the cough was at its worst. "
            "I've been doing shorter walks instead, where I can pause if I need to cough.",
            "I keep tissues handy when I go out because I don't know when I'll need to clear my chest. "
            "I still run errands, but I take a moment outside if the cough starts.",
            "I keep a drink with me when I'm talking with someone. "
            "If I start coughing, I stop and clear my chest before I can pick up where I left off.",
            "Breakfast takes longer because I have to pause to clear my chest. "
            "Once the mucus has loosened, I can usually finish my meal in one go.",
            "I've been taking breaks while making dinner if a fit comes on. "
            "It's usually only a few minutes before I can get back to the kitchen.",
            "I pause to clear my chest before I start a long conversation. Since I've been sick I "
            "plan those calls for when I have a minute to settle first.",
            "I've taken a short break between chores when the coughing starts. As soon as I've "
            "cleared the mucus, I'm usually able to finish the job.",
        ),
        exposures=(HOUSEHOLD_COLD, WORKPLACE_COLD, FORMER_LIGHT_SMOKER),
        associated=(
            "The mucus is pale yellow. I haven't seen any blood in it.",
            "My chest feels a little sore right after a hard round of coughing. The soreness usually "
            "goes away within a minute or two.",
            "My nose is still a little stuffy. I haven't had shaking chills with this illness.",
        ),
    ),
    Presentation(
        complaint=(
            PERSISTENT_COUGH,
            "I came in because the cough has hung around since I fell ill.",
        ),
        courses=(
            "I started coughing 6 days ago after a scratchy throat. It comes in bursts, "
            "and my chest feels sore for a bit after a hard fit. Between bursts I feel much more like myself.",
            "I started coughing 12 days ago after a few days of congestion. The cough "
            "comes and goes now. My ribs are sore only when I cough hard, and the soreness passes soon afterward.",
            "The cough started about 8 days ago while I was getting over a runny nose. "
            "It can be quiet for part of the day, then I get a few coughs in a row and my throat feels scratched up afterward.",
            "I've been coughing for about 17 days. I was stuffy when it began and felt more tired at first. "
            "The fits are shorter now, though they can still catch me by surprise.",
            "I was feeling fine a week and a half ago, then came down with a cold. "
            "Most of it is over, but the cough comes back several times a day and can take a few minutes to settle.",
            "I started coughing about 5 days ago as my nose began to clear. "
            "The bursts are more noticeable now than on the first day, but I can breathe comfortably between them.",
            "I've had this cough for 11 days since a stuffy nose started. The nose symptoms hardly "
            "bother me now, but I still get bursts that leave my throat sore for a while.",
            "I began coughing about 2 weeks ago, a couple of days after I first felt achy. The aches "
            "are better and the coughing fits are shorter, but they still break in on what I'm doing.",
        ),
        triggers=(
            TALKING_COUGH,
            COLD_AIR_COUGH,
            "Laughing often starts another fit of coughing. I have to stop for a minute and let "
            "the tickle pass before I can speak again.",
            "It can start again when I talk in a loud room and have to raise my voice. "
            "Quieting down for a minute usually gives me a break from it.",
            "Dry air seems to make my throat tickle, and then I start coughing. "
            "Taking a drink helps calm it down briefly.",
            "I notice it when someone uses a strong spray nearby. The next few breaths make "
            "me want to cough, and I feel better once I'm away from the smell.",
            "After a brisk stretch of walking I sometimes get a tickle and stop to cough. "
            "Once the fit passes I can walk comfortably again.",
            "Once my throat starts to tickle, taking a big breath can turn it into a coughing fit. If "
            "I pause and breathe quietly, I can usually get through it more easily.",
            "If I try to speak again as soon as the cough stops, it sometimes starts right back up. "
            "Giving myself a minute to let the tickle fade helps.",
        ),
        impacts=(
            "I skipped choir practice because I couldn't sing without coughing. "
            "I'd get through a few lines and then need a minute to let the tickle pass.",
            CALLS,
            "I still take my usual walks, but I keep them short on days the cough is bad. "
            "I take a drink with me and pause if a fit starts.",
            "I left a gathering early because I kept having to stop in the middle of what I was saying. "
            "I could usually talk again after a minute or two.",
            "I keep a cup of water close when I'm doing things around the house. If a burst starts, "
            "I stop for a sip and wait until I can get back to what I was doing.",
            "I've had to step out of quiet rooms a few times this week. Once the fit passes, "
            "I usually feel okay going back in.",
            "I've spread my errands out this week because I keep having to stop to cough. "
            "I'm still able to do them, but it's easier if I'm not trying to rush.",
            "I've been giving myself an extra minute before answering calls. When a cough interrupts "
            "me, it helps to have time to pause and start over.",
            "I had to pause halfway through a short errand when I couldn't stop coughing. Once it "
            "eased I was able to finish the rest at my usual pace.",
        ),
        exposures=(NEVER_SMOKED, WORKPLACE_COLD, FORMER_LIGHT_SMOKER),
        associated=(
            "I occasionally bring up a little clear mucus. Most coughing spells don't bring up much "
            "at all.",
            "I feel comfortable taking a deep breath between fits. The brief irritation is mainly "
            "while I'm coughing.",
            "I felt mildly achy at the start. I haven't had a fever or seen blood when I cough.",
        ),
    ),
)
