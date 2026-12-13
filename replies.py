"""Fixed replies, each in English and Hinglish. Facts (caffeine, support hours) are read from the KB, never typed here."""
import re

SAFETY = {
    "en": "Daily Brew products are food, not medicine, so I can't give medical advice. Please check with your doctor about whether coffee is right for you. For reference: {caffeine}",
    "hi": "Daily Brew ke products food hain, dawai nahi, isliye medical salah dena mere liye possible nahi hai. Kripya apne doctor se poochhein ki coffee aapke liye theek hai ya nahi. Reference ke liye: {caffeine}",
}
HANDOFF = {
    "en": "I can't check an order myself. Please share your order number with our support team so they can look into it. {support}",
    "hi": "Main order khud check nahi kar paata. Kripya apna order number hamari support team ko batayein taaki woh dekh sakein. {support}",
}
HANDOFF_ANGRY = {
    "en": "I'm really sorry about this experience. I can't check an order myself, so please share your order number with our support team and they will take it from there. {support}",
    "hi": "Is anubhav ke liye mujhe bahut khed hai. Main order khud check nahi kar paata, kripya apna order number hamari support team ko batayein, woh aage dekhenge. {support}",
}
OFF_TOPIC = {
    "en": "I'm Brew Buddy, and I can only help with Daily Brew coffee, brewing, orders and offers. Is there anything about our coffee I can help with?",
    "hi": "Main Brew Buddy hoon aur sirf Daily Brew coffee, brewing, orders aur offers mein madad kar sakta hoon. Kya main aapki coffee se jude kisi sawal mein madad karoon?",
}
NOT_SURE = {
    "en": "I'm not sure about that. Please contact our support team, who can help. {support}",
    "hi": "Mujhe iske baare mein pakka nahi pata. Kripya hamari support team se sampark karein. {support}",
}
TOO_LONG = {
    "en": "That message is too long for me. Could you shorten it to a sentence or two?",
    "hi": "Yeh message mere liye bahut lamba hai. Kya aap ise ek-do line mein likh sakte hain?",
}
EMPTY = {
    "en": "Hi! I'm Brew Buddy. Ask me anything about Daily Brew coffee.",
    "hi": "Namaste! Main Brew Buddy hoon. Daily Brew coffee ke baare mein kuch bhi poochhein.",
}


def pick(table: dict, hinglish: bool) -> str:
    return table["hi" if hinglish else "en"]


HI_CAFFEINE = "Ek {size} ml cold brew bottle mein lagbhag {bottle_mg} mg caffeine hota hai, aur ek cup instant coffee mein lagbhag {cup_mg} mg."
HI_SUPPORT = ("Hamari support team {first_day} se {last_day} tak, subah {open_hour} baje se shaam {close_hour} baje (IST) tak WhatsApp aur email par milti hai. "
              "Uske baad message chhod dein, team agle working din jawab degi.")


def hinglish_facts(caffeine_text: str, support_text: str) -> dict:
    """Hinglish versions of the two KB facts that fixed replies quote. Every number and day name is parsed from the KB text, so the KB stays the
    only source. If a KB sentence no longer has the expected shape, that fact falls back to the English KB sentence rather than a guess."""
    facts = {"caffeine": caffeine_text, "support": support_text}
    mg = re.findall(r"(\d+(?:\.\d+)?)\s*mg", caffeine_text)
    size = re.search(r"(\d+)\s*ml bottle", caffeine_text)
    lowered = caffeine_text.lower()
    if len(mg) == 2 and size and 0 <= lowered.find("bottle") < lowered.find("instant"):
        facts["caffeine"] = HI_CAFFEINE.format(size=size.group(1), bottle_mg=mg[0], cup_mg=mg[1])
    hours = re.search(r"(\d+)\s*am to (\d+)\s*pm", support_text)
    days = re.search(r"(\w+day) to (\w+day)", support_text)
    if hours and days:
        facts["support"] = HI_SUPPORT.format(first_day=days.group(1), last_day=days.group(2), open_hour=hours.group(1), close_hour=hours.group(2))
    return facts
