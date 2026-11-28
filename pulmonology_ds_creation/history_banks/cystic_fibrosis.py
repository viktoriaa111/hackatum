"""Patient interview answers for cystic fibrosis."""

from .common import (
    CALLS,
    CLEANING_SPRAYS,
    FORMER_LIGHT_SMOKER,
    LYING_DOWN_COUGH,
    NEVER_SMOKED,
    PERSISTENT_COUGH,
    PHLEGM,
    Presentation,
    SECONDHAND_SMOKE,
)


PRESENTATIONS = (
    Presentation(
        complaint=(PHLEGM, "It feels like I'm always having to bring mucus up."),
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
            CALLS,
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
        exposures=(NEVER_SMOKED, SECONDHAND_SMOKE, FORMER_LIGHT_SMOKER),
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
        complaint=(
            PERSISTENT_COUGH,
            "The chest cough keeps coming back even when I otherwise feel better.",
        ),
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
        exposures=(NEVER_SMOKED, SECONDHAND_SMOKE, CLEANING_SPRAYS),
        associated=(
            "I've had several sinus infections over the years. I'd get a blocked nose and pressure "
            "around my cheeks for days at a time.",
            "I've occasionally seen thin streaks of blood in the mucus after a hard coughing fit. It "
            "has only been a small streak mixed in with what I cough up.",
            "I sometimes wheeze when the cough is bad. My weight has stayed about the same.",
        ),
    ),
    Presentation(
        complaint=(
            "My nose is often blocked, and I've been coughing for years.",
            "Both the stuffiness and the chest cough have been around a long time.",
        ),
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
            LYING_DOWN_COUGH,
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
        exposures=(NEVER_SMOKED, SECONDHAND_SMOKE, FORMER_LIGHT_SMOKER),
        associated=(
            "I've had more than one chest infection that needed antibiotics. I felt better after "
            "treatment, but the usual cough was still there.",
            "A close relative also had a lot of chest infections growing up. I know they had several "
            "as a child, but I don't know what caused them.",
            "I sometimes have loose, greasy stools even when I haven't been sick. It comes and goes "
            "even when the symptoms in my chest are at their usual level.",
        ),
    ),
)
