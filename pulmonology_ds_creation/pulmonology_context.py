"""Patient replies that obscure an existing fact until a clinician follows up."""

import re
from dataclasses import dataclass
from random import Random


@dataclass(frozen=True)
class _Replies:
    question: str
    answers: tuple[str, ...]
    cues: str = ""


# Cues are checked against the patient's own account. The replies may offer a
# patient's guess or impression, but don't create new symptoms or exposures.
_REPLY_GROUPS = {
    "symptom-history": (
        _Replies("When did you first notice it, and how has it changed since then?", (
            "The day I thought I should ask about it sticks out more than the day it started.",
            "I know when I stopped shrugging it off. The beginning is harder to put my finger on.",
            "I can tell you when I decided I ought to ask, if that's the date you're after.",
            "My first thought was to let the week finish before deciding if it was worth asking about.",
            "I was more worried about whether I was making too much of it than about when it began.",
            "I thought I'd be able to give you a date, but I'm mixing up when I noticed and when I got concerned.",
        )),
        _Replies("What was it like at first, and what do you notice now?", (
            "I was telling myself I'd know if it were something worth making a fuss over.",
            "At the time I just thought I'd wait and see what happened.",
            "I tend to start counting from when I decide to do something. That might be off for what you're asking.",
            "The date on the appointment reminder is the one that comes to mind. I wouldn't go by that for when it began.",
            "I can remember what I made of it better than how I would describe it.",
            "I had half a mind to leave this out in case I was making it sound more important than it was.",
        )),
        _Replies("How long ago did it begin? Has it been there ever since?", (
            "I remember saying to myself that I'd probably just got used to it.",
            "I got muddled working out how far back I ought to start.",
            "I wasn't sure whether to count from the first time or from when I thought it mattered.",
            "It all blends together in my mind. I don't know what point you're counting from.",
        ), r"\b(months?|years?|child|teen|seasons?)\b"),
        _Replies("Thinking back over the last few days or weeks, what came first?", (
            "I didn't write it down at the time. I figured remembering the order would be the easy part.",
            "I was judging by when I thought about making the appointment.",
            "I can picture trying to decide whether to mention it. The exact day escapes me.",
            "I think I remember the order better than I remember the date.",
        ), r"\b(days?|weeks?|yesterday)\b"),
        _Replies("What happens during one spell, and how do you feel between them?", (
            "I keep thinking I ought to count them. I'm never sure when to start a new count.",
            "It depends which bit you're asking me to describe.",
            "I can picture the one I was most bothered by. Is that the one you want to hear about?",
            "I put it down as one thing in my head, even though I'm probably lumping different moments together.",
        ), r"\b(spells?|episodes?|bursts?|fits?|bouts?|waves?|clusters?)\b"),
    ),
    "triggers": (
        _Replies("What are you usually doing just before it gets worse?", (
            "I spent more time second-guessing it than watching what happened.",
            "I can come up with a theory for almost any of the times I noticed it.",
            "I was trying to decide what I'd done differently. That was mostly guesswork.",
            "I thought you'd ask me to pick one thing. I've been going back and forth over that.",
            "I keep looking for something to blame. I could be giving the wrong thing too much credit.",
            "I can tell you what I suspected, but I didn't pay attention to the order at the time.",
        )),
        _Replies("When it gets worse, what changes help it settle?", (
            "My best guess was that I'd got distracted. When I'm distracted I tend to do everything out of order.",
            "I've wondered if I was watching for it too hard and making a pattern out of coincidences.",
            "My first guess was just that I'd gone about something the wrong way.",
            "I might be remembering whatever seemed odd that day.",
            "I've changed what I thought was behind it a few times.",
            "I thought maybe my mind was just on getting everything done. That's the explanation I landed on at first.",
        )),
        _Replies("What do you notice around you right before it starts? What happens when you leave?", (
            "I wondered whether I just didn't like how the room felt.",
            "I thought maybe I was being picky about my surroundings.",
            "I might be remembering where I was more clearly than what was happening.",
            "I blamed the feel of the place at first. That's just how I'd have put it.",
        ), r"\b(cold air|draft|outdoors|smoke|dust|air freshener|windy|perfume|fumes|cleaning|grass|weather)\b"),
        _Replies("Which ordinary movements bring it on, and how soon does it ease when you stop?", (
            "My first thought was that I'd tried to get through things too quickly.",
            "I wondered if I'd just got impatient with what I was doing.",
            "I thought maybe it was a matter of how I was going about things.",
            "I blamed myself for trying to get it all done. I might be mixing that up with what happened.",
        ), r"\b(stairs?|uphill|hills?|walk\w*|pace|run|runs|running|bending|lifting|carrying|workout)\b"),
        _Replies("Can you describe what happens when you change position or take a break?", (
            "I thought I'd made myself uncomfortable somehow. I didn't know what to make of it.",
            "I was trying to get comfortable. That's the bit I paid attention to.",
            "I wondered whether I was just being fidgety.",
            "I remember changing what I was doing and thinking I'd do it differently next time.",
        ), r"\b(sitting|sit|rest|pause|lying|lie down|break|stopping)\b"),
        _Replies("Does it change while you're talking or laughing, and what do you do when that happens?", (
            "I felt as if I wasn't getting my words out properly. I was more focused on that at the time.",
            "I remember thinking about how I must have sounded.",
            "I thought I'd just got a bit carried away getting my point across.",
            "It's hard to say. I remember what I was trying to get across more than what I did next.",
        ), r"\b(speaking|talk\w*|laugh\w*|voice)\b"),
    ),
    "daily-impact": (
        _Replies("What's one ordinary thing that's harder now, and what do you do differently?", (
            "I started blaming my to-do list. I tend to put a whole day's worth of things in the morning column.",
            "I thought the problem was trying to run my day by the clock. I give myself too many little deadlines.",
            "I thought I'd booked too much into the day. I tend to say yes before I've looked at the rest of the week.",
            "I know the way I'd like my day to go. That's usually the version I tell people.",
            "I wouldn't have thought to bring it up. I just think of it as the way I do things now.",
            "I tend to notice the stuff I've finished more than how I managed it.",
        )),
        _Replies("Walk me through a typical day. Where do you have to change your plans?", (
            "I try to go about my day without making a thing of it.",
            "My first reaction is that I'm probably just setting my expectations too high.",
            "I measure the day by what gets done eventually.",
            "I'm more likely to tell you where I was trying to get to than how the day actually went.",
            "I sometimes think I'd make things sound worse than they are if I went through the whole day.",
            "I wasn't sure you counted changes people just make without thinking.",
        )),
        _Replies("What happens after you go to bed, and how does it affect the next morning?", (
            "I wondered if I just needed a better routine at the end of the day.",
            "I figured I hadn't got the room quite the way I like it.",
            "I thought about whether I ought to wind down differently.",
            "I was blaming my routine at first. I tend to do that when something throws it off.",
        ), r"\b(sleep\w*|wak\w*|night\w*|bed|bedtime|pillow\w*)\b"),
        _Replies("Which errands or chores have you adjusted, and how?", (
            "I've started thinking I should plan things in a smarter order.",
            "I figured I was just trying to accomplish too much in one go.",
            "I think of it as the way I arrange things now. I didn't write it down as a change.",
            "I tend to judge it by whether I eventually tick everything off.",
        ), r"\b(errands?|grocer\w*|shop\w*|stairs?|walk\w*|bags?|chores?|house)\b"),
        _Replies("How has it changed what you can do during a call or conversation?", (
            "I remember being mainly concerned about whether I'd looked rude.",
            "I usually keep track of the point I was making. The rest is a bit of a blur.",
            "It's the I-hope-nobody-noticed part I tend to remember.",
            "My first thought was that I'd come across the wrong way.",
        ), r"\b(calls?|talk\w*|conversations?|phone|meetings?)\b"),
    ),
    "exposure-history": (
        _Replies("Can you describe what you've personally been around, including smoking at home or at work?", (
            "I think of that as ordinary background. It didn't seem like the thing you were asking about.",
            "I know what's been normal for me, but I don't know what you'd count.",
            "I wondered if you meant the unusual stuff. Most of my life doesn't strike me as unusual.",
            "I was thinking of the boxes you tick on forms. There's usually only room to put one thing down.",
            "It all seems pretty ordinary when it's your own routine.",
            "I wasn't sure where to start, so I was going to stick to what I do now.",
        )),
        _Replies("How did the situation change over time?", (
            "I was thinking of the addresses I'd put on a form. Is that the sort of thing you mean?",
            "I hadn't thought to separate the different parts of my life for this question.",
            "I tend to tell the short version and forget what a stranger wouldn't know.",
            "I'd have to think through where I was then. I was answering for right now in my head.",
            "I keep thinking you mean something I'd have noticed at the time.",
            "I'm used to talking about what I do, not what might have been around me.",
        )),
        _Replies("Have you ever smoked or vaped? If so, how much, and when?", (
            "I wasn't sure whether you meant what I do now or what counts over a lifetime.",
            "I don't think about it in terms of a total. I was trying to work out how everybody answers that.",
            "It isn't how I would describe myself if someone asked me about my habits.",
            "I was going to answer the way I usually do on forms. I'm not sure that tells you much.",
        ), r"\b(smok\w*|vaped?|vaping|cigarettes?|pack)\b"),
        _Replies("What was around you at work, and for how many years?", (
            "I could give you a job title, but that's probably not what you meant.",
            "I don't normally explain all the little bits that go into an ordinary shift.",
            "Most of it felt like business as usual at the time.",
            "When people ask about work, I normally tell them what I was there to do.",
        ), r"\b(worked|job|workplace|occupation|shift|demolition|diesel)\b"),
        _Replies("Was anyone around you unwell before you noticed your symptoms?", (
            "I didn't write down who I'd been around. I hadn't thought that far back.",
            "At first I was just thinking about my own week.",
            "I didn't know whether I ought to go through everyone I'd seen.",
            "I hadn't thought about whether somebody else's story was part of what you were asking.",
        ), r"\b(coworker|runny nose|sick|cold|someone I live with)\b"),
    ),
    "associated-symptoms": (
        _Replies("What else have you noticed, even if you thought it was unrelated?", (
            "I had a mental list of things I wasn't going to bother you with.",
            "The first thing I blamed was being out of my usual routine. I hadn't really counted what I noticed after that.",
            "I nearly left the rest out because I'd already decided it wasn't part of the same thing.",
            "I'd been trying to work out which bits you would actually want to hear about.",
            "I might have answered differently if I'd known you meant the little things too.",
            "I keep remembering bits I wouldn't have thought to mention together.",
        )),
        _Replies("What did you notice exactly, and was it usual for you or a change?", (
            "I remember wondering if I was watching myself too closely.",
            "I tend to brush things off when I can come up with an ordinary explanation.",
            "I know what I told myself about it. Describing what happened is harder.",
            "I wasn't sure it counted if it wasn't what brought me here.",
            "I was answering about the main thing. I didn't know how far you wanted me to go.",
            "I was telling myself everybody notices little changes when their routine is off. That was my best guess.",
        )),
        _Replies("What trouble have you had with your nose or sinuses, and has it recurred?", (
            "I filed it away as my nose doing its usual thing.",
            "I thought of it as nose trouble and didn't give it a proper name.",
            "I talked about my nose at the time. I thought that was about as much as I could say.",
            "I can't remember what I called it. I just thought my nose was being a nuisance.",
        ), r"\b(sinus\w*|nose|nasal|sneez\w*|congest\w*)\b"),
        _Replies("When you think back to your nose or sinuses, what was actually going on?", (
            "I remember putting it down to a leaky nose. I'm probably mixing the details up.",
        ), r"\b(sinus infections?|runny nose)\b"),
        _Replies("Have you noticed any change in your appetite, weight, or bowel habits?", (
            "I put it down to how I go about meals. I hadn't thought of it as something for the doctor.",
            "I remember wondering if I was just being particular about what I ate.",
            "I wasn't going to mention it. I thought I was probably overthinking my routine.",
            "I filed that under things I could sort out on my own.",
        ), r"\b(appetite|weight|food|meals?|eat\w*|stools?|greasy)\b"),
        _Replies("What have you noticed in your throat, chest, or voice? When did it happen?", (
            "I thought maybe I was just paying too much attention to myself.",
            "I didn't have a good way of describing it and figured I'd sound silly trying.",
            "I remember thinking it was probably one of those things I should ignore.",
            "In my head it was more of a nuisance than anything I'd thought to name.",
        ), r"\b(throat|chest|voice|hoarse|wheez\w*|whistle)\b"),
        _Replies("Have you noticed tiredness or aches, and how do they compare with what's usual for you?", (
            "I put it down to how I'd been handling my day.",
            "I thought I was just getting less good at pacing myself.",
            "I figured I needed to be a bit more sensible about how I spent the day.",
            "I had my own little explanation for it. I hadn't bothered to check if it made sense.",
        ), r"\b(tir\w*|aches?|achy|fatigue|chills?)\b"),
        _Replies("Can you describe what you bring up, and whether it looks different from usual?", (
            "I didn't take much notice. I mostly wanted to be done with it.",
            "I wasn't sure you wanted me to get into that much detail.",
            "I nearly skipped that part. It doesn't sound very polite to describe.",
            "I thought about whether I ought to have paid more attention to it.",
        ), r"\b(mucus|phlegm|blood|bring up)\b"),
    ),
}

_REPLIES_PER_TOPIC = 4
HARD_CONTEXT_FIELDS = {
    f"hard-context-{topic}-{number}": (topic, f"Hard-mode {topic.replace('-', ' ')} reply {number}")
    for topic in _REPLY_GROUPS
    for number in range(1, _REPLIES_PER_TOPIC + 1)
}


def _eligible_replies(topic: str, honest_history: str) -> list[tuple[_Replies, str]]:
    sentences = re.split(r"(?<=[.!?])\s+", honest_history.strip())
    eligible = []
    for group in _REPLY_GROUPS[topic]:
        if not group.cues:
            eligible.append((group, honest_history))
            continue
        for sentence in sentences:
            if re.search(group.cues, sentence, re.IGNORECASE):
                eligible.append((group, sentence))
                break
    return eligible


def generate_hard_context(history: dict[str, str], seed: int) -> dict[str, str]:
    """Sample deflections and vague descriptions from the patient's own history."""
    rng = Random(seed)
    context = {}
    for topic in _REPLY_GROUPS:
        eligible = _eligible_replies(topic, history[topic])
        targeted = [group for group, _ in eligible if group.cues]
        general = [reply for group, _ in eligible if not group.cues for reply in group.answers]
        chosen = [
            rng.choice(group.answers)
            for group in rng.sample(targeted, min(len(targeted), _REPLIES_PER_TOPIC))
        ]
        chosen.extend(rng.sample(general, _REPLIES_PER_TOPIC - len(chosen)))
        rng.shuffle(chosen)
        for number, reply in enumerate(chosen, start=1):
            context[f"hard-context-{topic}-{number}"] = reply
    return context


def clarification_for(topic: str, reply: str, honest_history: str) -> dict[str, str]:
    """Return the interview question and the verbatim truthful answer it elicits."""
    for group, accurate_answer in _eligible_replies(topic, honest_history):
        if reply in group.answers:
            return {"question": group.question, "answer": accurate_answer}
    raise ValueError(f"Hard-mode reply does not match the patient's {topic} answer")
