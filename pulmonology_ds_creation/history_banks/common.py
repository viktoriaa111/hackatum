"""Patient presentation types and phrases shared across diseases."""

from dataclasses import dataclass


@dataclass(frozen=True)
class Exposure:
    history: str
    minimum_age: int = 18


@dataclass(frozen=True)
class Presentation:
    """The choices within a presentation are compatible with its symptom course."""

    complaint: tuple[str, ...]
    courses: tuple[str, ...]
    triggers: tuple[str, ...]
    impacts: tuple[str, ...]
    exposures: tuple[Exposure, ...]
    associated: tuple[str, ...]


# Patient language shared by clinically overlapping presentations.
PERSISTENT_COUGH = "I can't seem to shake this cough."
PHLEGM = "I keep coughing up phlegm."
SLEEP_COUGH = "I keep waking up coughing."
EXERTIONAL_BREATHLESSNESS = "I get out of breath more easily than I used to."
COLD_AIR_COUGH = (
    "Cold air makes me cough more. I notice it especially in the first few minutes after I step outside."
)
TALKING_COUGH = (
    "I cough more when I've been talking for a while. If I pause and take a sip of water, "
    "I can usually finish what I was saying."
)
LYING_DOWN_COUGH = (
    "I cough more when I first lie down at night. Sitting up for a few minutes usually "
    "takes the edge off, so I try lying down again once the fit settles."
)
DUST_COUGH = (
    "Dusty rooms make the cough worse. I notice it most when the dust gets stirred up, "
    "and it gradually eases when I leave the room."
)
STAIR_BREATHLESSNESS = (
    "I notice my breathing most when I climb stairs. It's worse if I take the whole flight "
    "at my usual pace without a pause."
)
CALLS = (
    "I sometimes have to stop in the middle of a call to cough. I put myself on mute "
    "until I can talk comfortably again."
)
SLOWER_WALKS = (
    "I've slowed down on walks so I can keep going without stopping. At my old pace "
    "I need a short break to catch my breath before I can carry on."
)
NEVER_SMOKED = Exposure("I've never smoked or vaped. No one smokes where I live now.")
SECONDHAND_SMOKE = Exposure(
    "I've never smoked myself. When I was growing up, people smoked inside our home most days."
)
FORMER_LIGHT_SMOKER = Exposure(
    "I smoked a few cigarettes a day for 3 years. I quit 2 years ago.", minimum_age=21
)
CLEANING_SPRAYS = Exposure(
    "I don't smoke. I use cleaning sprays several times a week at my job."
)
CURRENT_SMOKER = Exposure(
    "I've smoked for 24 years. I still get through about a pack a day.", minimum_age=40
)
FORMER_SMOKER = Exposure(
    "I smoked about a pack a day for 26 years. I quit 5 years ago.", minimum_age=47
)
DIESEL = Exposure(
    "I smoked a few cigarettes a day when I was younger. I've worked around diesel exhaust "
    "for 27 years.", minimum_age=45
)
