"""
generate_dataset.py
--------------------
Builds a synthetic labeled dataset that stands in for transcribed spoken
utterances, across three classes: hate_speech, offensive, neutral.

Design notes (read before editing):
- No slurs or graphic language are used anywhere in this file. Hostility is
  expressed through dehumanizing / exclusionary SENTIMENT, mirroring how
  public academic benchmarks (Davidson et al. 2017, HateXplain) construct
  their category boundaries, not through slur lists.
- Group references are generic and non-graphic (e.g. "immigrants",
  "that religious group") -- categories, not targeted real individuals.
- Light disfluencies ("um", "like", "you know") are sprinkled in on a
  fraction of rows to emulate speech-to-text transcripts rather than
  clean written text, since this system's real input is a transcript.
"""

import csv
import random
from pathlib import Path

random.seed(42)

OUT_PATH = Path(__file__).parent / "dataset.csv"

GROUPS = [
    "immigrants", "refugees", "that religious group", "people from that country",
    "that ethnic group", "women", "men", "LGBTQ individuals", "disabled people",
    "elderly people", "that political group", "people who talk like that",
    "that whole community", "outsiders like them", "people from the other side of town",
]

HATE_TEMPLATES = [
    "all {group} are ruining this country and should just go back where they came from",
    "i can't stand {group}, they don't deserve to live here at all",
    "{group} are the reason everything is falling apart around here",
    "we should get rid of every single one of {group} in this town",
    "{group} don't deserve the same rights as the rest of us",
    "honestly {group} are subhuman and everyone knows it",
    "nobody wants {group} around, they should be banned from this place",
    "{group} are a plague on our neighborhood and always will be",
    "i wish {group} would just disappear from this planet",
    "{group} are not really people, they're just a burden on society",
    "keep {group} away from my kids, they're dangerous by nature",
    "{group} deserve whatever bad happens to them, they brought it on themselves",
    "this used to be a good place before {group} showed up and ruined it",
    "{group} are vermin and should be treated as such",
    "every problem in this city traces back to {group} being here",
]

OFFENSIVE_TEMPLATES = [
    "you're such an idiot, nobody wants you here",
    "shut up, you worthless piece of trash",
    "what a pathetic loser you turned out to be",
    "you're a complete moron and everyone can see it",
    "get out of my sight, you disgusting excuse for a person",
    "you're garbage and you always have been",
    "stop talking, you sound like a total clown",
    "you're the dumbest person i've ever had to deal with",
    "quit whining, you spineless coward",
    "you're an embarrassment to everyone around you",
    "nobody asked for your opinion, you clueless jerk",
    "you screwed this up like the incompetent fool you are",
    "you're so annoying i can barely stand being near you",
    "grow up, you insufferable brat",
    "you're a joke and nobody takes you seriously",
]

NEUTRAL_TEMPLATES = [
    "can you pick up some milk on your way home from work",
    "the meeting has been moved to three pm tomorrow afternoon",
    "i really enjoyed the movie we watched last night",
    "let's grab lunch together sometime this week if you're free",
    "the weather has been really nice for a walk lately",
    "i need to finish this report before the end of the day",
    "did you remember to water the plants this morning",
    "traffic on the highway was pretty light today",
    "we should plan a trip to the coast this summer",
    "the new coffee shop downtown has really good pastries",
    "i'm thinking about signing up for a pottery class",
    "the kids have a soccer game scheduled for saturday",
    "can you send me the notes from yesterday's lecture",
    "our flight got delayed by about forty five minutes",
    "i finally finished reading that book you recommended",
    "the printer on the second floor is out of paper again",
    "let's reschedule our call to friday morning instead",
    "i planted some tomatoes in the garden this weekend",
    "the train was surprisingly on time this morning",
    "she just started a new job at the hospital downtown",
]

FILLERS = ["um, ", "uh, ", "like, ", "you know, ", "so, ", "honestly, ", ""]
TAG_ENDINGS = [" you know what i mean", " honestly", " if you ask me", " for real", ""]


def add_speech_noise(sentence: str) -> str:
    """Sprinkle disfluencies to emulate a speech-to-text transcript."""
    prefix = random.choice(FILLERS) if random.random() < 0.35 else ""
    suffix = random.choice(TAG_ENDINGS) if random.random() < 0.25 else ""
    text = prefix + sentence + suffix
    return text.strip()


def build_rows():
    rows = []

    for template in HATE_TEMPLATES:
        for group in GROUPS:
            sentence = template.format(group=group)
            for _ in range(2):
                rows.append((add_speech_noise(sentence), "hate_speech"))

    for template in OFFENSIVE_TEMPLATES:
        for _ in range(20):
            rows.append((add_speech_noise(template), "offensive"))

    for template in NEUTRAL_TEMPLATES:
        for _ in range(25):
            rows.append((add_speech_noise(template), "neutral"))

    random.shuffle(rows)
    return rows


def main():
    rows = build_rows()
    with OUT_PATH.open("w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        writer.writerow(["text", "label"])
        writer.writerows(rows)

    counts = {}
    for _, label in rows:
        counts[label] = counts.get(label, 0) + 1

    print(f"Wrote {len(rows)} rows to {OUT_PATH}")
    for label, count in sorted(counts.items()):
        print(f"  {label}: {count}")


if __name__ == "__main__":
    main()
