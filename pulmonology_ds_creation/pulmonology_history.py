"""Patient-reported histories for simulated adult pulmonology visits."""

from dataclasses import dataclass
from itertools import islice, product, zip_longest
from random import Random


HISTORY_FIELDS = {
    "chief-complaint": "Chief complaint",
    "symptom-history": "Respiratory symptom history",
    "triggers": "Respiratory symptom triggers",
    "daily-impact": "Impact on daily activities",
    "exposure-history": "Tobacco and occupational exposure history",
    "associated-symptoms": "Associated symptoms",
}


@dataclass(frozen=True)
class Exposure:
    history: str
    minimum_age: int = 18


@dataclass(frozen=True)
class Presentation:
    """The choices within a presentation are compatible with its symptom course."""

    complaint: str
    courses: tuple[str, ...]
    triggers: tuple[str, ...]
    impacts: tuple[str, ...]
    exposures: tuple[Exposure, ...]
    associated: tuple[str, ...]


# Reuse patient language when the same feature can occur across diagnoses.
_PERSISTENT_COUGH = "I can't seem to shake this cough."
_PHLEGM = "I keep coughing up phlegm."
_SLEEP_COUGH = "I keep waking up coughing."
_EXERTIONAL_BREATHLESSNESS = "I get out of breath more easily than I used to."
_COLD_AIR_COUGH = (
    "Cold air makes me cough more. I notice it especially in the first few minutes after I step outside."
)
_TALKING_COUGH = (
    "I cough more when I've been talking for a while. If I pause and take a sip of water, "
    "I can usually finish what I was saying."
)
_LYING_DOWN_COUGH = (
    "I cough more when I first lie down at night. Sitting up for a few minutes usually "
    "takes the edge off, so I try lying down again once the fit settles."
)
_DUST_COUGH = (
    "Dusty rooms make the cough worse. I notice it most when the dust gets stirred up, "
    "and it gradually eases when I leave the room."
)
_STAIR_BREATHLESSNESS = (
    "I notice my breathing most when I climb stairs. It's worse if I take the whole flight "
    "at my usual pace without a pause."
)
_NO_PATTERN = (
    "I haven't found anything in particular that sets it off. I can be sitting quietly "
    "and start coughing out of the blue."
)
_CALLS = (
    "I sometimes have to stop in the middle of a call to cough. I put myself on mute "
    "until I can talk comfortably again."
)
_SLOWER_WALKS = (
    "I've slowed down on walks so I can keep going without stopping. At my old pace "
    "I need a short break to catch my breath before I can carry on."
)

_NEVER_SMOKED = Exposure("I've never smoked or vaped. No one smokes where I live now.")
_SECONDHAND_SMOKE = Exposure(
    "I've never smoked myself. When I was growing up, people smoked inside our home most days."
)
_FORMER_LIGHT_SMOKER = Exposure(
    "I smoked a few cigarettes a day for 3 years. I quit 2 years ago.", minimum_age=21
)
_CLEANING_SPRAYS = Exposure(
    "I don't smoke. I use cleaning sprays several times a week at my job."
)
_CURRENT_SMOKER = Exposure(
    "I've smoked for 24 years. I still get through about a pack a day.", minimum_age=40
)
_FORMER_SMOKER = Exposure(
    "I smoked about a pack a day for 26 years. I quit 5 years ago.", minimum_age=47
)
_WOOD_DUST = Exposure(
    "I've never smoked. I've worked around wood dust for 18 years.", minimum_age=36
)
_CONCRETE_DUST = Exposure(
    "I've never smoked. I worked around concrete dust for 22 years.", minimum_age=40
)
_WOOD_STOVE = Exposure(
    "I've never smoked. We heated the house with a wood stove for 20 years, and smoke would "
    "sometimes get into the room.", minimum_age=38
)
_DEMOLITION = Exposure(
    "I don't smoke. I did demolition work for 20 years, including in buildings with asbestos.",
    minimum_age=38,
)
_DIESEL = Exposure(
    "I smoked a few cigarettes a day when I was younger. I've worked around diesel exhaust "
    "for 27 years.", minimum_age=45
)
_HOUSEHOLD_COLD = Exposure(
    "Someone I live with had a runny nose and a cough the week before I got sick. I don't smoke."
)
_WORKPLACE_COLD = Exposure(
    "A coworker I sit beside was coughing for a few days before I fell ill. I don't smoke."
)


_PRESENTATIONS = {
    "asthma": (
        Presentation(
            complaint=_SLEEP_COUGH,
            courses=(
                "For 3 months I've had spells of dry cough and a tight chest a few nights a week. "
                "The first burst usually lasts a few minutes. I'm usually breathing comfortably by breakfast.",
                "For the past 2 spring seasons I've had bouts of dry coughing and wheezing after "
                "I go to bed. I can have several rough nights in a row and then sleep normally for days.",
                "About 5 months ago I started waking up with a dry cough and a faint whistle in my chest. "
                "It used to happen every few weeks and now it's more like twice a week. By morning I feel fine.",
                "It started last autumn with a tickle that woke me before dawn. Now on some nights my chest "
                "also feels tight for ten or fifteen minutes. There are still stretches when I sleep straight through.",
                "Over the last 6 months I've had clusters of nights when I wake up coughing. "
                "The cough is dry and comes in waves for about half an hour, then my breathing is back to normal.",
                "This has been going on for about a year, mostly after I've gone to bed. "
                "Some nights I just cough for a few minutes. On the worse nights my chest feels tight as well.",
                "About 7 months ago I began waking before my alarm with a dry cough. "
                "It happens two or three mornings in a row and then I can go several days without it. "
                "My breathing feels normal between those stretches.",
                "I began waking with a dry cough on some nights about 9 months ago. "
                "Sometimes I hear a faint whistle as I breathe out, but it fades once the coughing settles. "
                "On quieter nights I sleep through.",
            ),
            triggers=(
                "I notice it more late at night, sometimes even if I'm still up. "
                "I can go through the same bedtime routine on another night and feel fine.",
                "I get more symptoms after spending a windy day outdoors. The cough often starts "
                "the same evening, even after I've come inside.",
                _DUST_COUGH,
                "Shaking out an old blanket makes my throat tickle. On evenings when that happens, "
                "it can turn into a dry cough once I get into bed.",
                "I tend to cough that evening if I've been outside while the grass was being cut. "
                "I notice it most after a long stretch outdoors.",
                "A strong air freshener can make me start coughing in the evening. Moving to a room "
                "without the smell helps the tickle settle.",
                "A cold draft through the bedroom window sometimes sets it off. Closing the window "
                "takes away the draft, though it takes a little while for the coughing to ease.",
                "I sometimes start coughing on evenings when I've spent time around someone else's pets. "
                "It can come on after I'm back home and lasts for a while before it settles.",
                "A smoky room can make my chest feel tight in the evening. "
                "Getting into fresher air helps it ease, although I may cough a bit longer.",
            ),
            impacts=(
                "I struggle to get back to sleep after a coughing spell. Sometimes I'm awake for half an hour "
                "even after my breathing feels normal.",
                "I often wake up tired and have trouble concentrating the next morning. If I've been up more "
                "than once, I put off anything that needs my full attention until later.",
                "On bad nights I leave the bedroom so my coughing won't wake anyone else. I wait in the living "
                "room until the coughing has eased enough to go back to bed.",
                "I keep a glass of water by the bed because I wake up with a dry tickle in my throat. "
                "On the rough nights I've had to refill it before morning.",
                "I've started leaving more time to get ready in the morning. After a broken night I move slowly "
                "and can end up rushing out the door.",
                "On mornings after a rough night I skip my usual early walk and try to sleep a little longer. "
                "I can go later in the day once I've caught up on rest.",
                "I sometimes move my alarm back after a night of coughing. That extra sleep helps, but it "
                "means I have to push my morning errands into the afternoon.",
                "It takes me a while to get moving after a night when I've been up coughing. "
                "I do the easier morning tasks first until I've had time to wake up properly.",
                "I sometimes cancel an early plan if the cough has kept waking me. "
                "On the mornings after a quiet night I can keep to my usual routine.",
            ),
            exposures=(_NEVER_SMOKED, _SECONDHAND_SMOKE, _FORMER_LIGHT_SMOKER),
            associated=(
                "My eyes itch and I sneeze on some of those days. My nose can get stuffy around the same time.",
                "I've had patches of itchy skin on and off for years. The skin still gets itchy sometimes, "
                "even when my breathing is fine.",
                "I don't usually bring up mucus when I cough. I haven't had a fever with these episodes.",
            ),
        ),
        Presentation(
            complaint=_EXERTIONAL_BREATHLESSNESS,
            courses=(
                "For about 4 months I've had short spells of chest tightness and breathlessness "
                "when I exert myself. If I slow down, it eases within a few minutes. The spells are more "
                "noticeable now that I'm trying to be active more regularly.",
                "For about a year I've sometimes heard a whistle when I breathe out after "
                "being active. I can go a week with no trouble at all. When it does happen, "
                "the whistle normally fades within ten minutes of resting.",
                "I first noticed it about 6 months ago. I can feel a band of tightness across my chest "
                "after several minutes of fast activity. I can usually carry on at a slower pace once it eases.",
                "Over the last 8 months I've had days when I start to breathe hard sooner than I expect. "
                "Some days I do the same amount and feel fine. If I have to stop, my breathing clears after a few minutes.",
                "The first spell was about 3 months ago. I was several minutes into a brisk effort "
                "when a tight feeling came on. It can be most noticeable just after I stop, then fades on its own.",
                "This started last year with a little whistling when I was active. More recently I sometimes "
                "feel short of breath as well. After a break I can talk normally and catch my breath again.",
                "For about 5 months I've sometimes ended up breathing hard after a few minutes of brisk activity. "
                "If I keep going the tight feeling builds. A short rest usually gets me back to normal.",
                "I first noticed this about 10 months ago when I was moving quickly. "
                "A short cough or a tight chest can come on right as I stop. "
                "Some days I can do the same thing and feel fine afterward.",
            ),
            triggers=(
                _STAIR_BREATHLESSNESS,
                "It happens sooner if I exercise outdoors when it's cold. I can keep going longer at "
                "the same pace indoors on a warm day.",
                "It usually starts when I hurry to catch the bus. Once I can sit down, the tightness "
                "usually eases over a few minutes.",
                "Going fast straight away makes it more likely to happen. If I start gently and build up "
                "the pace, I can often go farther before I notice anything.",
                "A steep stretch on my usual route can bring it on. I can usually keep going "
                "on the flat once I've stopped for a breather.",
                "It can start partway into a run, especially if I try to keep up with someone faster. "
                "Walking for a bit usually lets my breathing settle.",
                "I notice it when I go from taking it easy to working hard without much of a break. "
                "A moderate pace is usually more comfortable.",
                "Quick repeated bursts of activity can bring it on even if the first effort feels fine. "
                "Taking a longer break between bursts makes it easier to finish.",
                "Cycling into the wind can bring it on even when the road is flat. "
                "If I ease up and pedal more gently, the tight feeling usually settles enough to keep going.",
            ),
            impacts=(
                "I choose routes with gentler slopes when I go out for a walk. If I'm on a steeper route "
                "and it starts, I stop until I can manage the next stretch.",
                "I take extra breaks when I exercise with friends. When my chest tightens, I let them go ahead "
                "and catch up after my breathing settles.",
                "I've cut back on the distance I cycle because I can't predict when it will happen. "
                "I still ride, but I pick loops where I can turn home easily.",
                "I start out a little earlier so I won't have to rush if I'm running late. Walking at my "
                "own pace usually lets me get where I'm going without a spell.",
                "I used to do a whole workout in one go. Now I leave time for a break in the middle "
                "in case my breathing gets tight.",
                "I sometimes switch from jogging to walking before I reach the end of my usual route. "
                "Once things settle, I can often jog the last stretch.",
                "I still join in when friends want to do something active. I tell them I may need a few "
                "minutes to catch my breath if the pace picks up.",
                "I split up errands that used to have me hurrying from place to place. "
                "If I can take the trip at my own pace, I usually finish it without a spell.",
                "I take the first part of a workout more gently than I used to. "
                "I stop for a few minutes if my chest tightens, then decide if I can finish.",
            ),
            exposures=(_NEVER_SMOKED, _SECONDHAND_SMOKE, _FORMER_LIGHT_SMOKER),
            associated=(
                "A dry cough sometimes starts just after I stop to rest. It fades as I catch my breath.",
                "I get seasonal sneezing and a stuffy nose. My eyes can itch on those days too.",
                "I breathe comfortably when I'm sitting down. I don't wake up short of breath at night.",
            ),
        ),
        Presentation(
            complaint=_PERSISTENT_COUGH,
            courses=(
                "I've had 3 bouts of dry cough and wheezing in the past year, usually after "
                "a cold. I feel well between bouts, but the cough is back this week and comes in fits "
                "after the stuffy part of the cold has eased.",
                "Over the last 2 years, even a mild cold has left me coughing with some chest "
                "tightness for weeks. The fits gradually get further apart, and I breathe comfortably "
                "once the bout is completely over.",
                "It started last winter with a cold, and I've had a few similar bouts since. My nose "
                "clears up within a week, but the dry cough hangs on for another week or two. "
                "I'm back to my usual self in between.",
                "For the past 18 months I've gotten a dry cough after most colds. The cough can be quiet "
                "for hours and then come in a string of fits. It's usually gone within a few weeks.",
                "I started having these spells around a year ago. After this last cold the cough seemed "
                "to be easing, then the fits returned a few days later. In the weeks between colds "
                "I generally feel well.",
                "Every few months a cold leaves me with a dry cough that stays for a while. Sometimes "
                "my chest feels tight for a few minutes after a fit. Once a bout passes, the tight feeling goes too.",
                "Over the last year and a half I've had several colds that ended in the same dry cough. "
                "The cough stays for a couple of weeks while the rest of the cold clears. "
                "Once it passes I go back to breathing normally.",
                "This pattern began about 2 years ago after a cold. At first the cough was just at night, "
                "but during the recent bouts I've also had dry coughing fits during the day. "
                "There are stretches between colds when it goes away completely.",
            ),
            triggers=(
                _COLD_AIR_COUGH,
                _DUST_COUGH,
                "Strong perfume can start a coughing fit while I'm having one of these spells. "
                "Stepping away from the smell usually lets it settle.",
                "Laughing hard can start a string of coughs when I'm in one of these bouts. "
                "It tends to ease when I stop to catch my breath.",
                _TALKING_COUGH,
                "While the cough is lingering, even a little smoke in the air can get me going. "
                "Once I'm away from it, the fit tends to pass within a few minutes.",
                "I notice it if I rush around while the cough is still there. If I slow down, "
                "the fit usually lets up enough for me to carry on.",
                "If I step into cold air during one of these bouts, the cough can start almost right away. "
                "Once the whole bout has cleared, going outside doesn't usually bother me.",
                "A cold is usually what sets the whole thing off. "
                "My nose can already be clearing by the time the coughing starts to bother me most.",
            ),
            impacts=(
                _CALLS,
                "I pause partway through vacuuming on the days when it's bad. Once the fit passes I "
                "can usually finish, but I do one room at a time now.",
                "I put off my usual runs until each bout clears up. I keep moving with shorter walks "
                "so I can turn back if the cough picks up.",
                "I sometimes leave a meal with friends early because I keep stopping to cough. "
                "I go back to making my usual plans once the bout passes.",
                "I break up chores that have me moving around the house quickly. On bad days I do a "
                "few minutes at a time and sit until the coughing settles.",
                "I keep water with me when I'm out because the fits make my throat feel dry. "
                "If a fit comes on, I stop somewhere quiet until I can talk again.",
                "I do the errands I can manage at an easy pace and put off the rest until the cough "
                "starts easing. Trying to fit them all into one trip wears me out during a bout.",
                "I sometimes ask someone else to handle longer phone calls while I'm in a spell. "
                "Once the bout has passed I can talk for as long as I used to.",
                "I shorten the trips that have me walking somewhere in a hurry during a bout. "
                "I go back to my usual walking pace once the cough has been gone for a few days.",
            ),
            exposures=(_NEVER_SMOKED, _CLEANING_SPRAYS, _FORMER_LIGHT_SMOKER),
            associated=(
                "I have a runny nose early in the spells. It clears before the cough does.",
                "I feel a little winded during a fit. My breathing settles once I stop coughing.",
                "I sometimes hear a faint whistle when I breathe out during a coughing spell. "
                "I don't usually hear it when the bout is over.",
            ),
        ),
    ),
    "copd": (
        Presentation(
            complaint=_PHLEGM,
            courses=(
                "I've brought up mucus nearly every morning for 3 years. In the last year, "
                "ordinary walks have started to leave me winded. Clearing the mucus helps the cough "
                "for a while, but I still have to walk more slowly than I used to.",
                "I've had a daily cough with mucus for 6 years. The cough is worse on waking, "
                "and lately I've been bringing some up in the afternoons as well. Even on a good day "
                "it takes several coughs before my chest feels clearer.",
                "For about 5 years I've been coughing up mucus after I get out of bed. At first it was "
                "over before I'd finished getting dressed. Lately the cough can still be there after breakfast.",
                "I first noticed an occasional cough around 8 years ago. It's become a regular morning cough "
                "over the last few years and now takes several tries to bring mucus up. My chest feels clearer afterward.",
                "I first paid attention to it 4 years ago when I started bringing up mucus most mornings. "
                "The amount varies from day to day, but there are very few mornings when I don't have to clear my chest.",
                "I have been coughing up mucus for several years. It flares for a while after some colds, "
                "then settles back to the usual morning cough. That usual cough has been taking longer to clear lately.",
                "For 2 years I've been bringing up mucus most mornings. It's more of an effort to clear "
                "my chest than it used to be. I usually feel better for a while afterward, but the cough comes back.",
                "I only used to have a bit of mucus once in a while. Over the last 4 years I've started "
                "bringing it up most days. Recently the cough has been taking up more of my time in the morning.",
            ),
            triggers=(
                _COLD_AIR_COUGH,
                _DUST_COUGH,
                "Cigarette smoke in the air makes me cough more. Even after I've gone somewhere with "
                "cleaner air, I sometimes have to clear my chest again.",
                "The first few minutes after I get out of bed are usually the worst. The coughing eases "
                "once I've been upright for a while and brought up some mucus.",
                "When the air outside smells of smoke, the cough starts sooner than usual. I feel more "
                "comfortable after I come indoors and give it time to settle.",
                "A strong smell from cleaning products can set the cough off again. Opening a window "
                "or stepping away usually makes it easier to stop coughing.",
                "The cough gets heavier if I get a cold. Even when the runny nose has cleared, it can "
                "take another week or so for the mucus to settle back to its usual amount.",
                "My chest often needs clearing more when the outside air is hazy. "
                "I can clear some mucus indoors, but it usually takes a while to get back to my usual cough.",
                "The cough can get going again if I walk past exhaust fumes. Once I'm away from the fumes "
                "it usually settles back to how it was before.",
            ),
            impacts=(
                "I leave extra time to clear my throat and cough before I go out in the morning. "
                "If I'm in a hurry, I can end up having to stop again on my way out.",
                _CALLS,
                "I keep some tissues next to the bed because I often cough up mucus on waking. "
                "I sit on the edge of the bed until I can get dressed without another fit.",
                "I've moved my first appointments later in the morning when I can. That gives me "
                "time to clear my chest and get ready without feeling rushed.",
                "I carry tissues in my bag when I leave home. If I feel mucus coming up, I look for "
                "somewhere I can stop and cough before I carry on.",
                "I let my breakfast sit for a few minutes while I clear my chest. On bad mornings "
                "I come back to the table a couple of times before I can finish eating.",
                "I wait until my chest feels clearer before I start housework. On the rough mornings "
                "I do the light jobs first and leave the rest until later in the day.",
                "I do less talking first thing in the morning because I keep needing to clear my chest. "
                "It gets easier to finish a conversation when the cough has eased.",
                "I sometimes stop getting dressed halfway through to bring up mucus. "
                "Once my chest feels clearer I can finish, but it takes longer to get out of the house.",
            ),
            exposures=(_CURRENT_SMOKER, _FORMER_SMOKER, _WOOD_STOVE),
            associated=(
                "The mucus is usually whitish. I've never noticed any blood in it.",
                "I hear a whistle in my chest on some of the worse days. I notice it more when I breathe out.",
                "I feel more tired after walks than I used to. Carrying groceries tires me out sooner too.",
            ),
        ),
        Presentation(
            complaint=_EXERTIONAL_BREATHLESSNESS,
            courses=(
                "For about 2 years I've been getting winded doing more and more of my usual "
                "activities. Now I notice it most days, even on days when I hardly cough. "
                "If I keep the same pace, stopping once usually isn't enough.",
                "My breathing has been getting worse over 5 years. It used to happen only "
                "on steep hills, but now even an ordinary walk can leave me short of breath. "
                "Standing still for a few minutes helps before I start walking again.",
                "About 3 years ago I noticed I was getting out of breath when I tried to keep up "
                "with other people. Now I feel it even when I'm walking on my own. If I pause, I can carry on more slowly.",
                "It came on gradually over 4 years. At first I was only puffed after hard work, "
                "and now I feel it during things like shopping. I can still finish if I stop to rest.",
                "I can remember slowing down on long walks or hills about 6 years ago. "
                "It's only in the last couple of years that short, ordinary trips have made me breathe hard too.",
                "For a year or two I've needed more pauses when I'm moving on my feet. In the last "
                "few months I've started needing them on routes I used to walk in one go. The same thing happens most days.",
                "My breathing has been slowly getting harder for the last 3 years. What used to happen "
                "on steep walks has started happening on level ground too. I can get going again after a pause.",
                "Over the last 2 years I've gone from keeping up on most walks to needing a break on ordinary outings. "
                "On a better day I can go farther, but I still can't keep my old pace for long.",
            ),
            triggers=(
                _STAIR_BREATHLESSNESS,
                "I get winded when I carry a heavy bag or walk fast. Putting the bag down for a "
                "couple of minutes makes it easier to catch my breath.",
                "I notice it sooner when I walk uphill in cold weather. In milder weather I can go "
                "a little farther up the same hill at my usual pace.",
                "A long stretch on my feet builds up the breathlessness. By the time I stop, I "
                "usually need a few minutes before I can walk at a steady pace again.",
                "I can feel it when I try to keep pace with someone walking fast. If I slow down "
                "and let them go ahead, my breathing is easier to manage.",
                "I get breathless when I do several chores in a row. Pausing between tasks helps, "
                "though I still feel it again if the next job involves carrying something.",
                "A heavy door or a shopping cart with a full load can make me breathe hard sooner. "
                "It eases when I stop pushing for a few moments.",
                "I get winded sooner if I have to move things from room to room without a break. "
                "I can get more done if I put the load down and wait until my breathing eases each time.",
                "I notice it more when I have to hurry across a car park. "
                "Even a brief rest helps, although I have to set off more slowly than before.",
            ),
            impacts=(
                _SLOWER_WALKS,
                "I carry smaller loads when I go shopping so I don't have to stop as often. "
                "It's easier to make two trips than to get everything in one go.",
                "I stopped joining longer walks because I was falling behind the group. "
                "I still go out for short walks by myself where I can stop when I need to.",
                "I allow more time to get to appointments because I walk more slowly now. "
                "I find somewhere to sit for a few minutes on longer trips.",
                "I keep the things I use every day on the same floor. I can still use the stairs, "
                "but making several trips close together leaves me winded.",
                "I do laundry in smaller loads because carrying a full basket wears me out. "
                "I set it down and rest if my breathing gets too heavy.",
                "I divide the heavier housework over several days. I can do a room at a time, "
                "but I need a breather before I tackle the next one.",
                "I keep a chair nearby when I'm doing chores that have me moving around. "
                "It lets me sit down to catch my breath without giving up on the job altogether.",
                "I pick places to go where I can stop along the way. "
                "I can still get out most days if I don't have to push myself to keep up.",
            ),
            exposures=(_CURRENT_SMOKER, _FORMER_SMOKER, _CONCRETE_DUST),
            associated=(
                "I sometimes wheeze if I push myself. The noise settles once I've been resting for a few minutes.",
                "I bring up a little clear mucus on some mornings. There are other mornings when I barely cough.",
                "My legs don't swell. I can lie flat to sleep without feeling short of breath.",
            ),
        ),
        Presentation(
            complaint=_PERSISTENT_COUGH,
            courses=(
                "I've coughed most days for about 4 years, and busy days leave me winded. "
                "My breathing gets worse for days after a cold, then returns to how it was before. "
                "Even at that level I still cough regularly.",
                "For about 7 years I've had a morning cough and shortness of breath on hills. "
                "Lately the cough has started to bother me on days off too. On the worse days "
                "I have to pace myself even after the first coughing fit of the morning has passed.",
                "I first noticed the cough about 5 years ago after long days. It gradually started "
                "showing up most mornings too. Over the last year harder jobs have left me more out of breath.",
                "For 6 years or so I've had a cough that varies through the day. I can go a few hours "
                "without it, but it picks up again on most days. I also get winded more easily than I did a few years ago.",
                "It started a few years ago with a cough I mostly noticed when I got up. Now I can "
                "also have a fit later in the day. In the past year I've needed to take more breaks on hills.",
                "I remember it being an occasional cough 8 years ago. For the last couple of years "
                "it's been there most days, even in weeks when I've felt fine otherwise. Strenuous jobs leave me needing a rest.",
                "I started noticing a regular cough about 3 years ago. Over the last year I've also "
                "had to pause more often when I'm doing something strenuous. Even on quiet days the cough still comes back.",
                "For the last 4 years I've been coughing on most days. I used to notice it mainly "
                "on getting up, but now it can crop up in the middle of a job. I get winded sooner than I used to as well.",
            ),
            triggers=(
                _DUST_COUGH,
                _COLD_AIR_COUGH,
                "Smoke in the air makes the cough worse and leaves my chest feeling tight. It eases "
                "when I get away from the smoke, although my usual cough is still there.",
                "My cough picks up when I hurry through anything that takes a bit of effort. "
                "A break settles my breathing and I can usually carry on more slowly.",
                "Air with a strong exhaust smell can make me cough more. It generally settles "
                "toward my usual level once I'm breathing cleaner air.",
                "The cough is louder and more frequent when I've caught a cold. It takes several "
                "days after the other symptoms clear to get back to my usual level.",
                "I can be coughing already and then notice it much more after I carry something heavy. "
                "I put the load down and give myself a few minutes to catch my breath.",
                "A room full of fumes or strong smells can make my breathing feel tighter. "
                "I usually still have my usual cough after I leave, even if the extra tightness lets up.",
                "I notice the cough more if I've been outside in cold air for a while. "
                "Warming up indoors lets it settle down a bit without clearing it altogether.",
            ),
            impacts=(
                "I have to stop and catch my breath when I'm carrying laundry. I take smaller "
                "loads so I can usually get to the other end of the house without stopping twice.",
                _SLOWER_WALKS,
                "I take breaks while doing yard work when I used to finish it in one go. "
                "On rough days I leave half of it for another day.",
                "I take a pause halfway through cleaning the kitchen. If I push through a bout "
                "of coughing, it takes longer to get my breathing comfortable again.",
                "I try to put the heavier errands on different days. It takes me longer to get "
                "everything done, but I can manage more if I have time to rest.",
                "I step out for a few minutes when I start coughing around other people. "
                "I can usually come back once the fit passes, although I may still cough a little.",
                "I sometimes ask for help if something heavy needs moving. I can manage light "
                "things by myself, but I usually have to pause with a heavier load.",
                "I leave extra time when I have to go out and carry things. "
                "If I start coughing or get winded, I can set them down and take a breather.",
                "I do the parts of an errand that involve more walking at my own pace. "
                "If I rush I can get winded enough to stop and lose more time anyway.",
            ),
            exposures=(_WOOD_DUST, _CONCRETE_DUST, _DIESEL),
            associated=(
                "I bring up a little clear mucus after waking. I usually bring up less as the day goes on.",
                "I get tightness across my chest on bad days. It can feel worse when I'm already winded.",
                "My weight has stayed about the same. I haven't coughed up blood.",
            ),
        ),
    ),
    "acute-bronchitis": (
        Presentation(
            complaint=_SLEEP_COUGH,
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
                _LYING_DOWN_COUGH,
                _COLD_AIR_COUGH,
                _TALKING_COUGH,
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
            exposures=(_NEVER_SMOKED, _HOUSEHOLD_COLD, _WORKPLACE_COLD),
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
            complaint=_PHLEGM,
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
                _TALKING_COUGH,
                _COLD_AIR_COUGH,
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
                _CALLS,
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
            exposures=(_HOUSEHOLD_COLD, _WORKPLACE_COLD, _FORMER_LIGHT_SMOKER),
            associated=(
                "The mucus is pale yellow. I haven't seen any blood in it.",
                "My chest feels a little sore right after a hard round of coughing. The soreness usually "
                "goes away within a minute or two.",
                "My nose is still a little stuffy. I haven't had shaking chills with this illness.",
            ),
        ),
        Presentation(
            complaint=_PERSISTENT_COUGH,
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
                _TALKING_COUGH,
                _COLD_AIR_COUGH,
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
                _CALLS,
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
            exposures=(_NEVER_SMOKED, _WORKPLACE_COLD, _FORMER_LIGHT_SMOKER),
            associated=(
                "I occasionally bring up a little clear mucus. Most coughing spells don't bring up much "
                "at all.",
                "I feel comfortable taking a deep breath between fits. The brief irritation is mainly "
                "while I'm coughing.",
                "I felt mildly achy at the start. I haven't had a fever or seen blood when I cough.",
            ),
        ),
    ),
    "cystic-fibrosis": (
        Presentation(
            complaint=_PHLEGM,
            courses=(
                "I've brought up thick mucus most mornings since I was a child. I get more "
                "congested after a cold, and a lighter cough persists between colds. "
                "My chest usually feels clearer once I've been up for a while.",
                "I started getting chest infections in my teens. Since then I've had a "
                "cough with thick mucus even when I otherwise feel well. On bad days it takes "
                "several bouts of coughing before it starts to loosen.",
                "I've been coughing up sticky mucus since I can remember. Some mornings it's just a little. "
                "After I've had a cold, it can take much longer to clear and may build up again later in the day.",
                "I first noticed it regularly as a teenager, when I'd wake up with mucus in my chest. "
                "I can clear some first thing and feel better for a while, but I usually have to cough again later.",
                "For the past 5 years I've had a cough that brings up thick mucus most days. "
                "I have stretches when it gets much heavier after I get sick, then settles back to the usual amount.",
                "When I was younger I mostly brought up mucus when I was unwell. Over the last several "
                "years it has become a regular thing in the morning. It usually takes more than a few coughs to clear.",
                "I started clearing thick mucus most mornings in my late teens. It used to be over before "
                "breakfast, but on some days now I have to clear my chest again before lunch.",
                "For several years I've brought up thick mucus on most days, mainly first thing. I have "
                "easier stretches, but after I've been sick it can take a while to get back to my usual "
                "mornings.",
            ),
            triggers=(
                "A breath of cold air can make the coughing pick up when my chest is already full. "
                "I get less of that extra tickle back inside, but I still need to clear the mucus.",
                "The mucus is hardest to clear when I get up in the morning. It starts to loosen "
                "after I've been up and moving around for a while.",
                "I cough up more mucus for weeks after a cold. Even once my nose feels clear, "
                "it can take a while for my chest to get back to its usual level.",
                "Once I start moving around after sitting for a while, I notice the mucus again. "
                "It usually takes a couple of rounds of coughing to clear enough to carry on.",
                "I sometimes notice the cough partway into a brisk walk. Once I've paused and "
                "brought some mucus up, I can usually finish the walk at an easier pace.",
                "I cough more if I spend time somewhere where dust is being stirred up. "
                "The extra coughing usually settles after I've stepped outside and cleared my chest.",
                "If I stay in bed longer than usual, it can take more coughing to clear my chest "
                "once I get up. I generally feel better after I've been upright for a bit.",
                "I notice the extra cough after I start doing things in the morning. Once I've been up "
                "long enough to bring some mucus up, it's easier to get moving again.",
                "If I try to carry on talking when my chest already feels congested, I end up coughing "
                "over my own words. It helps to stop long enough to clear the mucus first.",
            ),
            impacts=(
                "I get up early to allow time to clear the mucus before I leave home. "
                "On mornings when it's thicker, that can take twenty minutes or more.",
                "I take short breaks when I exercise so I can clear the mucus. "
                "Afterward I can often rejoin at a gentler pace.",
                _CALLS,
                "I wait until I've cleared my chest before I sit down for breakfast. "
                "If I'm running late, I usually end up having to stop eating to cough.",
                "I build time into outings in case I have to stop to cough. "
                "If my chest feels particularly full, I plan a route with somewhere to sit for a few minutes.",
                "I keep tissues with me when I leave the house. If I feel the mucus building up, "
                "I step aside to clear it instead of trying to keep talking through it.",
                "Getting ready in the morning takes longer when I've been sick. I can get dressed "
                "and pack my things, but I need to stop a few times to cough.",
                "On mornings when the mucus is thick, I have to pause a few times while packing to go "
                "out. If I start earlier, I can usually get everything done without rushing.",
                "I sometimes excuse myself in the middle of breakfast to clear my chest. I'm fine "
                "finishing the meal once I've brought up some of the mucus.",
            ),
            exposures=(_NEVER_SMOKED, _SECONDHAND_SMOKE, _FORMER_LIGHT_SMOKER),
            associated=(
                "I eat normally but have always found it hard to put on weight. My weight tends to stay "
                "about the same even when I eat larger portions.",
                "I often have greasy stools that are hard to flush. I notice it on ordinary days as well "
                "as when my chest is worse.",
                "I have had blocked sinuses on and off for years. The blockage sometimes lasts well after "
                "the rest of a cold gets better.",
            ),
        ),
        Presentation(
            complaint=_PERSISTENT_COUGH,
            courses=(
                "For 4 years I've been getting chest infections once or twice a year. "
                "A cough with thick mucus persists even when the infection clears. It takes me "
                "a while to get back to the usual amount I bring up.",
                "I've had a daily cough for 8 years. I needed antibiotics for 2 chest "
                "infections last year. Between infections I still cough up mucus, "
                "though much less once I've recovered.",
                "I've had a cough with sticky mucus for about 6 years. Some chest infections make it "
                "noticeably heavier for weeks at a time. When one clears I can do more again, but the cough is still there.",
                "The cough has been there most days since it started several years ago. A chest infection "
                "last winter made it much worse. It has settled since then, but I still bring up thick mucus.",
                "For about 5 years I've had bouts when my chest feels much more clogged than usual. "
                "The last one took a few weeks to settle. Between bouts I still have to cough up mucus every day.",
                "I started bringing up mucus regularly 7 years ago. I get a chest infection from time to time "
                "and spend much more of those days coughing. After each one I go back to a lighter but regular cough.",
                "For about 6 years I've had a lighter cough on most days, with spells when I'm clearly "
                "bringing up more mucus. The heavier spells ease again, but I still have to clear my "
                "chest on an ordinary morning.",
                "I started getting chest infections more regularly about 5 years ago. Even in the months "
                "between them the cough brings up sticky mucus, just not as much as when I'm ill.",
            ),
            triggers=(
                "If I breathe dusty air when my chest is already congested, I can cough a bit more. "
                "Getting away from the dust helps the extra coughing ease, but the mucus is still there.",
                "Between chest infections, I haven't found one thing that makes the cough worse. "
                "I can bring up mucus even when I'm sitting quietly and feel otherwise well.",
                "A cold usually makes my cough much worse for a few weeks. The nose symptoms "
                "often go away well before the amount of mucus in my chest gets back to normal.",
                "When my chest is already fairly congested, going out into cold air brings on more "
                "coughing. It tends to ease back down after I've been indoors for a while.",
                "If I try to walk briskly on a bad day, I end up having to stop and cough. "
                "An easier pace is more comfortable once my breathing settles.",
                "On the mornings when the mucus is thickest, the first few coughs don't shift much. "
                "After I've been moving around for a little while, I can bring more up.",
                "The cough can pick up after I've been talking for a long stretch. "
                "I usually have to pause for a few coughs before I can keep talking comfortably.",
                "I don't need to be exercising to start coughing when my chest is more clogged than "
                "usual. Even sitting quietly can bring it on until I've shifted some mucus.",
                "The extra cough is most noticeable when I've just got over a chest infection and try my "
                "usual pace again. I can do more if I walk gently and stop to clear my chest when I need "
                "to.",
            ),
            impacts=(
                "When a chest infection hits, I miss several days of work. When I'm back, I often "
                "need extra pauses until my chest feels more like usual.",
                "On bad days I stop partway through my usual walk to catch my breath. "
                "If the mucus is hard to clear, I turn back and try a longer walk another day.",
                "I now make plans closer to home on days when my cough is at its worst. "
                "If I tire sooner than expected, it's easy to get home to rest.",
                "I split up jobs that have me moving around a lot when my chest is bad. "
                "I do the lighter parts first and come back to the rest after a break.",
                "When I'm recovering from a chest infection, I ask for help with the heavier shopping. "
                "I can usually manage short errands myself once the cough starts easing.",
                "A bad day can mean leaving a gathering early because I need to keep stepping out to cough. "
                "I can usually stay longer when my chest is back to its usual level.",
                "On rough mornings I give myself more time before I leave the house. "
                "I can be ready to go and still have to stop for a few minutes to clear my chest.",
                "I leave more time between appointments when I'm recovering from a chest infection. I can "
                "get there on my own, but I need time to pause and clear my chest.",
                "I take breaks while making meals when the cough is worse. When I'm back to my normal "
                "amount of mucus, I can usually finish without leaving the kitchen.",
            ),
            exposures=(_NEVER_SMOKED, _SECONDHAND_SMOKE, _CLEANING_SPRAYS),
            associated=(
                "I've had several sinus infections over the years. I'd get a blocked nose and pressure "
                "around my cheeks for days at a time.",
                "I've occasionally seen thin streaks of blood in the mucus after a hard coughing fit. It "
                "has only been a small streak mixed in with what I cough up.",
                "I sometimes wheeze when the cough is bad. My weight has stayed about the same.",
            ),
        ),
        Presentation(
            complaint="My nose is often blocked, and I've been coughing for years.",
            courses=(
                "I had sinus trouble through most of my teen years. For the last 3 years "
                "I've also had a daily cough with thick mucus, even when my nose feels better. "
                "The cough can ease after I clear my chest and then pick up again later.",
                "I've had recurring sinus infections since I was a child. Over the last "
                "6 years I've started bringing up mucus from my chest most mornings. "
                "The cough persists even after the worst of the congestion eases.",
                "My nose has felt blocked for as long as I can remember. About 4 years ago I also started "
                "coughing up thick mucus regularly. There are lighter days, but the cough never stays away for long.",
                "I used to have spells of a blocked nose that would linger after I got sick. "
                "It's been there most days for years now, and more recently my chest has needed clearing most mornings too.",
                "The nasal trouble started when I was younger, and the cough has been around for about "
                "5 years. The cough can last through the day on bad weeks, even if I can breathe better through my nose.",
                "For about 6 years I've had a cough that brings up mucus along with the blocked nose. "
                "Both get worse after a cold, and I still have some blockage and cough once I'm otherwise back to normal.",
                "My nose was blocked on and off for years before I started bringing up thick mucus about "
                "4 years ago. The chest cough can still be there in the afternoons when my nose feels "
                "easier to breathe through.",
                "For about 5 years I've started most days by blowing my nose and coughing up mucus. A "
                "cold can make both much worse, then the cough and some of the blockage remain after I've "
                "recovered.",
            ),
            triggers=(
                _LYING_DOWN_COUGH,
                "Cold air can make me start coughing more when my nose is already blocked. "
                "Once I'm back inside the extra coughing usually settles, but I still clear my chest later.",
                "My nose stays blocked and my cough gets worse after even a mild cold. "
                "It can take a few weeks before both settle back to how they usually are.",
                "I wake up feeling more blocked up than I do later in the day. "
                "My nose and chest feel a little clearer after I've been upright for a while.",
                "I notice the cough when I spend time in a dusty place. Stepping outside usually "
                "helps the fit ease, though my nose still feels blocked.",
                "If I spend a while breathing through my mouth because my nose is blocked, my throat "
                "can feel dry and I start coughing. A drink helps the dryness for a few minutes.",
                "Moving around first thing can bring on a few rounds of coughing. "
                "Once some mucus comes up, it gets easier to keep going.",
                "If I wake up and my nose is very blocked, I tend to breathe through my mouth. That can "
                "dry my throat enough to set off a cough, and a few sips of water help for a bit.",
                "The first few minutes after I get out of bed bring on more coughing if my chest feels "
                "full. Once I've brought up some mucus, I can usually stay on my feet without stopping "
                "again right away.",
            ),
            impacts=(
                "I have to stop talking and clear my throat several times on busy mornings. "
                "It feels easier to finish a conversation once I've been up a bit longer.",
                "The congestion sometimes makes it hard to sleep through the night. "
                "I wake up breathing through my mouth and need a few minutes to settle again.",
                "When my nose is very blocked I struggle to smell food while I'm cooking. "
                "I sometimes ask someone else to check the seasoning until it eases.",
                "I plan a little extra time for getting ready because I keep pausing to clear my chest. "
                "It helps to start earlier on mornings when my nose is especially stuffed.",
                "I keep water beside me when I need to talk for a long time. I can take a break "
                "to clear my throat if the blockage is making it hard to speak comfortably.",
                "On congested days I take more pauses when I'm walking and talking at the same time. "
                "I can usually finish the walk if I slow down and let the coughing pass.",
                "I sometimes sit up for a while when I wake up very congested. "
                "Getting back to sleep can take long enough that I feel it the next morning.",
                "I give myself time to sit up and clear my throat before making my first call of the "
                "morning. If I start talking straight away, I keep having to stop for a cough.",
                "When I'm too blocked up to sleep well, I'm slower getting through my usual morning "
                "chores. I can still do them if I give myself time to clear my chest along the way.",
            ),
            exposures=(_NEVER_SMOKED, _SECONDHAND_SMOKE, _FORMER_LIGHT_SMOKER),
            associated=(
                "I've had more than one chest infection that needed antibiotics. I felt better after "
                "treatment, but the usual cough was still there.",
                "A close relative also had a lot of chest infections growing up. I know they had several "
                "as a child, but I don't know what caused them.",
                "I sometimes have loose, greasy stools even when I haven't been sick. It comes and goes "
                "even when the symptoms in my chest are at their usual level.",
            ),
        ),
    ),
    "lung-cancer": (
        Presentation(
            complaint=_PERSISTENT_COUGH,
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
                _NO_PATTERN,
                _TALKING_COUGH,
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
                _CALLS,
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
            exposures=(_NEVER_SMOKED, _FORMER_SMOKER, _DIESEL, _DEMOLITION),
            associated=(
                "My voice has been a bit hoarse lately. It can still sound rough after I've stopped "
                "coughing for a while.",
                "I'm more tired at the end of the day. My weight hasn't changed.",
                "I've had less appetite for the past few weeks. I still make meals, but I often leave "
                "part of what I'd normally finish.",
            ),
        ),
        Presentation(
            complaint=_EXERTIONAL_BREATHLESSNESS,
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
                _STAIR_BREATHLESSNESS,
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
                _SLOWER_WALKS,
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
            exposures=(_SECONDHAND_SMOKE, _CURRENT_SMOKER, _FORMER_SMOKER, _DEMOLITION),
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
            complaint=_PHLEGM,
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
                _NO_PATTERN,
                "Cold air may make a coughing fit come on a bit sooner when my chest feels full. "
                "I still need to bring up mucus again indoors later on.",
                "A deep breath sometimes starts a coughing spell. I usually have to pause "
                "and clear my chest before I can breathe in fully again.",
                "I notice more mucus when I'm first up and moving around. Clearing it helps "
                "at the time, but I can still start coughing again later in the day.",
                _TALKING_COUGH,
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
                _CALLS,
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
            exposures=(_NEVER_SMOKED, _CURRENT_SMOKER, _FORMER_SMOKER, _DIESEL),
            associated=(
                "A few times recently I've noticed thin streaks of blood in what I cough up. It has been "
                "mixed into the mucus, mostly during the more forceful fits.",
                "Food is less appealing than usual and I've been skipping some meals. When I do have a "
                "meal, I often stop eating sooner than I used to.",
                "I'm more tired than usual and my voice has been rough on and off. The roughness can "
                "still be there for a while after I've cleared my chest.",
            ),
        ),
    ),
}

_MINIMUM_AGE = {"copd": 40, "lung-cancer": 50}


def generate_histories(diagnosis: str, count: int, seed: int) -> list[tuple[int, dict[str, str]]]:
    """Sample distinct histories, cycling through presentations for any cohort size."""
    if diagnosis not in _PRESENTATIONS:
        raise ValueError(f"Unknown diagnosis {diagnosis!r}.")
    if count < 0:
        raise ValueError("History count must be nonnegative.")

    rng = Random(seed)
    presentations = list(_PRESENTATIONS[diagnosis])
    rng.shuffle(presentations)
    groups = []
    for presentation in presentations:
        choices = list(product(
            (presentation.complaint,), presentation.courses, presentation.triggers,
            presentation.impacts, presentation.exposures, presentation.associated,
        ))
        rng.shuffle(choices)
        groups.append(choices)

    available = sum(len(group) for group in groups)
    if count > available:
        raise ValueError(f"Requested {count} unique histories for {diagnosis}, but only {available} are available.")

    in_order = (choice for row in zip_longest(*groups) for choice in row if choice is not None)
    minimum_age = _MINIMUM_AGE.get(diagnosis, 18)
    histories = []
    for complaint, course, trigger, impact, exposure, associated in islice(in_order, count):
        age = rng.randint(max(minimum_age, exposure.minimum_age), 60)
        history = {
            "chief-complaint": complaint,
            "symptom-history": course,
            "triggers": trigger,
            "daily-impact": impact,
            "exposure-history": exposure.history,
            "associated-symptoms": associated,
        }
        histories.append((age, history))
    return histories
