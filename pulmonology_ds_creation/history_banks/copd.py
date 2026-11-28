"""Patient interview answers for COPD."""

from .common import (
    CALLS,
    COLD_AIR_COUGH,
    CURRENT_SMOKER,
    DIESEL,
    DUST_COUGH,
    EXERTIONAL_BREATHLESSNESS,
    Exposure,
    FORMER_SMOKER,
    PERSISTENT_COUGH,
    PHLEGM,
    Presentation,
    SLOWER_WALKS,
    STAIR_BREATHLESSNESS,
)

WOOD_DUST = Exposure(
    "I've never smoked. I've worked around wood dust for 18 years.", minimum_age=36
)
CONCRETE_DUST = Exposure(
    "I've never smoked. I worked around concrete dust for 22 years.", minimum_age=40
)
WOOD_STOVE = Exposure(
    "I've never smoked. We heated the house with a wood stove for 20 years, and smoke would "
    "sometimes get into the room.", minimum_age=38
)


PRESENTATIONS = (
    Presentation(
        complaint=(
            PHLEGM,
            "It's the mucus I keep having to clear from my chest that brought me in.",
        ),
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
            COLD_AIR_COUGH,
            DUST_COUGH,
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
            CALLS,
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
        exposures=(CURRENT_SMOKER, FORMER_SMOKER, WOOD_STOVE),
        associated=(
            "The mucus is usually whitish. I've never noticed any blood in it.",
            "I hear a whistle in my chest on some of the worse days. I notice it more when I breathe out.",
            "I feel more tired after walks than I used to. Carrying groceries tires me out sooner too.",
        ),
    ),
    Presentation(
        complaint=(
            EXERTIONAL_BREATHLESSNESS,
            "I get winded doing things I used to manage without a pause.",
        ),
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
            STAIR_BREATHLESSNESS,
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
            SLOWER_WALKS,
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
        exposures=(CURRENT_SMOKER, FORMER_SMOKER, CONCRETE_DUST),
        associated=(
            "I sometimes wheeze if I push myself. The noise settles once I've been resting for a few minutes.",
            "I bring up a little clear mucus on some mornings. There are other mornings when I barely cough.",
            "My legs don't swell. I can lie flat to sleep without feeling short of breath.",
        ),
    ),
    Presentation(
        complaint=(PERSISTENT_COUGH, "I've been dealing with this cough day after day."),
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
            DUST_COUGH,
            COLD_AIR_COUGH,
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
            SLOWER_WALKS,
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
        exposures=(WOOD_DUST, CONCRETE_DUST, DIESEL),
        associated=(
            "I bring up a little clear mucus after waking. I usually bring up less as the day goes on.",
            "I get tightness across my chest on bad days. It can feel worse when I'm already winded.",
            "My weight has stayed about the same. I haven't coughed up blood.",
        ),
    ),
)
