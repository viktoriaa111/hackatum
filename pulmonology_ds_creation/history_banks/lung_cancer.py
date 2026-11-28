"""Patient interview answers for lung cancer."""

from .common import (
    CALLS,
    CURRENT_SMOKER,
    DIESEL,
    EXERTIONAL_BREATHLESSNESS,
    Exposure,
    FORMER_SMOKER,
    NEVER_SMOKED,
    PERSISTENT_COUGH,
    PHLEGM,
    Presentation,
    SECONDHAND_SMOKE,
    SLOWER_WALKS,
    STAIR_BREATHLESSNESS,
    TALKING_COUGH,
)

NO_PATTERN = (
    "I haven't found anything in particular that sets it off. I can be sitting quietly "
    "and start coughing out of the blue."
)
DEMOLITION = Exposure(
    "I don't smoke. I did demolition work for 20 years, including in buildings with asbestos.",
    minimum_age=38,
)


PRESENTATIONS = (
    Presentation(
        complaint=(PERSISTENT_COUGH, "I came in because the cough still hasn't cleared."),
        courses=(
            "I developed a mostly dry cough 7 weeks ago. I thought it would pass, but "
            "now I'm coughing every day and sometimes wake up from it. Once a fit passes "
            "I can go a while without coughing, then it comes back.",
            "I've had a dry cough for 4 months. At first it came and went, but over "
            "the past month it has become more frequent and harder to ignore. Now I notice it "
            "on quiet days at home as well as when I'm out.",
            "About 10 weeks ago I started getting a dry cough a few times a day. "
            "I used to go most of the morning without thinking about it, but lately I have fits throughout the day.",
            "It started around 3 months ago as an occasional tickle. "
            "The cough has got more regular in the last few weeks. It can go quiet for part of a day and then come back in bursts.",
            "I've been coughing for about 6 weeks. It felt like something that would clear "
            "in a few days, but I haven't had a full day without it lately. Most times nothing much comes up.",
            "The cough has been there for about 5 months. It used to bother me mainly early "
            "in the day, but now I notice it at different times and it takes longer for a fit to settle.",
            "I started coughing about 11 weeks ago and in the beginning it was easy to put out of my "
            "mind. Now it interrupts me most days and I've started noticing it even when I'm resting "
            "at home.",
            "For roughly 3 months I've had a cough that usually doesn't bring much up. In the last "
            "few weeks I've started getting several spells a day, where before I could go most of the "
            "day without one.",
        ),
        triggers=(
            NO_PATTERN,
            TALKING_COUGH,
            "The cough feels harsher if I breathe cold air. It can settle when I come back inside, "
            "but I still get fits hours later when I'm warm.",
            "A long laugh sometimes sets it off. The fit ends when I've had a chance to catch "
            "my breath, though the cough can come back on its own later.",
            "Breathing in deeply can sometimes set it off. I take a few quieter breaths, "
            "which usually help the fit pass for a while.",
            "I notice the cough more when the air is smoky. Getting away from the smoke eases "
            "the fit, but I've still been coughing at other times.",
            "Some days it starts soon after I wake up and other days I don't notice it until later. "
            "Changing what I do in the morning hasn't made much difference.",
            "I can get through a short conversation some days, but reading out loud for a while "
            "brings on a fit. It can still start later even if I haven't been speaking.",
            "The cough often seems to have no connection to how busy I am. A fit can start while I'm "
            "sitting down, even when there was no coughing during what I was doing just before.",
        ),
        impacts=(
            CALLS,
            "I struggle to sit through a film or meeting without having to cough. "
            "If I sit near the door, I can step out and come back after the fit passes.",
            "I've started stepping out of group conversations when the cough comes on. "
            "I can usually go back after a few minutes, but I keep losing track of what was said.",
            "I pause when I'm reading aloud because a fit can be hard to talk through. "
            "I can start up again after I've had a minute to catch my breath.",
            "I take a drink whenever I'm going somewhere I need to be quiet. "
            "Sipping it can help me get through a fit, although I sometimes have to go outside for a minute.",
            "I've started taking shorter visits with friends because I keep having to stop talking. "
            "On a quieter day I can manage a longer conversation with a few breaks.",
            "I sometimes leave a meal for a few minutes to let the cough settle. "
            "Once I can talk without starting again, I go back and finish eating.",
            "I've had to stop partway through reading something out loud because a coughing spell "
            "took over. I waited until I could speak comfortably before I went back to it.",
            "I make sure I can take a break when I'm going to be in a quiet room. Lately I've had to "
            "step away and let the cough pass even on days when I felt fine getting there.",
        ),
        exposures=(NEVER_SMOKED, FORMER_SMOKER, DIESEL, DEMOLITION),
        associated=(
            "My voice has been a bit hoarse lately. It can still sound rough after I've stopped "
            "coughing for a while.",
            "I'm more tired at the end of the day. My weight hasn't changed.",
            "I've had less appetite for the past few weeks. I still make meals, but I often leave "
            "part of what I'd normally finish.",
        ),
    ),
    Presentation(
        complaint=(
            EXERTIONAL_BREATHLESSNESS,
            "I run short of breath sooner than I expect when I'm moving about.",
        ),
        courses=(
            "Over the last 2 months I've become short of breath on ordinary walks and "
            "developed a cough that is there most days. If I stop walking, the breathing "
            "eases after a few minutes, but the cough can still be there.",
            "For about 5 months my breathing has been getting worse, especially over "
            "the last few weeks. A light cough is there even when I'm resting. "
            "The breathlessness is most noticeable when I try to keep the pace I used to.",
            "I first noticed about 3 months ago that I was winded at the top of hills. "
            "Now I have to pace myself on flatter ground, too. Around the same time I noticed a cough that kept coming back.",
            "Over the past 4 months I've gone from getting out of breath once in a while to "
            "noticing it on most outings. These last few weeks I've also been coughing at least a little most days.",
            "It started 8 or 9 weeks ago with a cough I thought would pass. Now I still cough "
            "and I breathe harder on short trips. Resting makes it easier for a while, but I've been needing more breaks.",
            "I've noticed a slow change over the last 6 months. I used to recover from brisk "
            "effort almost straight away and now it can take a few minutes. There's a cough on most days as well.",
            "About 12 weeks ago I began to struggle on the faster parts of my usual walk. The "
            "breathing has gradually become harder even on shorter stretches, and a cough has been "
            "showing up on most days.",
            "For 4 or 5 months I've been having to stop sooner when I'm out walking. Sitting for a "
            "bit gets my breathing back to normal, but the cough can stay after I've caught my "
            "breath.",
        ),
        triggers=(
            STAIR_BREATHLESSNESS,
            "I get winded quickest when I walk uphill. Pausing on level ground helps after "
            "a few minutes, as long as I start back slowly.",
            "Carrying groceries in from the car gets me out of breath now. I sometimes have "
            "to put the bags down just inside the door and wait before fetching the rest.",
            "I notice it if I'm walking and trying to talk at the same time. Once I pause or "
            "slow down, I can finish what I was saying without another breath in the middle.",
            "Chores that have me moving quickly around the house make it worse. "
            "I can usually keep going once I sit down for a few minutes and start back more slowly.",
            "I start breathing harder if I try to keep my old walking pace. "
            "A slower start helps, but over a longer distance I can still need a break.",
            "I feel it when I push something heavy, like a full cart. I can catch my breath "
            "when I stop, but I notice it again on the next long stretch.",
            "I notice it when I try to cross a wide road at my old pace. Once I slow down on the "
            "other side, I still need a little time before my breathing feels comfortable again.",
            "Going straight from one job around the house to the next can leave me short of breath. "
            "If I stop between them, I can generally start the next one at an easier pace.",
        ),
        impacts=(
            SLOWER_WALKS,
            "I take the elevator now because I have to pause halfway up the stairs. "
            "That lets me get where I'm going without needing a break at the top.",
            "I let someone else carry the heavy bags because I have to stop too often. "
            "I can usually manage a light bag and walk more slowly.",
            "I leave more time for short errands because I often need a few minutes to catch my breath. "
            "I choose places where I know I can sit if I have to.",
            "I save the jobs that involve lifting for when someone else is home. "
            "I can make short trips around the house if I pace myself.",
            "I make fewer stops on one shopping trip because I get winded walking from place to place. "
            "I can finish more of the list when I spread it over two days.",
            "I've stopped trying to keep up with the people I used to walk with. "
            "I still go out, but I choose a shorter route and take a break if I need to.",
            "I take breaks when I'm doing the housework now. I still get most of it done, but it's "
            "easier if I have a place to stop and sit before starting the next bit.",
            "I choose a place to stop if I'm going out with someone on foot. Before this started I "
            "didn't need to plan where I'd pause to catch my breath.",
        ),
        exposures=(SECONDHAND_SMOKE, CURRENT_SMOKER, FORMER_SMOKER, DEMOLITION),
        associated=(
            "I sometimes feel an ache on one side of my chest when I take a very deep breath. It "
            "tends to ease when I breathe more quietly again.",
            "I've lost weight even though I haven't been trying to. I've noticed that trousers which "
            "used to fit are looser at the waist.",
            "I feel more worn out after my usual errands. I can still make it through the day if I "
            "leave time to rest between trips.",
        ),
    ),
    Presentation(
        complaint=(PHLEGM, "I'm here because I keep having to clear mucus out of my chest."),
        courses=(
            "I used to cough a little on waking. Over the past 6 weeks I've started "
            "bringing up mucus at other times of day too. Clearing my chest in the morning "
            "only gives me a bit of relief before it starts again.",
            "I began coughing up mucus 3 months ago after what felt like a chest cold. "
            "The other symptoms went away, but I'm coughing more now than I was then. "
            "I notice it at different times even when I'm otherwise feeling well.",
            "For about 9 weeks I've been bringing up mucus nearly every day. "
            "There was less of it at first and I rarely noticed it past breakfast. "
            "Now I sometimes have to clear my chest again in the afternoon.",
            "I started coughing about 4 months ago, and at first a fit only brought up a little mucus. "
            "Lately I've been bringing up more and the cough keeps coming back on the same day.",
            "About 2 months ago I noticed I'd started coughing up mucus instead of just having an occasional dry cough. "
            "Recently it's been taking a few tries before my chest feels clearer.",
            "For about 5 months I've had a cough with mucus that was easy to clear at first. "
            "Over the last few weeks the fits have been lasting longer and I don't get as much of a break between them.",
            "For a bit over 2 months I've been coughing up mucus on most days. At first it was only "
            "early in the morning, but now a coughing spell can make me stop and clear my chest again "
            "after lunch.",
            "I started bringing up mucus more regularly about 4 months ago. I used to move on after a "
            "few coughs and feel clear until the next day, but that relief doesn't last as long now.",
        ),
        triggers=(
            NO_PATTERN,
            "Cold air may make a coughing fit come on a bit sooner when my chest feels full. "
            "I still need to bring up mucus again indoors later on.",
            "A deep breath sometimes starts a coughing spell. I usually have to pause "
            "and clear my chest before I can breathe in fully again.",
            "I notice more mucus when I'm first up and moving around. Clearing it helps "
            "at the time, but I can still start coughing again later in the day.",
            TALKING_COUGH,
            "Smoke in the air makes my cough pick up. Leaving the area helps settle the fit, "
            "though I still bring up mucus at other times.",
            "Some days a laugh sets it off and I have to stop and clear my chest. "
            "Afterward I can talk again, but another fit may come back without much warning.",
            "I sometimes need to clear my chest after I've been talking steadily for a while. Even if "
            "I stop and get it cleared, the cough can come back later while I'm quiet.",
            "The urge to cough can catch me when I first get moving after sitting still. It settles "
            "for a while once I've brought a little mucus up, but that isn't always the last fit that "
            "day.",
        ),
        impacts=(
            CALLS,
            "I pause to clear my chest before leaving the house in the morning. "
            "Lately I can be almost ready and still have to stop once more before I go.",
            "I find it hard to finish a long conversation without going aside to cough. "
            "After I've brought up the mucus, I can get back to the conversation for a while.",
            "I make sure I've got tissues when I go out because I might need to cough up mucus. "
            "I sometimes stop halfway through an errand to find somewhere to clear my chest.",
            "I have to put down my breakfast to clear my chest more mornings than I used to. "
            "Once the fit settles I can go back and finish my food.",
            "I avoid sitting in the middle of a row when I go somewhere crowded. "
            "If a fit comes on, I want to be able to step out to clear the mucus.",
            "I do what I can in short stretches on the days I'm coughing most. "
            "Tidying up or getting ready takes longer if I have to keep stopping to clear my chest.",
            "I often need a minute to clear my chest before I can pick up the phone in the morning. "
            "It takes more breaks on days when the mucus keeps coming back later.",
            "I take a short pause when a coughing fit interrupts an errand. Once I've brought up the "
            "mucus, I usually feel well enough to finish what I went out to do.",
        ),
        exposures=(NEVER_SMOKED, CURRENT_SMOKER, FORMER_SMOKER, DIESEL),
        associated=(
            "A few times recently I've noticed thin streaks of blood in what I cough up. It has been "
            "mixed into the mucus, mostly during the more forceful fits.",
            "Food is less appealing than usual and I've been skipping some meals. When I do have a "
            "meal, I often stop eating sooner than I used to.",
            "I'm more tired than usual and my voice has been rough on and off. The roughness can "
            "still be there for a while after I've cleared my chest.",
        ),
    ),
)
