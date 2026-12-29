"""Hand-read labels for the Splitwise analysis. Every id below was read in full by the analyst (Claude) and every quote pattern is checked to be verbatim
in the review when the analysis is built. Anything not listed here is 'Not stated' for settling speed.

BEHAVIOUR: id -> (class, basis, reason, quote_pattern)
   class  : "Settles quickly" | "Stays open"
   basis  : "Stated" (the writer describes their own group) | "Signalled" (a general statement about how people or groups behave)
"""
FAST, OPEN = "Settles quickly", "Stays open"

BEHAVIOUR = {
    # ---- Stays open, stated about their own group
    "GP-0671": (OPEN, "Stated", "small amounts are not claimed and pile up", r"we tend to not care about the small changes that they owe us[^.]*\."),
    "GP-0189": (OPEN, "Stated", "forget to collect and to pay", r"We often forget to take our money and give others\."),
    "GP-0326": (OPEN, "Stated", "a long-standing debt", r"my long standing debt which someone owed me"),
    "GP-1321": (OPEN, "Stated", "loses money because chasing is hard", r"I've lost out on so much money because I'm bad at chasing up with people to pay me"),
    "GP-1712": (OPEN, "Stated", "balances left open for years", r"I have several where people still owe me a little amount"),
    "GP-1698": (OPEN, "Stated", "takes weeks to settle after trips", r"It usually takes weeks to settle up on these trips\."),
    "GP-1804": (OPEN, "Stated", "payments from a changing group are always owed", r"I was having issues collecting payments on a weekly basis from a dynamic group of friends\."),
    "YT-0026": (OPEN, "Stated", "partners never settle, just keep paying for each other", r"never settle debt but just continue to pay for each other"),
    "YT-0027": (OPEN, "Stated", "chooses not to settle, expects it to even out", r"I don't want to settle any debts I have right away"),
    "YT-0028": (OPEN, "Stated", "plans weekly, in practice every other week", r"settle up weekly, but it often turns out to be every other week"),
    "YT-0044": (OPEN, "Stated", "avoids confrontation and lets the bill go", r"I don.t particularly like confrontation so I just forget about the bill\."),
    "YT-0050": (OPEN, "Stated", "people never pay or intend to pay", r"I've had people never pay or even intend to pay me back\."),
    "YT-0015": (OPEN, "Stated", "company reimbursement arrives a month later", r"tying up of money in my budget awaiting payback[^.]*\."),
    "YT-0089": (OPEN, "Stated", "some friends never pay each other back", r"never pay their friends back"),
    "GP-1440": (OPEN, "Stated", "repayment is not expected to be immediate", r"repayments possibly not happening immediately"),
    "GP-1312": (OPEN, "Stated", "a group member does not pay back", r"difficult when people like .{1,40} don't pay back"),
    "GP-1791": (OPEN, "Stated", "friends forget to pay up", r"who conveniently forget to pay up"),
    # ---- Stays open, general statements
    "GP-0140": (OPEN, "Signalled", "people who do not pay on time", r"people who don't pay money on time"),
    "GP-0483": (OPEN, "Signalled", "people dislike asking, so balances wait", r"Some people don't like asking money because they think it could spoil relations"),
    "GP-0947": (OPEN, "Signalled", "people avoid seeing what they owe", r"people don't like to see that they owe someone"),
    "GP-0786": (OPEN, "Signalled", "stubborn friends do not give money", r"Stubborn friends don't give money"),
    "GP-1310": (OPEN, "Signalled", "people not comfortable asking for money back", r"people who dont feel comfortable asking for their money back"),
    "GP-1498": (OPEN, "Signalled", "friends forget and the lender does not want to bother them", r"nudge friends that forgot to pay you"),
    "GP-0712": (OPEN, "Signalled", "slow payers need friendly reminders", r"reminders coming for the slow payers"),
    "GP-2179": (OPEN, "Signalled", "collecting after the trip is awkward", r"awkwardness of .collecting. later after the trip had ended"),
    "GP-1054": (OPEN, "Signalled", "reminding someone they owe is an awful situation", r"takes away the awful situation of reminding someone they o\w+"),
    "GP-1694": (OPEN, "Signalled", "asking people to pay you back is awkward", r"takes the awkwardness out of asking people to pay you back"),
    "GP-1242": (OPEN, "Signalled", "people feel bad asking for money", r"you don't have to feel bad asking for money"),
    "GP-1203": (OPEN, "Signalled", "saying 'you owe me' out loud is awkward", r"No one has to say .hey, you owe me"),
    "GP-2299": (OPEN, "Signalled", "reminders about who owes whom cause anxiety", r"avoids the anxiety and awkward reminders of who owes whom"),
    "YT-0106": (OPEN, "Signalled", "roommates who do not pay up", r"Bad roommates are a nightmare especially if they don.t pay up"),
    "YT-0110": (OPEN, "Signalled", "the person who paid has to chase the others", r"having to chase down the others"),
    "AR-0002": (OPEN, "Signalled", "unpaid bills end friendships", r"Friendships have ended over unpaid electricity bills"),
    "AR-0005": (OPEN, "Signalled", "someone is consistently late with their share", r"If someone is consistently late, have a calm one-on-one conversation[^.]*\."),
    "AR-0006": (OPEN, "Signalled", "one person pays and then chases everyone", r"one person usually ends up paying for everything and chasing everyone else for their share"),
    "AR-0039": (OPEN, "Signalled", "roommates avoid conversations and ignore reminders", r"delaying messages or ignoring reminders"),
    "AR-0040": (OPEN, "Signalled", "roommates procrastinate on bills", r"They procrastinate, not realising the impact on others"),
    "AR-0044": (OPEN, "Signalled", "a roommate delays shared bills", r"delays shared bills"),
    "AR-0034": (OPEN, "Signalled", "someone pays first and others settle later", r"someone always pays first, expecting others to settle later"),
    # ---- Settles quickly
    "GP-1682": (FAST, "Stated", "settled with a few transfers at the end of the trip", r"at the end of the trip there were a couple of etransfers to settle up"),
    "GP-1778": (FAST, "Stated", "settled every month", r"settle up expenses at the end of every month"),
    "GP-2103": (FAST, "Stated", "settled in one go at the end", r"we just settled it all up in the end"),
    "GP-2303": (FAST, "Stated", "settled soon after a long trip", r"easily settled up afterwards"),
    "GP-1920": (FAST, "Stated", "settled at the end of the trip", r"settle up any balance at the end"),
    "GP-2027": (FAST, "Stated", "settled at the end of the trip", r"settle up with friends at the end of the trip"),
    "GP-2135": (FAST, "Stated", "paid at the end of the trip, nobody forgets", r"Easiest way to pay at the end of the trip"),
    "GP-1243": (FAST, "Stated", "settled at the end of the trip", r"at the end of the trip, under .settle up,. it gives you direct access to venmo"),
    "GP-2054": (FAST, "Signalled", "paying friends quickly", r"super speedy way to set up and pay friends/family quickly"),
}

# ---- added 28 Dec: more settling-speed texts found by reading every strong-pattern candidate in the corpus
BEHAVIOUR.update({
    'AR-0001': (OPEN, 'Signalled', 'a roommate leaves a shared bill unpaid for weeks', 'why Riya hasn.t paid her share of the Wi-Fi bill in six weeks'),
    'AR-0035': (OPEN, 'Signalled', 'roommates delay paying their share', 'When one person delays paying their portion, the financial stress falls on someone else\\.'),
    'AR-0036': (OPEN, 'Signalled', 'roommates delay paying shared bills', 'When someone delays payment, the responsible roommate feels anxious[^.]*\\.'),
    'AR-0038': (OPEN, 'Signalled', 'roommates delay payments, often for emotional reasons', 'Many roommates don.t delay payments intentionally\\.'),
    'AR-0042': (OPEN, 'Signalled', 'some roommates routinely delay paying', 'Those who delay often signal a lack of order in their personal lives\\.'),
    'AR-0045': (OPEN, 'Signalled', 'friends are slow to pay back group expenses', 'The problem\\? Trying to get friends to actually pay you back\\.'),
    'AR-0046': (OPEN, 'Signalled', 'most people who cover a group expense are never fully repaid', '76% of Gen Z consumers who covered a group expense were never fully repaid'),
    'GP-0538': (OPEN, 'Stated', 'debts piled on one person end up as delayed payments', 'simplification of debts by friends that end up in delayed payments[^.]*\\.'),
    'GP-0694': (OPEN, 'Stated', 'recurring rent shows settled but ends up paid late', 'it ends up late'),
    'GP-1120': (OPEN, 'Stated', 'a roommate is not expected to pay right away; it evens out over days', 'He doesn.t have to pay me right away, as it.s expected that I would get that value back somehow'),
    'GP-1265': (FAST, 'Signalled', 'trip groups enter expenses as they go and settle once at the end', 'Each person enters their amounts on the go, then settle up at the end!'),
    'GP-1226': (FAST, 'Signalled', 'trip groups pay each person once at the end of the weekend', 'you only have to pay each person once total at the end of the weekend'),
    'GP-1779': (FAST, 'Stated', 'a trip group settles once at the end of the trip', 'this makes it so easy to settle up at the end'),
    'GP-2055': (FAST, 'Stated', 'a travelling group settles at the end of the trip', 'track shared expenses and settle up at the end'),
    'GP-2133': (FAST, 'Stated', 'a trip group of 11 settled up after the trip', 'our trip with a group of 11 people so easy to settle up after'),
    'GP-2157': (FAST, 'Signalled', 'trip groups record as they go and settle at the end', 'just record what you.ve paid for and settle at the end with the minimum of fuss'),
    'GP-2291': (FAST, 'Signalled', 'trip groups settle once at the end', 'Just put everything in settle up at the end'),
    'GP-2293': (FAST, 'Signalled', 'trip groups enter expenses and settle at the end', 'Everyone enters their expenses and settles up at the end'),
    'GP-2227': (OPEN, 'Stated', 'a payment through the app took almost two weeks to arrive', 'Took almost 2 weeks for Splitwise to make payment to those I owed'),
    'GP-2367': (OPEN, 'Stated', 'a payment through the app took three days to clear', 'waiting three days for money to clear'),
    'GP-1995': (OPEN, 'Stated', 'a payment through the app takes many days to arrive', 'it takes multiple steps and many days for the payee to receive the funds'),
    'GP-1465': (OPEN, 'Signalled', 'people who do not pay back on time', 'people who don.t pay you back on time'),
    'GP-2147': (OPEN, 'Signalled', 'unpaid shares need personal reminders', 'if somebody has not payed their share[^!]*!'),
})

# ---- added 28 Dec (round 2): items from the second YouTube and article collection
BEHAVIOUR.update({
    "AR-0064": (OPEN, "Signalled", "only 28% of people who borrow for shared expenses repay immediately; many take months", r"only 28% of people who borrow for shared expenses say they repay immediately"),
    "AR-0067": (OPEN, "Signalled", "friends say they will pay back and it just delays and delays", r"it just delays and delays"),
    "AR-0065": (OPEN, "Signalled", "people delay, ignore or avoid the money conversation instead of paying", r"a tendency to delay, ignore or withdraw from money conversations"),
    "AR-0087": (OPEN, "Signalled", "each roommate repays on their own schedule, and late ones are chased for weeks", r"you end up chasing the late ones for weeks"),
    "AR-0069": (OPEN, "Stated", "former roommates did not cover their share of house expenses", r"Some former roommates failed to cover their share of house expenses"),
    "AR-0075": (OPEN, "Signalled", "people do not ask for small amounts they are owed", r"they don.t ask for money they.re owed unless it.s over"),
    "AR-0084": (OPEN, "Signalled", "friends often fail to pay back group trip costs", r"left covering expenses when friends fail to pay them back"),
    "YT-0146": (FAST, "Stated", "the group pays the payer straight after leaving the restaurant", r"we immediately Zelle that person right after we walk out the door"),
    "YT-0156": (FAST, "Stated", "friends paid straight after the card was swiped", r"venmoed me for the cost of what they ordered[^.]*immediately after my card was swiped"),
    "YT-0151": (FAST, "Stated", "friends and family pay straight after dinner", r"just pay me instantly after dinner"),
    "YT-0152": (OPEN, "Stated", "friends agreed to pay back but were broke when it was time", r"They all agreed that they would pay me back\. When the time came everyone was broke\."),
    "YT-0155": (OPEN, "Stated", "the payer was short and had to chase people down", r"I was still shorted money and had to chase people down"),
    "YT-0142": (OPEN, "Signalled", "before payment apps, getting money back from friends was slow and hard", r"getting money back from friends felt like pulling teeth"),
})


# ---- who pays first, who settles last (brief question 5); id -> quote pattern (None = opening of the review)
ROLES = {
    "Pays first and collects later": {
        "GP-1507": r"I generally pay for my daughter on my card[^.]*\.",
        "YT-0018": r"I typically pay for everything and they pay me back",
        "YT-0110": r"having to chase down the others",
        "AR-0006": r"one person usually ends up paying for everything and chasing everyone else for their share",
        "AR-0034": r"someone always pays first, expecting others to settle later",
        "GP-2318": r"paying me back later in a lump sum",
        "YT-0041": r"I.ll just pay for the group with my card and they pay me back through banking apps",
        "YT-0080": r"one person usually pays",
        "GP-0337": r"if you want to pay or receive and settle amounts through one guy",
        "GP-0835": r"before starting trip we all have deposit some money to one person",
    },
    "Takes turns paying": {
        "GP-1682": r"took turns paying for dinners, accommodation, groceries, taxis",
        "GP-1242": r"you may take turns paying and settling up at the end",
        "GP-1920": r"able to take turns paying for meals or other travel expenses and settle up any balance at the end",
        "GP-1986": r"it doesn't matter who throws their card down",
        "GP-2103": r"only one of the 6 people involved paid for each expense",
    },
    "Chases or reminds": {
        "GP-1321": r"I've lost out on so much money because I'm bad at chasing up with people to pay me",
        "GP-1804": r"I was having issues collecting payments on a weekly basis from a dynamic group of friends\.",
        "GP-0850": r"I just remind people through the app and so I do not have deal with that akward conversation with friends",
        "GP-1310": r"people who dont feel comfortable asking for their money back",
        "GP-0483": r"Right now if we send the remainder it is as good as we are asking for money\.",
        "AR-0005": r"Set a clear payment deadline[^.]*\.",
        "AR-0054": r"Hey, I would love to do this, but remember you still owe me X dollars",
    },
    "Forgets or puts off paying (own account)": {
        "GP-0189": r"We often forget to take our money and give others\.",
        "YT-0027": r"I don't want to settle any debts I have right away, because I'll buy the next groceries and it'll even out\.",
        "YT-0044": r"I don.t particularly like confrontation so I just forget about the bill\.",
        "YT-0026": r"never settle debt but just continue to pay for each other[^.]*",
        "YT-0028": r"settle up weekly, but it often turns out to be every other week",
    },
    "Prefers everyone pays for their own": {
        "YT-0037": r"I have never split a bill with someone as anything other than they pay for their stuff, I pay for mine\.",
        "YT-0056": r"For us, it's each paying for their own stuff\.",
        "YT-0075": r"just pay for yourself\. That ways there absolutely no admin needed\.",
        "YT-0078": r"Pay for your own\.",
        "YT-0070": r"just pay for your own each time",
    },
}

# ---- what people say to each other, and what they leave unsaid (brief question 7)
TALK = {
    "Avoiding the conversation": {
        "YT-0044": r"I don.t particularly like confrontation so I just forget about the bill\.",
        "GP-1310": r"people who dont feel comfortable asking for their money back",
        "AR-0039": r"avoid conversations about bills\.[^.]*\.",
        "GP-0483": r"Some people don't like asking money because they think it could spoil relations\.",
        "GP-0850": r"I just remind people through the app and so I do not have deal with that akward conversation with friends",
    },
    "Agreeing the rules out loud first": {
        "AR-0005": r"If someone is consistently late, have a calm one-on-one conversation[^.]*\.",
        "AR-0054": r"Hey, I would love to do this, but remember you still owe me X dollars[^.]*\.",
        "AR-0059": r"Set expectations before spending money\.[^.]*\.",
        "AR-0017": r"It is always advisable to chat with your friends about the sharing of expenses before your trip takes off\.",
        "YT-0037": r"Anything else would make me very uncomfortable",
        "YT-0089": r"set a hard boundary that you dont split bills unless its agreed upon beforehand",
    },
    "Letting the app say it so nobody has to": {
        "GP-1054": r"takes away the awful situation of reminding someone they o\w+",
        "GP-1694": r"takes the awkwardness out of asking people to pay you back",
        "GP-1242": r"you don't have to feel bad asking for money",
        "GP-1203": r"a lot less awkward to settle up with friends & family\. No one has to say[^.]*\.",
        "GP-2299": r"avoids the anxiety and awkward reminders of who owes whom",
        "GP-2150": r"helps avoid awkward money talks",
    },
    "Channels people already use": {
        "GP-0189": r"I think reminder should be sent through whatsapp",
        "GP-0382": r"reminders being sent by WhatsApp, Facebook Messenger, Telegram",
        "GP-1480": r"Invitation reminder in the beginning would be better to be connected to WhatsApp",
        "GP-0365": r"Please add Share on whatsapp option",
    },
}

# ---- why people add expenses and what they expect next (brief question 1)
WHY = {
    "To stop remembering and calculating": {
        "GP-0847": r"Really helps when you cant remember who paid for the last round of drinks",
        "GP-0726": r"We always know who owes what and when and also have a record of it\.",
        "GP-2231": r"at the end of the break it calculates who owed who and what",
        "GP-1661": r"No more bits of paper and the headache at the end",
        "GP-2312": r"It removes a level of complexity and annoyance from group trips",
        "AR-0051": r"Remembering every shared expense can be surprisingly difficult\.",
        "AR-0048": r"do you remember how much your roommate owes you for groceries from two weeks ago\?",
    },
    "So everyone can see where they stand": {
        "GP-2094": r"We always knew where we stood\.",
        "GP-1200": r"Completely removes the awkwardness of who owes who what\.",
        "GP-1939": r"maintaining the peace between everyone",
        "GP-2269": r"keeping things fair and transparent without having to constantly discuss money",
        "GP-0968": r"We can see exactly what we owe and no arguments or calculating to do",
    },
    "To avoid arguments and awkward moments": {
        "GP-2132": r"avoid those uncomfortable .whose round is it \?. moments",
        "GP-2285": r"No awkward conversations required\.",
        "GP-2298": r"Takes all awkwardness out of joint expenditure with friend",
        "GP-1679": r"This was a peacemaker and a sanity-saver in the end\.",
        "GP-1291": r"saved many an argument between my wife and I due to money",
    },
    "Pay first, settle up at the end": {
        "GP-1682": r"took turns paying for dinners, accommodation, groceries, taxis",
        "GP-2303": r"One person pays for cars, one buys tickets, one picks up dinners, etc\.",
        "GP-1195": r"easy to keep track of who owed what and give everyone a breakdown at the end of the trip",
        "GP-1675": r"when someone pays for everyone, then we settle up later",
        "GP-0873": r"showing what each member owes every other member of the group at the end of the trip",
    },
    "Expecting a record they can point to": {
        "GP-0493": r"To verify the purchase made by the group member on behalf of the group",
        "GP-2148": r"helps keep track of who owes me money",
        "GP-1650": r"find out who still owes who money at the end",
        "GP-0500": r"I wanted to see what was the debt of a group 1 month ago after a specific payment",
    },
}


# ---- Round 3 (29 Dec): Reddit threads copied by hand. Every piece was read in full; only pieces that say how fast a group settles are listed.
BEHAVIOUR.update({
    # Stays open, stated about their own group
    "RD-0001": (OPEN, "Stated", "most friends pay in weeks or months, a few have not paid in over a year", r"there are a few who havent paid me back in a while \(>1 year\)"),
    "RD-0009": (OPEN, "Stated", "kept paying bills expecting repayment, the amount keeps adding up", r"it keeps adding up, and you never really get the value back"),
    "RD-0012": (OPEN, "Stated", "balances are simplified and only settled about once a quarter", r"Maybe once in a quarter, we settle the leftover balances\."),
    "RD-0021": (OPEN, "Stated", "paid a bill and nobody returned it", r"no one returned it back"),
    "RD-0037": (OPEN, "Stated", "the group says they will pay later", r"others in the group are like we will pay later"),
    "RD-0049": (OPEN, "Stated", "60k of added expenses over three months, flatmates keep putting off settling", r"For the last 3 months, I have added expenses worth of 60k"),
    "RD-0057": (OPEN, "Stated", "a roommate has not repaid for weeks", r"it's been weeks since he has paid the money back"),
    "RD-0059": (OPEN, "Stated", "two close friends never gave the money back", r"two close friends who never gave my money back"),
    "RD-0073": (OPEN, "Stated", "colleagues have not paid for a week", r"they haven't paid me since a week"),
    "RD-0081": (OPEN, "Stated", "debt of over 15k even with a ledger set up", r"cries in 15k\+ debt"),
    "RD-0088": (OPEN, "Stated", "was always chasing friends to be repaid", r"was always behind them to give me back my money"),
    "RD-0093": (OPEN, "Stated", "a friend has stopped paying his share", r"my friend has started not paying me his share"),
    "RD-0100": (OPEN, "Stated", "had to beg for his own money for amounts of 3 to 4 thousand", r"Used to make me beg for my own money literally"),
    "RD-0103": (OPEN, "Stated", "two of four pay on the spot, the third never pays", r"this third friend NEVER pays"),
    "RD-0105": (OPEN, "Stated", "new friends did not pay even after the breakup was sent twice", r"didnt gave their share even after sending breakup twice"),
    "RD-0107": (OPEN, "Stated", "friends do not send their share even when asked", r"they wont even send their share even if i have asked them to"),
    "RD-0114": (OPEN, "Stated", "balances are added on the app but nobody pays up", r"we keep adding and nobody pays up"),
    "RD-0115": (OPEN, "Stated", "most take turns paying, a couple never did", r"most of us take turns and pay, but i noticed a couple who never did"),
    "RD-0125": (OPEN, "Stated", "flatmates owe about 60k and the writer does not ask", r"owe me ~60k\. I don't ask because it feels cheap"),
    "RD-0126": (OPEN, "Stated", "three months after booking, no one has paid into the Splitwise", r"we've had the Splitwise up and running since we booked three months ago and\.\.\. nothing"),
    "RD-0134": (OPEN, "Stated", "paid only the day before flying home", r"the day before we fly home she hands me 500 euro"),
    "RD-0136": (OPEN, "Stated", "one friend is slow to pay", r"We have one friend that is slow to pay"),
    "RD-0140": (OPEN, "Stated", "six housemates pay on time, one always puts it off and pays last minute or late", r"except one person who always puts it off and doesn't pay after being reminded so many times"),
    "RD-0151": (OPEN, "Stated", "a friend has not sent the money after the trip", r"we get back home and they still haven't sent the money"),
    "RD-0156": (OPEN, "Stated", "waited two weeks after a trip, paid a week after asking", r"After waiting 2 weeks after we got back and not even a word from them about the money"),
    "RD-0157": (OPEN, "Stated", "chased friends for months for a hotel share", r"I had to chase them for months for their share of a hotel"),
    "RD-0161": (OPEN, "Stated", "a coworker has owed a small amount for a month", r"my coworker owes me \$6 from a coffee a month ago"),
    "RD-0162": (OPEN, "Stated", "even friends need to be reminded several times", r"I've had to remind them multiple times"),
    # Stays open, general statements
    "RD-0004": (OPEN, "Signalled", "after more than a week people forget and only remember being asked for money", r"Anything more, and they forget all the fun they had and only remember you asking them money"),
    "RD-0013": (OPEN, "Signalled", "with people who do not want to pay the debt keeps rising on the app", r"the debt will keep rising as a number in Splitwise"),
    "RD-0039": (OPEN, "Signalled", "do not expect even friends to pay back immediately", r"don't expect people\(yes, even friends\) will pay you back immediately"),
    "RD-0040": (OPEN, "Signalled", "friends are laid back and often pay later or not at all", r"they might pay you later \(most likely\) or not pay at all"),
    "RD-0061": (OPEN, "Signalled", "a roommate's friend repaid part of 2.5k and the rest is still owed", r"took 2\.5 k but returned 1\.8 the rest is still not returned"),
    "RD-0074": (OPEN, "Signalled", "colleagues pay only after their next salary, if at all", r"You're probably not going to see that money till they get their next salary"),
    "RD-0124": (OPEN, "Signalled", "most repay, some never pay their split", r"some never even pay the split"),
    # Settles quickly, stated about their own group
    "RD-0003": (FAST, "Stated", "money came back within minutes after an urgent message", r"Got the money back within few mins"),
    "RD-0022": (FAST, "Stated", "pays own share within five minutes of the bill", r"I payback my share within 5 mins of bill payment"),
    "RD-0025": (FAST, "Stated", "friends send the money right away because they know they will be asked", r"they got the habit of sending the money right away"),
    "RD-0029": (FAST, "Stated", "everyone pays eagerly, a few pay at month end when salary arrives", r"everyone just pays their share eagerly anyway"),
    "RD-0031": (FAST, "Stated", "the group settles by UPI on the spot before going home", r"we settle it then and there by UPI to him/her, before we head home"),
    "RD-0032": (FAST, "Stated", "most pay back in a day or two, sometimes before the payer gets home", r"Mostly everyone pays back in a day or two"),
    "RD-0035": (FAST, "Stated", "shares sometimes arrive before the payer has paid", r"i sometimes receive my share even before i have actually paid"),
    "RD-0042": (FAST, "Stated", "sometimes forgets to pay for a day or so", r"Sometimes I forget to pay for a day or so"),
    "RD-0044": (FAST, "Stated", "at the end of the trip they send what they owe and repay the first time asked", r"These friends are the ones who gave me back the money they owed the first time I asked for it"),
    "RD-0050": (FAST, "Stated", "settles as soon as the balance crosses 150 rupees", r"Hum toh 150 se upar hote hi settle karlete hai"),
    "RD-0062": (FAST, "Stated", "a house of six settles by the end of each week", r"do it for a week and sit settle by end if week"),
    "RD-0071": (FAST, "Stated", "people pay on the instant or within the agreed time", r"people pay it on the instant or within the stipulated time"),
    "RD-0096": (FAST, "Stated", "a friend paid two days later, after being reminded", r"Paid me 2 days later after I had to straight up mention how they owe me for the food"),
    "RD-0106": (FAST, "Stated", "for big expenses everyone sends their share without being asked", r"whenever there is a big expense everyone contributes to the payment-maker without being asked"),
    "RD-0109": (FAST, "Stated", "sends own share right away or before the payer pays", r"I send my share right away or even before they pay bill"),
    "RD-0112": (FAST, "Stated", "clears the share within a few days", r"so that i can clear it in few days"),
    "RD-0133": (FAST, "Stated", "settles up before the trip begins so the group starts at zero", r"We settle up before the trip begins so that we are at zero at the start of the trip"),
    "RD-0166": (FAST, "Stated", "sends the share right after booking for fixed bookings", r"I use a venmo transfer, right after booking"),
    "RD-0178": (FAST, "Stated", "totals up and evens out in cash at the end of each day", r"total it up at the end of each day and make sure everybody is even with cash"),
    # Settles quickly, general statements
    "RD-0086": (FAST, "Signalled", "in Germany you get a message minutes after lunch about what you owe", r"you'll get a chat 5 minutes after returning to the office, about what you owe"),
})


# ---- Round 3 (29 Dec): Reddit pieces added to the hand-read role, talk and why-add lists
for _k, _v in {
    'RD-0001': r'generally gets forward to pay for the group',
    'RD-0025': r'I am the guy in my group who picks up check everytime it arrives',
    'RD-0029': r'I am the one usually taking care of the bill and then everyone else just pays me',
    'RD-0140': r'I am in charge of the bills: they come out of my account',
    'RD-0151': r'I ended up paying for their part',
    'RD-0103': r'I am usually the one who pays the whole amount',
}.items():
    ROLES['Pays first and collects later'][_k] = _v
for _k, _v in {
    'RD-0108': r"2-3 of us pay and next time we don't",
    'RD-0116': r'everyone takes turns paying',
    'RD-0120': r'each of us wud pay once, the other next and so on',
    'RD-0121': r'each one of us takes turns every time we go out',
    'RD-0178': r'round robin paying for stuff',
}.items():
    ROLES['Takes turns paying'][_k] = _v
for _k, _v in {
    'RD-0069': r"I'll nag the others with stickers on WhatsApp to pay up their share",
    'RD-0088': r'was always behind them to give me back my money',
    'RD-0157': r'I had to chase them for months for their share of a hotel',
    'RD-0058': r'ill remind him but if he doesnt pay by the end of the month ill just deduct that amount from my rent share',
    'RD-0047': r'personally reaching out to the concerned friends that owe me the amount',
}.items():
    ROLES['Chases or reminds'][_k] = _v
for _k, _v in {
    'RD-0042': r'Sometimes I forget to pay for a day or so',
    'RD-0112': r'i ask anyone to cover my share so that i can clear it in few days',
}.items():
    ROLES['Forgets or puts off paying (own account)'][_k] = _v
for _k, _v in {
    'RD-0052': r'never ever pay for someone',
    'RD-0109': r'i never pay bills I let my friends pay it and send em my share',
    'RD-0110': r"I just can't ask someone repeatedly to send me their share",
    'RD-0157': r"They paid up front or they weren't going",
}.items():
    ROLES['Prefers everyone pays for their own'][_k] = _v
for _k, _v in {
    'RD-0125': r"I don't ask because it feels cheap and I'm afraid I'll lose them",
    'RD-0093': r'I feel awkward in reminding him to pay his share for the food',
    'RD-0073': r"Asking them the money right away doesn't feel right",
    'RD-0096': r'Why is asking for your own money so difficult',
    'RD-0001': r'I dont want to look cheap by asking',
}.items():
    TALK['Avoiding the conversation'][_k] = _v
for _k, _v in {
    'RD-0163': r'make a deadline for people to input things they paid for',
    'RD-0143': r'move the house due date a week before the real bill date',
    'RD-0170': r'agree that each will transfer funds immediately after the other person pays',
    'RD-0138': r'Talk about how you want to do it beforehand',
}.items():
    TALK['Agreeing the rules out loud first'][_k] = _v
for _k, _v in {
    'RD-0055': r'WhatsApp msg daal dete hain',
    'RD-0117': r"text the split in the group chat after you've paid",
    'RD-0005': r'just put the message there that guys please clear up the splitwise debts',
    'RD-0091': r'Just drop a text to everyone telling them',
}.items():
    TALK['Channels people already use'][_k] = _v
for _k, _v in {
    'RD-0067': r"It's less awkward when it becomes a habit to track all group expenses in splitwise",
    'RD-0017': r"at least it's a nudging tool",
}.items():
    TALK['Letting the app say it so nobody has to'][_k] = _v
for _k, _v in {
    'RD-0166': r'put it into the splitwise app and settle at the end of the trip',
    'RD-0044': r'At the end of the trip, we send them whatever they say we owe',
    'RD-0178': r'total it up at the end of each day',
}.items():
    WHY['Pay first, settle up at the end'][_k] = _v
for _k, _v in {
    'RD-0067': r"It's less awkward when it becomes a habit",
}.items():
    WHY['To avoid arguments and awkward moments'][_k] = _v
for _k, _v in {
    'RD-0017': r"At least there's a written record of the money owed",
    'RD-0101': r'Small small amounts end up getting big',
}.items():
    WHY['Expecting a record they can point to'][_k] = _v
for _k, _v in {
    'RD-0028': r'who remembers who had how many chicken tikka',
    'RD-0176': r'Everyone makes sure to make a note of every expense',
}.items():
    WHY['To stop remembering and calculating'][_k] = _v
