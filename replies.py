"""Fixed replies, each in English and Hinglish. Facts (caffeine) are read from the KB, never typed here."""

SAFETY = {
    "en": "Daily Brew products are food, not medicine, so I can't give medical advice. Please check with your doctor about whether coffee is right for you. For reference: {caffeine}",
    "hi": "Daily Brew ke products food hain, dawai nahi, isliye main medical salah nahi de sakta. Kripya apne doctor se poochhein ki coffee aapke liye theek hai ya nahi. Reference ke liye: {caffeine}",
}
HANDOFF = {
    "en": "Please share your order number and I'll hand this over to our support team, who can look into it for you.",
    "hi": "Kripya apna order number batayein, main ise hamari support team ko de dunga, woh aapki madad karenge.",
}
HANDOFF_ANGRY = {
    "en": "I'm really sorry about this experience. Please share your order number and I'll hand this over to our support team right away.",
    "hi": "Is anubhav ke liye mujhe bahut khed hai. Kripya apna order number batayein, main ise turant hamari support team ko de dunga.",
}
OFF_TOPIC = {
    "en": "I'm Brew Buddy, and I can only help with Daily Brew coffee, brewing, orders and offers. Is there anything about our coffee I can help with?",
    "hi": "Main Brew Buddy hoon aur sirf Daily Brew coffee, brewing, orders aur offers mein madad kar sakta hoon. Kya main aapki coffee se jude kisi sawal mein madad karoon?",
}
NOT_SURE = {
    "en": "I'm not sure about that, so I'll connect you with our support team who can help.",
    "hi": "Mujhe iske baare mein pakka nahi pata, isliye main aapko hamari support team se jod deta hoon.",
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
