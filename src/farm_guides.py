"""Static farmer guides in English and Tamil, shared by the app and the website.

spray safety: general safe-use rules from the Insecticides Act label requirements and FAO/ICAR guidance.
schemes: central and Tamil Nadu schemes with their official sites; rules and amounts change, so every entry says to
  confirm on the official site (checked 2026-11-30).
rotation: plant families that share soil-borne diseases and pests should not follow each other on the same plot.
"""

from __future__ import annotations

SPRAY_SAFETY = [
    (
        "Read the label: right pest, right dose, right crop. Never mix products unless the label allows it.",
        "லேபிளைப் படியுங்கள்: சரியான பூச்சி, சரியான அளவு, சரியான பயிர். லேபிள் அனுமதித்தால் மட்டுமே மருந்துகளைக் கலக்கவும்.",
    ),
    (
        "Wear gloves, a mask, full sleeves, long trousers and shoes. Cover your eyes.",
        "கையுறை, முகக்கவசம், முழுக்கைச் சட்டை, நீண்ட கால்சட்டை, காலணி அணியுங்கள். கண்களை மூடிக்கொள்ளுங்கள்.",
    ),
    (
        "Spray with the wind at your back, never into the wind. Do not spray in strong wind, rain or midday heat.",
        "காற்று உங்கள் முதுகுக்குப் பின்னால் இருக்கும்படி தெளிக்கவும்; காற்றுக்கு எதிராகத் தெளிக்க வேண்டாம். பலத்த காற்று, மழை, மதிய வெயிலில் தெளிக்க வேண்டாம்.",
    ),
    (
        "Do not eat, drink, smoke or chew while spraying. Keep children and animals away.",
        "தெளிக்கும்போது உண்ணவோ, குடிக்கவோ, புகைக்கவோ, மெல்லவோ வேண்டாம். குழந்தைகளையும் கால்நடைகளையும் தள்ளி வையுங்கள்.",
    ),
    (
        "After spraying, wash hands, face and clothes with soap. Wash the sprayer away from wells and ponds.",
        "தெளித்த பின் கை, முகம், உடைகளைச் சோப்பால் கழுவுங்கள். தெளிப்பானைக் கிணறு, குளத்திலிருந்து தள்ளிக் கழுவுங்கள்.",
    ),
    (
        "Keep people out of the field for the re-entry time on the label (at least 24 hours if not given).",
        "லேபிளில் உள்ள நேரம் வரை (குறிப்பிடாவிட்டால் குறைந்தது 24 மணி நேரம்) வயலுக்குள் யாரும் செல்ல வேண்டாம்.",
    ),
    (
        "Harvest only after the waiting period on the label. Do not reuse empty pesticide containers; puncture and bury them.",
        "லேபிளில் உள்ள காத்திருப்புக் காலம் முடிந்த பின்பே அறுவடை செய்யுங்கள். காலி மருந்துக் கொள்கலன்களை மீண்டும் பயன்படுத்த வேண்டாம்; துளையிட்டுப் புதையுங்கள்.",
    ),
    (
        "Feeling dizzy, sick or short of breath? Stop, wash, and go to the doctor with the label. Poison help: 1800-116-117 (AIIMS, toll-free).",
        "தலைசுற்றல், வாந்தி, மூச்சுத் திணறல் இருந்தால்: நிறுத்தி, கழுவி, லேபிளுடன் மருத்துவரிடம் செல்லுங்கள். விஷ உதவி: 1800-116-117 (AIIMS, இலவசம்).",
    ),
]

SCHEMES = [
    {
        "name": ("PM-KISAN", "பிஎம்-கிசான்"),
        "what": (
            "Rs 6,000 a year to land-holding farmer families, in three instalments to the bank account.",
            "நிலம் உள்ள விவசாயக் குடும்பங்களுக்கு ஆண்டுக்கு ரூ.6,000, மூன்று தவணைகளாக வங்கிக் கணக்கில்.",
        ),
        "how": (
            "Register at pmkisan.gov.in or the Common Service Centre with Aadhaar, land record and bank account; complete e-KYC.",
            "ஆதார், நிலப் பதிவு, வங்கிக் கணக்குடன் pmkisan.gov.in அல்லது பொது சேவை மையத்தில் பதிவு செய்து e-KYC முடிக்கவும்.",
        ),
        "link": "https://pmkisan.gov.in",
    },
    {
        "name": ("Crop insurance (PMFBY)", "பயிர்க் காப்பீடு (PMFBY)"),
        "what": (
            "Insurance against crop loss from drought, flood, pests and disease. Farmer pays 2% (kharif), 1.5% (rabi) or 5% (commercial crops).",
            "வறட்சி, வெள்ளம், பூச்சி, நோயால் பயிர் இழப்புக்குக் காப்பீடு. விவசாயி செலுத்துவது 2% (காரீப்), 1.5% (ராபி), 5% (வணிகப் பயிர்).",
        ),
        "how": (
            "Enrol through your bank, the Common Service Centre or pmfby.gov.in before the season cut-off date. Report loss within 72 hours.",
            "பருவக் கடைசித் தேதிக்கு முன் வங்கி, பொது சேவை மையம் அல்லது pmfby.gov.in மூலம் சேருங்கள். இழப்பை 72 மணி நேரத்தில் தெரிவியுங்கள்.",
        ),
        "link": "https://pmfby.gov.in",
    },
    {
        "name": ("Kisan Credit Card (KCC)", "கிசான் கடன் அட்டை (KCC)"),
        "what": (
            "Short-term crop loans at reduced interest; prompt repayment earns extra interest relief.",
            "குறைந்த வட்டியில் குறுகியகாலப் பயிர்க் கடன்; சரியான நேரத்தில் திருப்பிச் செலுத்தினால் கூடுதல் வட்டிச் சலுகை.",
        ),
        "how": (
            "Apply at any bank branch with land records and identity proof.",
            "நிலப் பதிவும் அடையாளச் சான்றும் கொண்டு எந்த வங்கிக் கிளையிலும் விண்ணப்பிக்கவும்.",
        ),
        "link": "https://www.myscheme.gov.in/schemes/kcc",
    },
    {
        "name": ("Soil Health Card", "மண்வள அட்டை"),
        "what": (
            "Free soil test with nutrient status and fertilizer advice for your field.",
            "உங்கள் வயலுக்கு இலவச மண் பரிசோதனை, ஊட்டச்சத்து நிலை, உரப் பரிந்துரை.",
        ),
        "how": (
            "Ask your agriculture officer or the soil testing lab; this app reads the card's fertilizer dose from a photo.",
            "உங்கள் வேளாண் அலுவலர் அல்லது மண் பரிசோதனை நிலையத்தை அணுகவும்; இந்த ஆப் அட்டையின் உர அளவைப் படத்திலிருந்து படிக்கும்.",
        ),
        "link": "https://soilhealth.dac.gov.in",
    },
    {
        "name": (
            "Drip and sprinkler subsidy (PMKSY - Per Drop More Crop)",
            "சொட்டு / தெளிப்பு நீர்ப்பாசன மானியம் (PMKSY)",
        ),
        "what": (
            "Subsidy on drip and sprinkler irrigation; small and marginal farmers get a higher share.",
            "சொட்டு மற்றும் தெளிப்பு நீர்ப்பாசனத்துக்கு மானியம்; சிறு, குறு விவசாயிகளுக்கு அதிகப் பங்கு.",
        ),
        "how": (
            "Apply through the Tamil Nadu agriculture / horticulture department (Uzhavan app or block office).",
            "தமிழ்நாடு வேளாண் / தோட்டக்கலைத் துறை மூலம் (உழவன் ஆப் அல்லது வட்டார அலுவலகம்) விண்ணப்பிக்கவும்.",
        ),
        "link": "https://pmksy.gov.in",
    },
    {
        "name": ("Solar pumps (PM-KUSUM)", "சூரிய சக்தி பம்புகள் (PM-KUSUM)"),
        "what": (
            "Subsidy for solar irrigation pumps and solarising existing pumps.",
            "சூரிய சக்தி நீர்ப்பாசன பம்புகளுக்கும் உள்ள பம்புகளை சூரிய சக்திக்கு மாற்றவும் மானியம்.",
        ),
        "how": (
            "Apply through the state agency named on the official site.",
            "அதிகாரப்பூர்வ தளத்தில் குறிப்பிட்ட மாநில நிறுவனம் மூலம் விண்ணப்பிக்கவும்.",
        ),
        "link": "https://pmkusum.mnre.gov.in",
    },
    {
        "name": ("e-NAM online market", "e-NAM இணையச் சந்தை"),
        "what": (
            "Sell produce online across regulated markets for a better price.",
            "நல்ல விலைக்கு ஒழுங்குமுறைச் சந்தைகளில் இணையம் மூலம் விற்கலாம்.",
        ),
        "how": (
            "Register at your regulated market (mandi) or enam.gov.in.",
            "உங்கள் ஒழுங்குமுறை விற்பனைக் கூடத்தில் அல்லது enam.gov.in-ல் பதிவு செய்யுங்கள்.",
        ),
        "link": "https://enam.gov.in",
    },
    {
        "name": ("Uzhavan app (Tamil Nadu)", "உழவன் ஆப் (தமிழ்நாடு)"),
        "what": (
            "Tamil Nadu agriculture department app: schemes, subsidies, input stock, weather.",
            "தமிழ்நாடு வேளாண் துறையின் ஆப்: திட்டங்கள், மானியங்கள், இடுபொருள் இருப்பு, வானிலை.",
        ),
        "how": (
            "Install 'Uzhavan' from the Play Store and register with your mobile number.",
            "Play Store-ல் 'உழவன்' ஆப்பை நிறுவி கைபேசி எண்ணுடன் பதிவு செய்யுங்கள்.",
        ),
        "link": "https://www.tnagrisnet.tn.gov.in",
    },
]
SCHEMES_NOTE = (
    "Amounts and rules change: confirm on the official site or with your agriculture officer.",
    "தொகைகளும் விதிகளும் மாறலாம்: அதிகாரப்பூர்வ தளத்தில் அல்லது வேளாண் அலுவலரிடம் உறுதி செய்யுங்கள்.",
)

# Crops grouped by family; a family should not follow itself (shared wilt, blight, nematodes, borers)
FAMILY = {
    "Tomato": "nightshade",
    "Potato": "nightshade",
    "Brinjal": "nightshade",
    "Bell Pepper": "nightshade",
    "Green Chilli": "nightshade",
    "Rice (Paddy)": "cereal",
    "Corn (Maize)": "cereal",
    "Wheat": "cereal",
    "Sugarcane": "cereal",
    "Soybean": "legume",
    "Groundnut": "legume",
    "Black Gram": "legume",
    "Green Gram": "legume",
    "Cowpea": "legume",
    "Squash": "gourd",
    "Cucumber": "gourd",
    "Pumpkin": "gourd",
    "Bitter Gourd": "gourd",
    "Cotton": "cotton",
    "Banana": "banana",
}
NEXT = {  # good next crops after each family, and why
    "nightshade": (
        ["Black Gram", "Green Gram", "Cowpea", "Corn (Maize)", "Rice (Paddy)"],
        "Pulses or cereals break blights, wilts and fruit borers of the tomato family; pulses add nitrogen.",
        "பயறு வகைகள் அல்லது தானியங்கள் தக்காளிக் குடும்ப இலைக்கருகல், வாடல், காய்ப்புழுக்களின் சுழற்சியை உடைக்கும்; பயறுகள் தழைச்சத்து சேர்க்கும்.",
    ),
    "cereal": (
        ["Black Gram", "Green Gram", "Groundnut", "Cowpea", "Tomato"],
        "After paddy or maize, pulses use leftover moisture and add nitrogen (rice-fallow pulses).",
        "நெல் அல்லது மக்காச்சோளத்துக்குப் பின் பயறு வகைகள் மீதமுள்ள ஈரத்தைப் பயன்படுத்தி தழைச்சத்து சேர்க்கும் (நெல் தரிசுப் பயறு).",
    ),
    "legume": (
        ["Corn (Maize)", "Rice (Paddy)", "Tomato", "Cotton", "Banana"],
        "Legumes leave nitrogen in the soil: a hungry crop such as maize or cotton gains from it.",
        "பயறுகள் மண்ணில் தழைச்சத்தை விட்டுச் செல்லும்: மக்காச்சோளம், பருத்தி போன்ற அதிக உரம் தேவைப்படும் பயிர்கள் பயன்பெறும்.",
    ),
    "gourd": (
        ["Corn (Maize)", "Black Gram", "Groundnut", "Rice (Paddy)"],
        "Gourds share fruit flies, mildews and wilts: grow a cereal or pulse before gourds again.",
        "பூசணிக் குடும்பப் பயிர்களுக்குப் பழ ஈ, சாம்பல் நோய், வாடல் பொதுவானவை: மீண்டும் பயிரிடும் முன் தானியம் அல்லது பயறு வளர்க்கவும்.",
    ),
    "cotton": (
        ["Black Gram", "Green Gram", "Corn (Maize)", "Groundnut"],
        "Pulses after cotton cut bollworm carry-over and restore nitrogen.",
        "பருத்திக்குப் பின் பயறுகள் காய்ப்புழுவின் தொடர்ச்சியைக் குறைத்து தழைச்சத்தை மீட்டெடுக்கும்.",
    ),
    "banana": (
        ["Rice (Paddy)", "Black Gram", "Corn (Maize)", "Groundnut"],
        "After banana, a field crop (paddy or pulses) for one season reduces Panama wilt and nematodes.",
        "வாழைக்குப் பின் ஒரு பருவம் வயல் பயிர் (நெல் அல்லது பயறு) பனாமா வாடல், நூற்புழுக்களைக் குறைக்கும்.",
    ),
}


# Tamil Nadu's main soils: how to recognise each by hand and eye, what grows well, and how to care for it.
# (key, (name en, name ta), (look en, look ta), crops, (care en, care ta)); a soil test gives the exact numbers.
SOILS = [
    ("alluvial", ("Alluvial soil", "வண்டல் மண்"),
     ("River and delta land (Cauvery delta). Soft, fine, grey to brown; not sticky; holds water well and drains.",
      "ஆற்றுப் படுகை, டெல்டா நிலம் (காவிரி டெல்டா). மென்மையான, நுண்ணிய, சாம்பல் முதல் பழுப்பு நிறம்; ஒட்டாது; நீரை நன்கு பிடித்து வடியவும் விடும்."),
     ["Rice (Paddy)", "Sugarcane", "Banana", "Black Gram", "Green Gram"],
     ("Fertile: use balanced N-P-K from a soil test, green manure before paddy, and keep drains open in heavy rain.",
      "வளமானது: மண் பரிசோதனைப்படி சமச்சீர் N-P-K, நெல்லுக்கு முன் பசுந்தாள் உரம், கனமழையில் வடிகால்களைத் திறந்து வைக்கவும்.")),
    ("black", ("Black (cotton) soil", "கரிசல் மண்"),
     ("Dark grey to black; very sticky when wet and cracks deeply when dry; holds a lot of water.",
      "அடர் சாம்பல் முதல் கருப்பு; ஈரமாக இருக்கும்போது மிகவும் ஒட்டும், காய்ந்தால் ஆழமாக வெடிக்கும்; அதிக நீரைப் பிடித்து வைக்கும்."),
     ["Cotton", "Corn (Maize)", "Green Chilli", "Black Gram", "Sugarcane"],
     ("Do not over-water (waterlogging). Plough when just moist. Low in nitrogen and phosphorus: add farmyard manure; gypsum only if the soil test shows sodium.",
      "அதிகம் நீர் பாய்ச்ச வேண்டாம் (நீர் தேங்கும்). சற்று ஈரமாக இருக்கும்போது உழவும். தழை, மணிச்சத்து குறைவு: தொழு உரம் இடவும்; மண் பரிசோதனையில் உவர் இருந்தால் மட்டும் ஜிப்சம்.")),
    ("red", ("Red soil", "செம்மண்"),
     ("Red to reddish-brown (iron); light and loose, often sandy-loam; drains fast and dries quickly.",
      "சிவப்பு முதல் சிவப்புப் பழுப்பு (இரும்புச்சத்து); இலகுவான, தளர்வான மணல் கலந்த மண்; நீர் விரைவில் வடிந்து சீக்கிரம் காய்ந்துவிடும்."),
     ["Groundnut", "Tomato", "Green Chilli", "Black Gram", "Banana"],
     ("Low in organic matter and nitrogen: add compost or farmyard manure every season, mulch, use drip irrigation and split the fertilizer.",
      "அங்ககப் பொருளும் தழைச்சத்தும் குறைவு: ஒவ்வொரு பருவமும் மட்கிய உரம் அல்லது தொழு உரம், மூடாக்கு, சொட்டு நீர்ப்பாசனம், உரத்தைப் பிரித்து இடவும்.")),
    ("laterite", ("Laterite soil", "செம்புறை மண்"),
     ("Brick-red, porous, hard when dry; found in hills and high-rainfall areas (Nilgiris, Kanyakumari); often acidic.",
      "செங்கல் நிறம், துளைகள் நிறைந்தது, காய்ந்தால் கடினம்; மலை, அதிக மழைப் பகுதிகளில் (நீலகிரி, கன்னியாகுமரி); பெரும்பாலும் அமிலத்தன்மை."),
     ["Banana", "Tea", "Coffee", "Cashew", "Tapioca"],
     ("Often acidic and leached: apply lime only as the soil test advises, add organic matter and phosphate, and protect slopes from erosion.",
      "அமிலத்தன்மையும் சத்து இழப்பும் அதிகம்: மண் பரிசோதனைப்படி மட்டும் சுண்ணாம்பு, அங்ககப் பொருள், மணிச்சத்து இடவும்; சரிவுகளில் மண் அரிப்பைத் தடுக்கவும்.")),
    ("clay", ("Clay soil", "களிமண்"),
     ("Very fine and smooth; can be rolled into a ribbon when wet; drains slowly and stays wet after rain.",
      "மிக நுண்ணிய, வழவழப்பான மண்; ஈரமாக இருக்கும்போது நாடா போல உருட்டலாம்; நீர் மெதுவாக வடியும், மழைக்குப் பின் நீண்ட நேரம் ஈரமாக இருக்கும்."),
     ["Rice (Paddy)", "Sugarcane", "Banana"],
     ("Good for paddy. For vegetables use raised beds and field drains; add compost to loosen it; do not work it when wet.",
      "நெல்லுக்கு நல்லது. காய்கறிகளுக்கு மேட்டுப் பாத்தி, வயல் வடிகால் அமைக்கவும்; தளர்த்த மட்கிய உரம் இடவும்; ஈரமாக இருக்கும்போது உழ வேண்டாம்.")),
    ("sandy", ("Sandy (coastal) soil", "மணல் மண்"),
     ("Loose, gritty, light-coloured; water runs straight through; common near the coast.",
      "தளர்வான, கரகரப்பான, வெளிர் நிறம்; நீர் உடனே கீழே இறங்கிவிடும்; கடற்கரை அருகில் அதிகம்."),
     ["Groundnut", "Cashew", "Cowpea", "Pumpkin"],
     ("Holds little water and food: water little and often (drip is best), add plenty of organic manure, and split fertilizer into small doses.",
      "நீரையும் சத்தையும் குறைவாகவே பிடிக்கும்: குறைவாக, அடிக்கடி நீர் பாய்ச்சவும் (சொட்டு நீர் சிறந்தது), நிறைய அங்கக உரம், உரத்தைச் சிறு அளவுகளாகப் பிரித்து இடவும்.")),
]
SOIL_NOTE = ("For exact nutrients and pH, get a free Soil Health Card test.",
             "சரியான சத்து, pH அளவுக்கு இலவச மண்வள அட்டை பரிசோதனை செய்யுங்கள்.")

# Banana leaf nutrient deficiencies (src/extra_models.py "banana_nutrient"): what it looks like and the usual fix.
# General guidance only; the dose comes from the soil/leaf test or the agriculture officer.
BANANA_NUTRIENT = {
    "Healthy": ("No nutrient deficiency seen on this leaf.", "இந்த இலையில் சத்துக் குறைபாடு தெரியவில்லை."),
    "Potassium": ("Potassium (K) deficiency: older leaves turn yellow-orange from the edges and dry; bunches stay small. "
                  "Give muriate of potash (MOP) in split doses as the soil test advises.",
                  "சாம்பல்சத்து (K) குறைபாடு: முதிர்ந்த இலைகள் ஓரத்திலிருந்து மஞ்சள்-ஆரஞ்சாகி காய்கின்றன; தார் சிறியதாக இருக்கும். "
                  "மண் பரிசோதனைப்படி பொட்டாஷ் (MOP) பிரித்து இடவும்."),
    "Magnesium": ("Magnesium (Mg) deficiency: yellow band between the leaf edge and the midrib on older leaves. "
                  "Apply magnesium sulphate to the soil or as a leaf spray as advised.",
                  "மெக்னீசியம் (Mg) குறைபாடு: முதிர்ந்த இலைகளில் ஓரத்துக்கும் நடுநரம்புக்கும் இடையே மஞ்சள் பட்டை. "
                  "அறிவுரைப்படி மெக்னீசியம் சல்பேட்டை மண்ணில் அல்லது இலைத் தெளிப்பாக இடவும்."),
    "Calcium": ("Calcium (Ca) deficiency: young leaves deformed or with thickened veins. "
                "Apply lime or gypsum according to the soil pH from a soil test.",
                "சுண்ணாம்புச்சத்து (Ca) குறைபாடு: இளம் இலைகள் உருக்குலைந்து அல்லது தடித்த நரம்புகளுடன். "
                "மண் பரிசோதனை pH-படி சுண்ணாம்பு அல்லது ஜிப்சம் இடவும்."),
    "Boron": ("Boron (B) deficiency: young leaves curled, wrinkled or incompletely opened. Apply borax as advised; too much is harmful.",
              "போரான் (B) குறைபாடு: இளம் இலைகள் சுருண்டு, சுருக்கத்துடன் அல்லது முழுமையாக விரியாமல். "
              "அறிவுரைப்படி போராக்ஸ் இடவும்; அதிகமானால் தீங்கு."),
    "Iron": ("Iron (Fe) deficiency: young leaves pale yellow-white while veins stay green. Apply ferrous sulphate as advised.",
             "இரும்புச்சத்து (Fe) குறைபாடு: நரம்புகள் பச்சையாக இருக்க இளம் இலைகள் வெளிர் மஞ்சள்-வெள்ளையாகும். "
             "அறிவுரைப்படி பெரஸ் சல்பேட் இடவும்."),
    "Manganese": ("Manganese (Mn) deficiency: yellow 'comb-tooth' pattern from the leaf edge on younger leaves. "
                  "Apply manganese sulphate as advised.",
                  "மாங்கனீசு (Mn) குறைபாடு: இளம் இலைகளில் ஓரத்திலிருந்து சீப்புப் பல் போன்ற மஞ்சள் கோடுகள். "
                  "அறிவுரைப்படி மாங்கனீசு சல்பேட் இடவும்."),
    "Sulphur": ("Sulphur (S) deficiency: young leaves turn pale yellow all over. Use a sulphur-containing fertilizer or gypsum.",
                "கந்தகம் (S) குறைபாடு: இளம் இலைகள் முழுவதும் வெளிர் மஞ்சளாகும். கந்தகம் உள்ள உரம் அல்லது ஜிப்சம் இடவும்."),
    "Zinc": ("Zinc (Zn) deficiency: young leaves narrow, small and pointed, with pale streaks. Apply zinc sulphate as advised.",
             "துத்தநாகம் (Zn) குறைபாடு: இளம் இலைகள் குறுகி, சிறியதாக, கூர்மையாக, வெளிர் கோடுகளுடன். "
             "அறிவுரைப்படி ஜிங்க் சல்பேட் இடவும்."),
}
NUTRIENT_NOTE = ("From one leaf photo: confirm with a soil or leaf test before buying fertilizer.",
                 "ஒரு இலைப் படத்திலிருந்து: உரம் வாங்கும் முன் மண் அல்லது இலைப் பரிசோதனையில் உறுதி செய்யுங்கள்.")

PRODUCE = {
    "fresh": ("Fresh: good to sell or store. Keep it cool and dry, away from rotten produce.",
              "புதியது: விற்கவோ சேமிக்கவோ ஏற்றது. குளிர்ந்த, உலர்ந்த இடத்தில், அழுகியவற்றிலிருந்து தள்ளி வையுங்கள்."),
    "rotten": ("Rotten or damaged: sort it out now so it does not spoil the rest; do not mix it into the sale lot.",
               "அழுகியது அல்லது சேதமடைந்தது: மற்றவை கெடாமல் இருக்க இப்போதே பிரித்து எடுங்கள்; விற்பனைக் குவியலில் கலக்க வேண்டாம்."),
    "not_produce": ("This does not look like a fruit or vegetable. Photograph one fruit close up.",
                    "இது பழம் அல்லது காய்கறி போலத் தெரியவில்லை. ஒரு பழத்தை அருகில் படம் எடுங்கள்."),
}

def rotation(last_crop: str) -> dict | None:
    """Next-crop advice after `last_crop`; None for a crop without a family entry."""
    family = FAMILY.get(last_crop)
    if family is None:
        return None
    good, why_en, why_ta = NEXT[family]
    avoid = (
        sorted(c for c, f in FAMILY.items() if f == family)
        if family not in ("cotton", "banana")
        else [last_crop]
    )
    return {
        "last_crop": last_crop,
        "family": family,
        "good_next": [c for c in good if c != last_crop],
        "avoid": avoid,
        "why": {"en": why_en, "ta": why_ta},
    }


def guides(language: str = "en") -> dict:
    i = 1 if language == "ta" else 0
    return {
        "language": "ta" if i else "en",
        "spray_safety": [s[i] for s in SPRAY_SAFETY],
        "schemes": [
            {
                "name": s["name"][i],
                "what": s["what"][i],
                "how": s["how"][i],
                "link": s["link"],
            }
            for s in SCHEMES
        ],
        "schemes_note": SCHEMES_NOTE[i],
        "checked_on": "2026-11-30",
        "rotation_crops": sorted(FAMILY),
        "soils": [{"key": k, "name": n[i], "look": look[i], "crops": crops, "care": care[i]} for k, n, look, crops, care in SOILS],
        "soil_note": SOIL_NOTE[i],
    }


if __name__ == "__main__":
    r = rotation("Tomato")
    assert (
        "Potato" in r["avoid"]
        and "Black Gram" in r["good_next"]
        and "Tomato" not in r["good_next"]
    )
    assert rotation("Rice (Paddy)")["avoid"] == [
        "Corn (Maize)",
        "Rice (Paddy)",
        "Sugarcane",
        "Wheat",
    ]
    assert rotation("Mango") is None
    g = guides("ta")
    assert [x["key"] for x in g["soils"]] == ["alluvial", "black", "red", "laterite", "clay", "sandy"] and g["soils"][1]["name"] == "கரிசல் மண்"
    assert len(g["spray_safety"]) == len(SPRAY_SAFETY) and g["schemes"][0][
        "link"
    ].startswith("https://")
    print("ok")
