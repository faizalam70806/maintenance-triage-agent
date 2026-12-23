"""The words that the offline rules know, in English and Hinglish.

Every value is a pattern for whole words. ANY allows a few words in between.
"""
ANY = r"(?:\w+ ){0,3}"

NOT_TIME = r"(?! (?:din|days?|ghant[ae]|hours?|hrs?|baar|times?|week|hafte))"  # "2 din se"

# Different spellings of one word, changed before anything else is looked up.
SPELLINGS = {
    "nahi": r"nahin|nhi|nai|nahee|nahii|ni",
    "awaz": r"awaaz|aawaz|aawaaz|awaj|avaz|avaaz|awaaj",
    "band": r"bandh|bund",
    "toot": r"tut|tuut|toota|tuta|tooti|tuti|toote",
    "dheela": r"dhila|dhili|dheeli|dheele|dhile",
    "pani": r"paani|panee",
    "thanda": r"thandi|thande|tanda|thnda",
    "belt": r"belts|patta|pattaa",
    "tyre": r"tyres|tire|tires|tayar",
    "ghis": r"ghisa|ghise|ghisi|ghiss|ghisgaya",
    "kharab": r"kharaab|khrab|khraab",
    "badal": r"badalna|badalni|badalne|badlo|badlna|badli|badaldo|badlwa|badalwa",
    "ac": r"a c|aircon|aircond|air conditioner|air conditioning|airconditioner",
    "conveyor": r"conveyer|convayor|convyor|conveyar|kanveyar",
}

# Longer words are also matched when they are only nearly right, such as "compresser".
LONG_WORDS = ["conveyor", "compressor", "forklift", "boiler", "warehouse", "effluent",
              "dispatch", "server", "vibration", "bearing", "leaking", "pressure"]

# Search word -> how people write it. The search words match the asset list.
EQUIPMENT = {
    "pump": r"pumps?|pamp",
    "conveyor": r"conveyors?",
    "air compressor": r"compressors?|comp",
    "forklift": r"forklifts?|fork lift|lift truck",
    "ac": r"ac",
    "panel": r"panels?|pannel|db box|distribution board|electrical board",
    "shrink wrap": r"shrink(?:ing)?(?: ?wrap)?(?: machine)?|"
                   r"wrap(?:ping|per)? machine|pack(?:ing|aging) machine|packer",
    "boiler": r"boilers?(?! (?:house|room))",
}
PLACES_AND_NAMES = {
    "plant 1": r"(?:plant|p) ?(?:no |number )?1|plant one|pehl[ae] plant|first plant|plant ek|"
               rf"1 (?:no|number) plant|(?:pump|compressor) (?:no |number )?1{NOT_TIME}",
    "plant 2": r"(?:plant|p) ?(?:no |number )?2|plant two|dusr[ae] plant|second plant|plant do|"
               rf"2 (?:no|number) plant|(?:pump|compressor) (?:no |number )?2{NOT_TIME}",
    "line 1": r"(?:line|l) ?(?:no |number )?1|line one|pehli line|first line|line ek|"
              rf"1 (?:no|number) line|conveyor (?:no |number )?1{NOT_TIME}",
    "line 2": r"(?:line|l) ?(?:no |number )?2|line two|dusri line|second line|line do|"
              rf"2 (?:no|number) line|conveyor (?:no |number )?2{NOT_TIME}",
    "cooling water": r"cooling water|cooling (?:wal[aei] )?pump|cwp",
    "effluent": r"effluent|etp|waste ?water|gand[ae] pani|drain pump",
    "infeed": r"infeed|in feed",
    "dispatch": r"dispatch|despatch|dispatch bay",
    "warehouse": r"warehouse|ware house|godown|godaam|godam",
    "raw material yard": r"yard|raw material",
    "boiler house": r"boiler (?:house|room)",
    "server room": r"server room|server",
    "office": r"office|admin",
    "main": r"main (?:electrical |electric )?panel",
    "lighting": r"light(?:ing|s)? (?:wal[aei] )?panel",
    "package ac": r"package ac",
    "split ac": r"split(?: ac)?",
}

SMALL_ELECTRICAL = (r"(?:horn|headlight|light|lamp|bulb|button|display|screen|switch|wire|"
                    r"wiring|cable|plug|socket|fuse|mcb|contactor|capacitor|indicator|sensor)s?")
MECHANICAL = (r"(?:brake|tyre|roller|chain|guard|cover|bolt|nut|coupling|bearing|blade|wheel|"
              r"handle|pedal|seat|fork|seal|valve|nozzle|glass|sprocket|gear)s?")
DAMAGED = (r"worn|broken|broke|loose|bent|missing|crack(?:ed)?|damaged?|punctured?|flat|torn|"
           r"soft|weak|faulty|bad|toot|dheela|ghis|ted[ah]i?|gayab|kharab|khula?|khul|nikal|"
           r"blunt|dull|phat\w*|kat gay\w*")
NEW = r"new|naya|nayi|naye|extra"
NEW_ONE = r"need|new|change|replace\w*|badal|naya|nayi|naye|chahiye|chaiye|lagana|lagani|lagwa\w*"
NOT_WORKING = r"not \w+ing|nahi|dead|fused?|burnt|jal gay\w*|flicker\w*"

JAMMED = r"jam|jammed|jaam|stuck|seized|atak\w*|atk\w*|phas\w*|fas gay\w*"
MECHANICAL_CAUSE = rf"{JAMMED}|toot|broken|broke|snapped|punctured?|{MECHANICAL}"
STOPPED = (rf"(?:not|wont|doesnt|didnt|cant|isnt) (?:\w+ )?(?:start|run|work|turn|chal)\w*|"
           rf"stopped|dead|(?:line|machine|is|completely|totally|gone) down|trip\w*|"
           rf"mcb {ANY}gir\w*|switched off|shut ?down|no power|band|"
           rf"nahi (?:ho )?(?:chal|start|chalu)\w*|(?:start|chalu|chal|on) (?:hi |bhi )?nahi|"
           rf"(?:start|chalu|on) ho (?:hi )?nahi|ruk gay\w*|ruk[ai] (?:hui|hua|pada|padi)|"
           rf"khad[ai] (?:hai|ho)|kaam (?:hi )?nahi|thapp?")

# The first rule that matches wins, if the job type is allowed for the asset.
JOB_RULES = [
    ("LOW-OUTPUT", rf"(?:pani|hawa|water|air|steam|bhaap) (?:hi )?(?:kam|nahi) (?:aa|ban|de)\w*"),
    ("LEAK", rf"leak\w*|lik ho|tapak\w*|drip\w*|(?:ris|beh) rah\w*|puddle|"
             rf"(?:pani|tel|oil|water) (?:aa|gir|nikal|beh) ?\w*|(?:hawa|steam|bhaap|gas) nikal\w*|"
             rf"gas {ANY}(?:smell|badbu|badboo|boo)|smell of gas"),
    ("BELT", rf"belt {ANY}(?:slip\w*|off|snapped|utar\w*|kat\w*|{DAMAGED}|{NEW_ONE})|"
             rf"(?:slipping|snapped|{DAMAGED}|{NEW_ONE}) (?:\w+ ){{0,2}}belt"),
    ("ADJUST", rf"(?:wrong|galat|incorrect) {ANY}(?:reading|value|temperature|count|weight)|"
               rf"(?:reading|value|display|gauge|meter|count) {ANY}(?:wrong|galat|stuck|atak\w*)|"
               rf"seal(?:s|ing)? {ANY}(?:not (?:proper|good)\w*|sahi nahi|theek nahi|thik nahi)|"
               rf"bad seal\w*|(?:packet|pack|film|wrap)s? {ANY}(?:khul|open\w*|loose|dheela|kat)|"
               rf"calibrat\w*|align\w*|adjust\w*|misalign\w*|tedh[aei] (?:kat|cut|pack)\w*"),
    ("ELEC-PART", rf"{SMALL_ELECTRICAL} {ANY}(?:{NOT_WORKING}|{DAMAGED}|{NEW_ONE})|"
                  rf"(?:{NEW_ONE}|broken|faulty|loose|burnt) (?:\w+ ){{0,2}}{SMALL_ELECTRICAL}"),
    ("BREAKDOWN", rf"{STOPPED}|{JAMMED}"),
    ("LOW-OUTPUT", rf"(?:low|less|weak|no|poor|kam) (?:\w+ )?(?:pressure|flow|cooling|speed|steam|"
                   rf"heating|air|output)|"
                   rf"(?:pressure|flow|cooling|speed|steam|heating|air|output) {ANY}(?:low|less|"
                   rf"weak|kam|drop\w*|nahi|slow|gir)|"
                   rf"not (?:\w+ )?(?:cool|heat)\w*|(?:thanda|cool|garam) (?:hi )?nahi|"
                   rf"garam hawa|hot air|slow|dheere|dheema|build\w* pressure"),
    ("NOISE", r"nois\w*|sounds?|awaz|vibrat\w*|knock\w*|rattl\w*|sque\w*|grinding|humming|"
              r"kaa?mp\w*|hil rah\w*|khat khat|shor|overheat\w*|(?:very |too )?hot|garam|jhatk\w*"),
    ("ELEC-PART", r"smok\w*|dhu\w*a+n?|spark\w*|chingari|shock|current|jhatka|burn\w*|jal\w*|"
                  r"aag|fire|battery|voltage|earthing"),
    ("MECH-PART", rf"brakes?|{MECHANICAL} {ANY}(?:{DAMAGED}|{NEW_ONE})|"
                  rf"(?:{DAMAGED}|{NEW_ONE}) {ANY}{MECHANICAL}"),
    ("SERVICE", r"servic\w*|greas\w*|gris|lubricat\w*|oil|tel|filters?|clean\w*|safai|saaf|"
                r"overhaul\w*|wash\w*"),
    ("INSPECT", r"inspect\w*|check ?up|(?:routine|monthly|weekly|yearly|annual|daily) \w+|"
                r"jaa?nch|audit"),
]

INSTRUMENT = r"(?:sensor|gauge|reading|meter|display|temperature|temp)s?"

# Name in the spare parts list -> how people write it.
PART_WORDS = {
    "Mechanical seal": r"(?:mechanical )?seals?|seel",
    "Pump bearing": r"bearings?|bering",
    "Coupling": r"couplings?",
    "Conveyor belt": r"belt",
    "Roller": r"rollers?",
    "Drive chain": r"chains?|chen",
    "Emergency stop button": r"(?:emergency |e )?stop (?:button|switch)|emergency (?:button|switch)",
    "V-belt": r"(?:v |fan )?belt",
    "Air filter": r"(?:air )?filters?",
    "Compressor oil can": r"oil|tel",
    "Forklift battery": r"batter(?:y|ies)|batry|betri",
    "Forklift tyre": r"tyre",
    "Brake shoe set": r"brakes?(?: shoes?)?",
    "Horn": r"horns?",
    "Headlight": r"head ?lights?|lights?",
    "AC filter": r"(?:ac )?filters?",
    "Fan capacitor": r"capacitors?|condenser",
    "MCB": r"mcbs?|breakers?",
    "Contactor": r"contactors?",
    "Indicator lamp": r"indicators?|(?:indicator )?(?:lamp|light|bulb)s?",
    "Sealing heater": r"(?:sealing )?heaters?|heating (?:element|rod|coil)|element",
    "Cutting blade": r"(?:cutting )?blades?|cutter",
    "Photo sensor": r"(?:photo )?sensors?",
    "Safety valve": r"(?:safety )?valves?",
    "Water level glass": r"(?:water )?(?:level |gauge )?glass",
    "Burner nozzle": r"(?:burner )?nozzles?",
}
PART_NEEDED = (rf"{DAMAGED}|{NEW_ONE}|leak\w*|tapak\w*|dead|fused?|burnt|jal gay\w*|khatam|"
               rf"finished|not work\w*|kaam nahi|due|top up|dal\w*")

NUMBERS = {"ek": 1, "one": 1, "do": 2, "dono": 2, "two": 2, "both": 2, "teen": 3, "three": 3,
           "char": 4, "chaar": 4, "four": 4, "paanch": 5, "panch": 5, "five": 5, "six": 6}
# "karwa do tyre" means "please do it, tyre", not two tyres.
VERB_BEFORE_DO = r"kar|karwa|karva|de|bhej|bhejwa|laga|lagwa|badal|dila|dikha|bata"

HINGLISH = (r"hai|hain|nahi|ka|ki|ke|ko|se|wala|wale|wali|gaya|gayi|gaye|raha|rahi|rahe|karo|"
            r"kar|karna|karni|karwa|aur|bhai|jaldi|dekh|lo|kya|koi|kisi|abhi|bahut|mera|chal|"
            r"band|kharab|awaz|pani|ho|par|pe|aao|bhejo|wahan|yahan")
