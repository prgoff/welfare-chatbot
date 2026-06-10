"""
Conversation state machine for the welfare scheme SMS chatbot.
Handles multi-turn dialogue, language detection, and eligibility matching.
"""

from enum import Enum
from dataclasses import dataclass, field
from typing import Optional


class Language(str, Enum):
    HINDI = "hi"
    TAMIL = "ta"
    ENGLISH = "en"


class ConvState(str, Enum):
    WELCOME = "welcome"
    ASK_LANGUAGE = "ask_language"
    ASK_OCCUPATION = "ask_occupation"
    ASK_INCOME = "ask_income"
    ASK_BPL = "ask_bpl"
    ASK_GENDER = "ask_gender"
    ASK_RURAL = "ask_rural"
    SHOW_RESULTS = "show_results"
    SHOW_DOCUMENTS = "show_documents"
    DONE = "done"


@dataclass
class UserProfile:
    language: Optional[Language] = None
    occupation: Optional[str] = None          # farmer / labour / gig_worker / small_business / other
    monthly_income: Optional[int] = None
    has_bpl_card: Optional[bool] = None
    gender: Optional[str] = None              # male / female / other
    is_rural: Optional[bool] = None
    has_girl_child: Optional[bool] = None
    has_bank_account: Optional[bool] = None
    age: Optional[int] = None
    matched_schemes: list = field(default_factory=list)
    selected_scheme_id: Optional[str] = None


@dataclass
class ConvSession:
    phone: str
    state: ConvState = ConvState.WELCOME
    profile: UserProfile = field(default_factory=UserProfile)
    turn_count: int = 0


# ─── Prompts in all 3 languages ───────────────────────────────────────────────

PROMPTS = {
    "welcome": {
        Language.ENGLISH: (
            "Namaste! 🙏 I help you find government welfare schemes you qualify for.\n"
            "Reply with:\n1 - English\n2 - हिंदी\n3 - தமிழ்"
        ),
        Language.HINDI: "नमस्ते! 🙏 मैं आपकी सरकारी योजनाओं तक पहुँचने में मदद करता हूँ।\n1 - English\n2 - हिंदी\n3 - தமிழ்",
        Language.TAMIL: "வணக்கம்! 🙏 நான் உங்களுக்கு பொருந்தும் அரசு திட்டங்களைக் கண்டுபிடிக்க உதவுகிறேன்।\n1 - English\n2 - हिंदी\n3 - தமிழ்",
    },
    "ask_occupation": {
        Language.ENGLISH: "What is your main occupation?\n1 - Farmer\n2 - Daily wage labour\n3 - Gig/informal worker\n4 - Small business owner\n5 - Other",
        Language.HINDI: "आपका मुख्य काम क्या है?\n1 - किसान\n2 - दैनिक मजदूर\n3 - गिग/असंगठित श्रमिक\n4 - छोटे व्यापारी\n5 - अन्य",
        Language.TAMIL: "உங்கள் முக்கிய தொழில் என்ன?\n1 - விவசாயி\n2 - தினக்கூலி தொழிலாளி\n3 - கிக்/அமைப்பு சாரா தொழிலாளி\n4 - சிறு வணிகர்\n5 - மற்றவை",
    },
    "ask_income": {
        Language.ENGLISH: "What is your approximate monthly household income (in rupees)?\n1 - Below ₹5,000\n2 - ₹5,000–₹10,000\n3 - ₹10,000–₹25,000\n4 - Above ₹25,000",
        Language.HINDI: "आपकी अनुमानित मासिक घरेलू आय (रुपए में) क्या है?\n1 - ₹5,000 से कम\n2 - ₹5,000–₹10,000\n3 - ₹10,000–₹25,000\n4 - ₹25,000 से अधिक",
        Language.TAMIL: "உங்கள் தோராயமான மாதாந்திர குடும்ப வருமானம் (ரூபாயில்) என்ன?\n1 - ₹5,000க்கும் குறைவாக\n2 - ₹5,000–₹10,000\n3 - ₹10,000–₹25,000\n4 - ₹25,000க்கும் அதிகமாக",
    },
    "ask_bpl": {
        Language.ENGLISH: "Do you have a BPL (Below Poverty Line) ration card?\n1 - Yes\n2 - No\n3 - Not sure",
        Language.HINDI: "क्या आपके पास BPL (गरीबी रेखा से नीचे) राशन कार्ड है?\n1 - हाँ\n2 - नहीं\n3 - पता नहीं",
        Language.TAMIL: "உங்களிடம் BPL (வறுமைக் கோட்டிற்கு கீழ்) ரேஷன் அட்டை இருக்கிறதா?\n1 - ஆம்\n2 - இல்லை\n3 - தெரியாது",
    },
    "ask_gender": {
        Language.ENGLISH: "What is your gender?\n1 - Male\n2 - Female\n3 - Other",
        Language.HINDI: "आपका लिंग क्या है?\n1 - पुरुष\n2 - महिला\n3 - अन्य",
        Language.TAMIL: "உங்கள் பாலினம் என்ன?\n1 - ஆண்\n2 - பெண்\n3 - மற்றவை",
    },
    "ask_rural": {
        Language.ENGLISH: "Do you live in a village or rural area?\n1 - Yes (village/rural)\n2 - No (town/city)",
        Language.HINDI: "क्या आप गांव या ग्रामीण क्षेत्र में रहते हैं?\n1 - हाँ (गांव/ग्रामीण)\n2 - नहीं (कस्बा/शहर)",
        Language.TAMIL: "நீங்கள் கிராமம் அல்லது கிராமப்புறத்தில் வசிக்கிறீர்களா?\n1 - ஆம் (கிராமம்/கிராமப்புறம்)\n2 - இல்லை (நகரம்/பட்டணம்)",
    },
    "no_schemes": {
        Language.ENGLISH: "Based on your profile, I couldn't find matching schemes right now. Please visit your nearest Common Service Centre (CSC) for help. Reply START to begin again.",
        Language.HINDI: "आपकी जानकारी के अनुसार अभी कोई मेल खाती योजना नहीं मिली। कृपया सहायता के लिए निकटतम Common Service Centre (CSC) पर जाएं। दोबारा शुरू करने के लिए START लिखें।",
        Language.TAMIL: "உங்கள் விவரங்களின் படி இப்போது பொருந்தும் திட்டங்கள் கிடைக்கவில்லை. உதவிக்கு அருகிலுள்ள Common Service Centre (CSC) ஐ அணுகவும். மீண்டும் தொடங்க START என்று அனுப்பவும்.",
    },
    "ask_more_docs": {
        Language.ENGLISH: "Reply with the scheme number to get the full documents checklist for that scheme. Or reply DONE to finish.",
        Language.HINDI: "उस योजना की पूरी दस्तावेज़ सूची पाने के लिए योजना नंबर लिखें। या समाप्त करने के लिए DONE लिखें।",
        Language.TAMIL: "அந்த திட்டத்திற்கான முழு ஆவண சரிபார்ப்பு பட்டியலை பெற திட்ட எண்ணை அனுப்பவும். அல்லது முடிக்க DONE என்று அனுப்பவும்.",
    },
    "goodbye": {
        Language.ENGLISH: "Thank you! Visit pmkisan.gov.in or myscheme.gov.in for more. Reply START anytime to check again. 🙏",
        Language.HINDI: "धन्यवाद! अधिक जानकारी के लिए pmkisan.gov.in या myscheme.gov.in पर जाएं। दोबारा जाँचने के लिए कभी भी START लिखें। 🙏",
        Language.TAMIL: "நன்றி! மேலும் தகவலுக்கு pmkisan.gov.in அல்லது myscheme.gov.in பார்க்கவும். மீண்டும் சரிபார்க்க எப்போதும் START என்று அனுப்பவும். 🙏",
    },
}

INCOME_MAP = {
    "1": 4000,
    "2": 7500,
    "3": 17500,
    "4": 30000,
}

OCCUPATION_MAP = {
    "1": "farmer",
    "2": "labour",
    "3": "gig_worker",
    "4": "small_business",
    "5": "other",
}

GENDER_MAP = {
    "1": "male",
    "2": "female",
    "3": "other",
}
