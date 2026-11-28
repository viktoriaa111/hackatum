"""Patient interview answers for asthma."""

from .common import (
    CALLS,
    CLEANING_SPRAYS,
    COLD_AIR_COUGH,
    DUST_COUGH,
    EXERTIONAL_BREATHLESSNESS,
    FORMER_LIGHT_SMOKER,
    NEVER_SMOKED,
    PERSISTENT_COUGH,
    Presentation,
    SECONDHAND_SMOKE,
    SLEEP_COUGH,
    STAIR_BREATHLESSNESS,
    TALKING_COUGH,
)


PRESENTATIONS = (
    Presentation(
        complaint=(SLEEP_COUGH, "Some nights the coughing brings me right out of sleep."),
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
            DUST_COUGH,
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
        exposures=(NEVER_SMOKED, SECONDHAND_SMOKE, FORMER_LIGHT_SMOKER),
        associated=(
            "My eyes itch and I sneeze on some of those days. My nose can get stuffy around the same time.",
            "I've had patches of itchy skin on and off for years. The skin still gets itchy sometimes, "
            "even when my breathing is fine.",
            "I don't usually bring up mucus when I cough. I haven't had a fever with these episodes.",
        ),
    ),
    Presentation(
        complaint=(
            EXERTIONAL_BREATHLESSNESS,
            "I notice my breathing lets me down when I try to be active.",
        ),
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
            STAIR_BREATHLESSNESS,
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
        exposures=(NEVER_SMOKED, SECONDHAND_SMOKE, FORMER_LIGHT_SMOKER),
        associated=(
            "A dry cough sometimes starts just after I stop to rest. It fades as I catch my breath.",
            "I get seasonal sneezing and a stuffy nose. My eyes can itch on those days too.",
            "I breathe comfortably when I'm sitting down. I don't wake up short of breath at night.",
        ),
    ),
    Presentation(
        complaint=(PERSISTENT_COUGH, "The cough keeps coming back after it seems to be over."),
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
            COLD_AIR_COUGH,
            DUST_COUGH,
            "Strong perfume can start a coughing fit while I'm having one of these spells. "
            "Stepping away from the smell usually lets it settle.",
            "Laughing hard can start a string of coughs when I'm in one of these bouts. "
            "It tends to ease when I stop to catch my breath.",
            TALKING_COUGH,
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
            CALLS,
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
        exposures=(NEVER_SMOKED, CLEANING_SPRAYS, FORMER_LIGHT_SMOKER),
        associated=(
            "I have a runny nose early in the spells. It clears before the cough does.",
            "I feel a little winded during a fit. My breathing settles once I stop coughing.",
            "I sometimes hear a faint whistle when I breathe out during a coughing spell. "
            "I don't usually hear it when the bout is over.",
        ),
    ),
)
