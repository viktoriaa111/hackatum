"""Hard replies paired with a single truthful answer from the same patient."""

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
    "complaint": (
        _Replies("What is the main thing you wanted to ask about today?", (
            "I went back and forth over which box to tick on the booking form.",
            "I was hoping someone could tell me whether it was worth making the appointment.",
            "It sounded so minor when I tried to fit it into one line on the form.",
            "I remember thinking I'd explain it better once I got here.",
            "I thought it might just be one of those things you learn to put up with.",
            "I hadn't worked out what to call it, so I said I'd explain when I came in.",
        )),
        _Replies("What is the cough like when you notice it?", (
            "I mostly thought about whether people would notice me, to be honest.",
            "I remember trying to decide if I ought to apologize every time.",
            "I wasn't sure this was the sort of thing people make appointments for.",
            "I figured I might just be getting into a bad habit with clearing my throat.",
            "I used the first word that came to mind when I called the office.",
            "I thought I'd just been paying too much attention to myself.",
        ), r"\b(?:cough\w*|phlegm|mucus)\b"),
        _Replies("What feels different about your breathing?", (
            "At first I thought I'd just fallen out of practice.",
            "I was more annoyed with myself for not keeping up than anything else.",
            "I thought I was making too much of how I was doing compared to other people.",
            "I figured I was just taking things at the wrong pace.",
        ), r"\b(?:breath\w*|winded|tight\w*|wheez\w*)\b"),
    ),
    "courses": (
        _Replies("Can you describe how this has been going?", (
            "The day I thought I should ask about it sticks out more than the day it started.",
            "I know when I stopped shrugging it off. The beginning is harder to put my finger on.",
            "I can tell you when I decided I ought to ask, if that's the date you're after.",
            "My first thought was to let the week finish before deciding if it was worth asking about.",
            "I was more worried about whether I was making too much of it than about when it began.",
            "I thought I'd be able to give you a date, but I'm mixing up when I noticed and when I got concerned.",
        )),
        _Replies("Which part of the history do you remember most clearly?", (
            "I was telling myself I'd know if it were something worth making a fuss over.",
            "At the time I just thought I'd wait and see what happened.",
            "I tend to start counting from when I decide to do something. That might be off for what you're asking.",
            "The date on the appointment reminder is the one that comes to mind. I wouldn't go by that for when it began.",
            "I can remember what I made of it better than how I would describe it.",
            "I had half a mind to leave this out in case I was making it sound more important than it was.",
        )),
        _Replies("When do you remember that happening?", (
            "I remember saying to myself that I'd probably just got used to it.",
            "I got muddled working out how far back I ought to start.",
            "I wasn't sure whether to count from the first time or from when I thought it mattered.",
            "It all blends together in my mind. I don't know what point you're counting from.",
        ), r"\b(months?|years?|child|teen|seasons?)\b"),
        _Replies("What do you remember about when that happened?", (
            "I didn't write it down at the time. I figured remembering the order would be the easy part.",
            "I was judging by when I thought about making the appointment.",
            "I can picture trying to decide whether to mention it. The exact day escapes me.",
            "I think I remember the order better than I remember the date.",
        ), r"\b(days?|weeks?|yesterday)\b"),
        _Replies("What do you notice about those spells?", (
            "I keep thinking I ought to count them. I'm never sure when to start a new count.",
            "It depends which bit you're asking me to describe.",
            "I can picture the one I was most bothered by. Is that the one you want to hear about?",
            "I put it down as one thing in my head, even though I'm probably lumping different moments together.",
        ), r"\b(spells?|episodes?|bursts?|fits?|bouts?|waves?|clusters?)\b"),
    ),
    "triggers": (
        _Replies("What have you noticed about when it changes?", (
            "I spent more time second-guessing it than watching what happened.",
            "I can come up with a theory for almost any of the times I noticed it.",
            "I was trying to decide what I'd done differently. That was mostly guesswork.",
            "I thought you'd ask me to pick one thing. I've been going back and forth over that.",
            "I keep looking for something to blame. I could be giving the wrong thing too much credit.",
            "I can tell you what I suspected, but I didn't pay attention to the order at the time.",
        )),
        _Replies("What seems to make a difference, if anything?", (
            "My best guess was that I'd got distracted. When I'm distracted I tend to do everything out of order.",
            "I've wondered if I was watching for it too hard and making a pattern out of coincidences.",
            "My first guess was just that I'd gone about something the wrong way.",
            "I might be remembering whatever seemed odd that day.",
            "I've changed what I thought was behind it a few times.",
            "I thought maybe my mind was just on getting everything done. That's the explanation I landed on at first.",
        )),
        _Replies("What do you notice about the surroundings when it changes?", (
            "I wondered whether I just didn't like how the room felt.",
            "I thought maybe I was being picky about my surroundings.",
            "I might be remembering where I was more clearly than what was happening.",
            "I blamed the feel of the place at first. That's just how I'd have put it.",
        ), r"\b(cold air|draft|outdoors|smoke|dust|air freshener|windy|perfume|fumes|cleaning|grass|weather)\b"),
        _Replies("How does the way you move or keep pace affect it?", (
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
        _Replies("What happens when you talk or laugh?", (
            "I felt as if I wasn't getting my words out properly. I was more focused on that at the time.",
            "I remember thinking about how I must have sounded.",
            "I thought I'd just got a bit carried away getting my point across.",
            "It's hard to say. I remember what I was trying to get across more than what I did next.",
        ), r"\b(speaking|talk\w*|laugh\w*|voice)\b"),
    ),
    "impacts": (
        _Replies("Can you give me one example of how it affects an ordinary day?", (
            "I started blaming my to-do list. I tend to put a whole day's worth of things in the morning column.",
            "I thought the problem was trying to run my day by the clock. I give myself too many little deadlines.",
            "I thought I'd booked too much into the day. I tend to say yes before I've looked at the rest of the week.",
            "I know the way I'd like my day to go. That's usually the version I tell people.",
            "I wouldn't have thought to bring it up. I just think of it as the way I do things now.",
            "I tend to notice the stuff I've finished more than how I managed it.",
        )),
        _Replies("What part of a typical day do you handle differently now?", (
            "I try to go about my day without making a thing of it.",
            "My first reaction is that I'm probably just setting my expectations too high.",
            "I measure the day by what gets done eventually.",
            "I'm more likely to tell you where I was trying to get to than how the day actually went.",
            "I sometimes think I'd make things sound worse than they are if I went through the whole day.",
            "I wasn't sure you counted changes people just make without thinking.",
        )),
        _Replies("How has it affected your sleep or your morning routine?", (
            "I wondered if I just needed a better routine at the end of the day.",
            "I figured I hadn't got the room quite the way I like it.",
            "I thought about whether I ought to wind down differently.",
            "I was blaming my routine at first. I tend to do that when something throws it off.",
        ), r"\b(sleep\w*|wak\w*|night\w*|bed|bedtime|pillow\w*)\b"),
        _Replies("What do you do differently to get around or get things done?", (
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
            "I wondered if I was just being a bad listener. That's the part that stayed with me.",
            "I was worried I'd missed the point of the conversation. I hadn't given the rest much thought.",
        ), r"\b(calls?|talk\w*|conversations?|phone|meetings?)\b"),
    ),
    "exposures": (
        _Replies("Can you give me one specific detail about what you've been around?", (
            "I think of that as ordinary background. It didn't seem like the thing you were asking about.",
            "I know what's been normal for me, but I don't know what you'd count.",
            "I wondered if you meant the unusual stuff. Most of my life doesn't strike me as unusual.",
            "I was thinking of the boxes you tick on forms. There's usually only room to put one thing down.",
            "It all seems pretty ordinary when it's your own routine.",
            "I wasn't sure where to start, so I was going to stick to what I do now.",
        )),
        _Replies("What detail about your habits or surroundings do you remember?", (
            "I was thinking of the addresses I'd put on a form. Is that the sort of thing you mean?",
            "I hadn't thought to separate the different parts of my life for this question.",
            "I tend to tell the short version and forget what a stranger wouldn't know.",
            "I'd have to think through where I was then. I was answering for right now in my head.",
            "I keep thinking you mean something I'd have noticed at the time.",
            "I'm used to talking about what I do, not what might have been around me.",
        )),
        _Replies("What can you tell me about your own smoking or vaping, past or present?", (
            "I wasn't sure whether you meant what I do now or what counts over a lifetime.",
            "I don't think about it in terms of a total. I was trying to work out how everybody answers that.",
            "It isn't how I would describe myself if someone asked me about my habits.",
            "I was going to answer the way I usually do on forms. I'm not sure that tells you much.",
        ), r"^(?!.*\b(?:home|room|house|where I live)\b).*\b(?:smok\w*|vaped?|vaping|cigarettes?|pack|quit)\b"),
        _Replies("What can you tell me about smoke where you lived?", (
            "I wouldn't have thought to count where other people did their own thing.",
            "I was going to go by the answers I usually give about myself.",
            "I was thinking about the house itself, the way I would if someone asked where I'd grown up.",
        ), r"^(?=.*\b(?:home|room|house|where I live)\b).*\bsmok\w*\b"),
        _Replies("How many cigarettes do you normally get through in a day?", (
            "In my head it's just the odd one here and there.",
            "I tend to think of it as a few here and there. I don't usually add them up.",
        ), r"\bI still get through about a pack a day\b"),
        _Replies("What were you around at work?", (
            "I could give you a job title, but that's probably not what you meant.",
            "I don't normally explain all the little bits that go into an ordinary shift.",
            "Most of it felt like business as usual at the time.",
            "When people ask about work, I normally tell them what I was there to do.",
        ), r"\b(work|worked|job|workplace|occupation|shift|demolition|diesel)\b"),
        _Replies("Was anyone around you unwell before you noticed your symptoms?", (
            "I didn't write down who I'd been around. I hadn't thought that far back.",
            "At first I was just thinking about my own week.",
            "I didn't know whether I ought to go through everyone I'd seen.",
            "I hadn't thought about whether somebody else's story was part of what you were asking.",
        ), r"\b(coworker|runny nose|sick|cold|someone I live with)\b"),
    ),
    "associated": (
        _Replies("What else have you noticed, even if you thought it was unrelated?", (
            "I had a mental list of things I wasn't going to bother you with.",
            "The first thing I blamed was being out of my usual routine. I hadn't really counted what I noticed after that.",
            "I nearly left the rest out because I'd already decided it wasn't part of the same thing.",
            "I'd been trying to work out which bits you would actually want to hear about.",
            "I might have answered differently if I'd known you meant the little things too.",
            "I keep remembering bits I wouldn't have thought to mention together.",
        )),
        _Replies("What did you notice exactly?", (
            "I remember wondering if I was watching myself too closely.",
            "I tend to brush things off when I can come up with an ordinary explanation.",
            "I know what I told myself about it. Describing what happened is harder.",
            "I wasn't sure it counted if it wasn't what brought me here.",
            "I was answering about the main thing. I didn't know how far you wanted me to go.",
            "I was telling myself everybody notices little changes when their routine is off. That was my best guess.",
        )),
        _Replies("What have you noticed about your nose or sinuses?", (
            "I filed it away as my nose doing its usual thing.",
            "I thought of it as nose trouble and didn't give it a proper name.",
            "I talked about my nose at the time. I thought that was about as much as I could say.",
            "I can't remember what I called it. I just thought my nose was being a nuisance.",
        ), r"\b(sinus\w*|nose|nasal|sneez\w*|congest\w*)\b"),
        _Replies("Have you noticed any change in your appetite, weight, or bowel habits?", (
            "I put it down to how I go about meals. I hadn't thought of it as something for the doctor.",
            "I remember wondering if I was just being particular about what I ate.",
            "I wasn't going to mention it. I thought I was probably overthinking my routine.",
            "I filed that under things I could sort out on my own.",
        ), r"\b(appetite|weight|food|meals?|eat\w*|stools?|greasy)\b"),
        _Replies("What else have you noticed with your throat, chest, or voice?", (
            "I thought maybe I was just paying too much attention to myself.",
            "I didn't have a good way of describing it and figured I'd sound silly trying.",
            "I remember thinking it was probably one of those things I should ignore.",
            "In my head it was more of a nuisance than anything I'd thought to name.",
        ), r"\b(throat|chest|voice|hoarse|wheez\w*|whistle)\b"),
        _Replies("What have you noticed about tiredness or aches?", (
            "I put it down to how I'd been handling my day.",
            "I thought I was just getting less good at pacing myself.",
            "I figured I needed to be a bit more sensible about how I spent the day.",
            "I had my own little explanation for it. I hadn't bothered to check if it made sense.",
        ), r"\b(tired\w*|tiring|worn out|aches?|achy|fatigue|chills?)\b"),
        _Replies("What have you noticed about what comes up when you cough, if anything?", (
            "I didn't take much notice. I mostly wanted to be done with it.",
            "I wasn't sure you wanted me to get into that much detail.",
            "I nearly skipped that part. It doesn't sound very polite to describe.",
            "I thought about whether I ought to have paid more attention to it.",
        ), r"\b(mucus|phlegm|blood|bring up)\b"),
    ),
}

# A disease-specific option still needs evidence in the exact truthful answer.
_DISEASE_REPLY_GROUPS = {
    "asthma": {
        "courses": (
            _Replies("What is it like in between those times?", (
                "I find it hard to pick one day to tell you about. One day seems much like another on paper.",
                "I was going to describe the day I remembered best, though I don't know how typical it was.",
            ), r"\b(?:between (?:episodes|spells|attacks|those stretches)|back to normal|sleep normally|feel fine|sleep through)\b"),
        ),
        "triggers": (
            _Replies("What happens when you exercise or go faster?", (
                "My first guess was that I'd picked the wrong gear or got my pace wrong.",
                "I thought I was paying too much attention to how fast everyone else was going.",
                "I put it down to being a bit out of practice.",
            ), r"\b(?:cycl\w*|jogg\w*|run|runs|running|exercis\w*|sprint\w*|pedal\w*)\b"),
        ),
    },
    "copd": {
        "courses": (
            _Replies("What have you noticed when you first get up?", (
                "I wondered if it was just my usual slow start. I leave myself extra time anyway.",
                "I thought I was just taking longer to get ready than I used to.",
            ), r"^(?=.*\b(?:morning\w*|wak\w*|out of bed)\b).*\b(?:cough\w*|mucus|phlegm)\b"),
        ),
        "exposures": (
            _Replies("Can you tell me when you stopped smoking?", (
                "I was answering for what I do now. On forms that's usually all they want.",
                "I didn't know how far back you wanted me to count.",
            ), r"\bquit\s+(?:\w+\s+){1,4}ago\b"),
        ),
    },
    "acute-bronchitis": {
        "courses": (
            _Replies("What did you notice when this started?", (
                "I remember wondering whether I should make a point of mentioning it. At the time it didn't seem worth much thought.",
                "I was thinking about the day I decided to ask rather than the order things happened.",
            ), r"\b(?:sore throat|scratchy throat|runny nose|stuffy nose)\b"),
        ),
        "exposures": (
            _Replies("Was anyone near you unwell before you started feeling ill?", (
                "I was thinking about my own plans that week. It hadn't occurred to me to go through who I'd seen.",
                "I didn't know whether you meant who I live or work with in general.",
            ), r"^(?=.*\b(?:someone I live with|coworker)\b).*\b(?:runny nose|cough\w*|sick|ill)\b"),
        ),
    },
    "cystic-fibrosis": {
        "courses": (
            _Replies("How far back do you remember that happening?", (
                "I went straight to the part I remember being annoyed by lately. The rest has always felt ordinary to me.",
                "I used the appointment as my starting point in my head. I hadn't thought any further back.",
            ), r"\b(?:since I can remember|since I was|since childhood|since school|when I was young|as a child|growing up)\b"),
        ),
        "associated": (
            _Replies("When you think back to your nose or sinuses, what was actually going on?", (
                "I remember putting it down to a leaky nose. I'm probably mixing the details up.",
                "I thought it was just my nose being a nuisance, so I didn't think it belonged in the story.",
            ), r"\bsinus infections?\b"),
            _Replies("What have you noticed about your bowel habits?", (
                "I wondered if it was just the way I planned my meals and thought I could sort that out myself.",
                "I blamed how I'd been getting through the day. I hadn't put it down as something to mention.",
            ), r"\b(?:stools?|bowels?)\b"),
        ),
    },
    "lung-cancer": {
        "courses": (
            _Replies("What change in the cough made you notice it more?", (
                "I wondered if I was just starting to pay too much attention to it.",
                "I thought maybe it only seemed more important because I'd decided to ask about it.",
            ), r"^(?=.*\bcough\w*\b).*\b(?:more frequent|more regular|more often|now I'm coughing every day|takes longer)\b"),
        ),
        "associated": (
            _Replies("What have you noticed about your appetite or how much you eat?", (
                "I thought I was just being fussy about what I put on my plate.",
                "I wondered if I was getting bored of making the same thing all the time.",
            ), r"\b(?:less appetite|food is less appealing|leave part|finish eat\w*)\b"),
        ),
    },
}


def _available_replies(groups, truthful_answer, used_replies):
    return [
        (reply, group.question)
        for group in groups
        if not group.cues or re.search(group.cues, truthful_answer, re.IGNORECASE)
        for reply in group.answers
        if reply not in used_replies
    ]


def generate_hard_context(
    diagnosis: str, history: dict[str, list[dict[str, str]]], seed: int
) -> dict[str, list[dict[str, str]]]:
    """Provide one distinct, recoverable Hard reply for each truthful answer."""
    rng = Random(seed)
    disease_groups = _DISEASE_REPLY_GROUPS[diagnosis]
    used_replies = {entry["answer"] for answers in history.values() for entry in answers}
    context = {}
    for topic, shared_groups in _REPLY_GROUPS.items():
        groups_by_preference = (
            disease_groups.get(topic, ()),
            [group for group in shared_groups if group.cues],
            [group for group in shared_groups if not group.cues],
        )
        context[topic] = []
        for truthful in history[topic]:
            for groups in groups_by_preference:
                eligible = _available_replies(groups, truthful["answer"], used_replies)
                if eligible:
                    break
            else:
                raise ValueError(f"No unused Hard reply for {diagnosis} {truthful['id']}")
            reply, question = rng.choice(eligible)
            used_replies.add(reply)
            context[topic].append({
                "answer": reply,
                "history_answer_id": truthful["id"],
                "follow_up_question": question,
            })
    return context
