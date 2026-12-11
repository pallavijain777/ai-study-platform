"""The workplace sample: security training built from the policy of Larkfield Supplies, a made-up company."""
from agent_learn_api.samples.tree import node

NAME = "Security Onboarding"
S, P, D, V, I = "Passwords and sign-in", "Phishing", "Handling data", "Devices and travel", "Reporting incidents"

FILENAME = "larkfield-information-security-policy.pdf"
DOCUMENT_TITLE = "Information Security Policy"
DOCUMENT = f"""Larkfield Supplies. Larkfield is a made-up company, and this policy is an example for this demo.

## About this policy
This policy applies to everyone who works for Larkfield, including contractors and temporary staff. New starters complete the security course within **14 days** of joining and repeat it every **12 months**. The pass mark is **80%**.

## {S}
- Passwords must be at least **14 characters** long. Three or more unrelated words work well.
- Use a different password for every account, and never reuse a work password at home.
- Store passwords only in the company password manager. Don't keep them in a browser, spreadsheet or chat.
- Passwords don't expire. Change one only if it may have been seen or stolen.
- Two-step sign-in is switched on for every account. Approve a sign-in request only if you have just signed in yourself. If you haven't, decline it and report it, because someone may have your password.
- Never share a password. The IT team will never ask for one.

## {P}
- Warning signs include pressure to act fast, unexpected attachments, a sender address that is slightly wrong, and requests for gift cards or new bank details.
- Use the **Report** button in your email app. Don't reply, and don't forward the message to colleagues.
- If you clicked a link or opened a file, call the security desk within **15 minutes**. Disconnect from the network, but leave the computer switched on so the team can investigate.
- Before changing a supplier's bank details, call the supplier on the number we already hold, never the one in the message. A second person in Finance must then approve the change.
- We send practice phishing emails every three months. Anyone who clicks takes a 10-minute refresher. It is not a disciplinary matter.

## {D}
- Information has one of three labels: **Public**, **Internal** or **Confidential**. Treat anything without a label as Internal.
- Customer records, payroll and contracts are always Confidential.
- Share Confidential files only through the company file share, with named people. Links stop working after **30 days**. Never send these files as email attachments or through a personal account.
- Use only AI tools on the approved list, and never paste Confidential information into a public AI tool.
- Delete customer records **24 months** after the customer's last order.
- Put printed Confidential pages in the locked shredding bins, never in general recycling.

## {V}
- Lock your screen whenever you step away. It also locks by itself after **5 minutes**.
- Install updates within **7 days** of being asked.
- On public Wi-Fi, always connect through the company VPN. Your phone's hotspot is a safer choice.
- Use only encrypted USB drives issued by IT. Hand any drive you find to the security desk without plugging it in.
- Keep laptops in hand luggage when you travel, and never leave one in a parked car.
- Work devices are for you only. Family and friends must not use them.

## {I}
- Report a lost or stolen device within **1 hour**, at any time of day, so IT can lock and wipe it.
- Report anything else that looks wrong on the same working day.
- Call the security desk on **extension 4400**. Don't use email for something urgent.
- Say what happened, when it happened, which device or data is involved and what you have done so far.
- Don't investigate, delete anything or try to fix it yourself. That can destroy evidence.
- Nobody is disciplined for an honest mistake that they report promptly.
- The security team decides within **24 hours** whether customers or regulators must be told. Don't contact them yourself.
"""

# title, days ago, marks (1 = right), then questions: topic, difficulty, question, correct answer, wrong answers, explanation
QUIZZES = [
    ("First-week check", 11, "11010", [
        (S, "easy", "What is the shortest password Larkfield allows?", "14 characters", ["8 characters", "10 characters", "20 characters"], "The policy asks for at least 14 characters. Three or more unrelated words work well."),
        (P, "easy", "You receive a suspicious email. What should you do?", "Use the Report button", ["Forward it to your team as a warning", "Reply to ask who sent it", "Delete it and say nothing"], "The Report button sends it to the security team. Forwarding it puts colleagues at risk."),
        (D, "easy", "A file has no label. How should you treat it?", "As Internal", ["As Public", "As Confidential", "However you think best"], "Anything without a label counts as Internal until someone labels it."),
        (V, "easy", "When should you lock your screen?", "Whenever you step away", ["Only at the end of the day", "Only outside the office", "Only when visitors are present"], "The automatic lock after 5 minutes is a backup, not a replacement."),
        (I, "easy", "Who do you call about an urgent security problem?", "The security desk on extension 4400", ["Your bank", "The police, before anyone else", "The customer involved"], "The security desk handles every incident. Don't use email when it's urgent."),
    ]),
    ("Email and data", 6, "10010", [
        (S, "medium", "A sign-in request appears on your phone, but you aren't signing in. What should you do?", "Decline it and report it", ["Approve it to clear it", "Ignore it until tomorrow", "Restart your phone"], "Someone may have your password. Declining keeps them out, and reporting lets the team act."),
        (P, "medium", "A supplier emails new bank details. What is the first step?", "Call them on the number we already hold", ["Reply and ask them to confirm", "Call the number in the email", "Make a small test payment"], "A number or address in the message could belong to the fraudster."),
        (D, "medium", "How should you share a customer list with a colleague?", "Through the company file share", ["As an email attachment", "From your personal cloud account", "In a public AI tool"], "Customer records are Confidential, so they go only through the file share, to named people."),
        (V, "medium", "You must work on café Wi-Fi. What does the policy require?", "The company VPN", ["A private browser window", "A shorter working session", "Permission from the café"], "The VPN protects the connection. Your phone's hotspot is a safer choice still."),
        (I, "medium", "How quickly must you report a stolen laptop?", "Within 1 hour", ["By the end of the week", "Within 24 hours", "On the next working day"], "Report it at any time of day, so IT can lock and wipe it quickly."),
    ]),
    ("Everyday situations", 2, "11011", [
        (S, "medium", "Where should you keep your work passwords?", "In the company password manager", ["In your browser", "In a locked spreadsheet", "In a chat message to yourself"], "The password manager is the only approved place."),
        (P, "medium", "After clicking a phishing link, why leave the computer switched on?", "So the security team can investigate", ["So updates can finish", "So the email can be recalled", "So the battery stays charged"], "Disconnect it from the network, but switching it off can lose evidence."),
        (D, "medium", "When must a customer's records be deleted?", "24 months after their last order", ["30 days after their last order", "12 months after they first joined", "Never"], "Keeping personal data longer than needed adds risk."),
        (V, "medium", "You find a USB drive in the car park. What should you do?", "Give it to the security desk", ["Plug it in to find the owner", "Take it home to check it", "Leave it at reception with a note"], "A found drive can carry harmful software, so never plug it in."),
        (I, "medium", "What happens if you promptly report your own honest mistake?", "You are not disciplined for it", ["You lose access for a month", "You get a formal warning", "You repeat the course alone"], "Fast, honest reports limit the damage, so the policy protects people who make them."),
    ]),
]

BANK = [
    (D, "easy", "Which of these is always Confidential?", "Payroll", ["The company website", "A published brochure", "The office address"], "Customer records, payroll and contracts are always Confidential."),
    (D, "easy", "Where do printed Confidential pages go when you no longer need them?", "The locked shredding bins", ["General recycling", "Your desk drawer", "Any office bin"], "General recycling can be read by anyone who handles it."),
    (D, "easy", "What must you never paste into a public AI tool?", "Confidential information", ["A published press release", "A general knowledge question", "Text from our website"], "Use only approved AI tools, and keep Confidential information out of public ones."),
    (D, "medium", "How long does a file share link to a Confidential file work?", "30 days", ["7 days", "90 days", "12 months"], "Links stop working after 30 days, so old access doesn't build up."),
    (D, "medium", "Who can you share a Confidential file with on the file share?", "Named people only", ["Anyone with the link", "The whole company", "Any supplier"], "Naming each person keeps control over who can open it."),
    (I, "easy", "Something looks wrong, but it isn't urgent. When should you report it?", "The same working day", ["At the next team meeting", "Within a month", "Only if it happens again"], "Small signs are often the first clue to a larger problem."),
    (I, "easy", "Why shouldn't you try to fix an incident yourself?", "You could destroy evidence", ["It would use up your leave", "It is the customer's job", "It would break the VPN"], "The security team needs to see what happened before anything changes."),
    (I, "medium", "Who decides whether customers must be told about an incident?", "The security team", ["The person who found it", "The sales team", "The first customer to ask"], "The team decides within 24 hours. Don't contact customers or regulators yourself."),
    (I, "medium", "Which detail should you give when you report an incident?", "What you have done so far", ["Who you think is to blame", "Your password", "Your home address"], "Also say what happened, when, and which device or data is involved."),
    (P, "easy", "Which of these is a warning sign of phishing?", "Pressure to act fast", ["A greeting with your name", "A company logo", "A short message"], "Attackers create urgency so that people don't stop to check."),
    (P, "medium", "How soon must you call the security desk after clicking a phishing link?", "Within 15 minutes", ["Within 1 hour", "The same day", "Within 24 hours"], "A quick call gives the team the best chance to block the attacker."),
    (P, "hard", "You have confirmed a supplier's new bank details by phone. What must happen next?", "A second person in Finance approves", ["You update them straight away", "The supplier emails again", "IT resets your password"], "Two checks by two people stop most payment fraud."),
    (S, "hard", "When should you change a work password?", "When it may have been seen or stolen", ["Every 30 days", "Every 12 months", "Each time you update your laptop"], "Passwords don't expire at Larkfield. Change one only when it may be at risk."),
    (S, "hard", "Someone from IT calls and asks for your password to fix a fault. What is true?", "IT never asks for passwords", ["It's fine if they know your name", "It's fine if you change it later", "It's fine on an office phone"], "Treat any request for your password as an attack, and report it."),
    (V, "hard", "You are flying with your work laptop. Where should it go?", "In your hand luggage", ["In your checked bag", "In the hire car while you eat", "In a friend's suitcase"], "Keep it with you. Never check it in or leave it in a parked car."),
    (V, "hard", "Your laptop asks you to install an update. How long do you have?", "7 days", ["24 hours", "30 days", "Until it next restarts"], "Updates fix known weaknesses, so install them within 7 days."),
]

NOTES_TITLE = "Security essentials for new starters"
NOTES = f"""Complete this course within **14 days** of joining. The pass mark is **80%**, and you repeat it every 12 months.

## {S}
Use at least **14 characters** and a different password for every account. Keep them all in the **company password manager**.

Approve a sign-in request only if you have just signed in. If you haven't, **decline it and report it**. IT will never ask for your password.

## {P}
Look for pressure to act fast, unexpected attachments, a sender address that is slightly wrong, and requests for gift cards or new bank details.

- **Suspicious email:** use the Report button. Don't reply or forward it.
- **You clicked:** call the security desk within **15 minutes**, disconnect from the network and leave the computer on.
- **New bank details:** call the supplier on the number we already hold, then get a second approval in Finance.

## {D}
Every file is **Public**, **Internal** or **Confidential**. No label means Internal. Customer records, payroll and contracts are always Confidential.

- Share Confidential files only through the company file share, with named people. Links last **30 days**.
- Never paste Confidential information into a public AI tool.
- Delete customer records **24 months** after the last order.

## {V}
- Lock your screen whenever you step away.
- Install updates within **7 days**.
- Use the company VPN on public Wi-Fi, or your phone's hotspot.
- Use only USB drives issued by IT.
- Keep your laptop in hand luggage, and never leave it in a parked car.

## {I}
Call the security desk on **extension 4400**.

- **Lost or stolen device:** within **1 hour**, day or night
- **Phishing click:** within **15 minutes**
- **Anything else:** the same working day

Say what happened, when, what is involved and what you have done. Don't try to fix it yourself. Nobody is disciplined for an honest mistake that they report promptly.
"""

CARDS_TITLE = "Security rules to remember"
CARDS = [
    (S, "Minimum password length", "14 characters. Three or more unrelated words work well."),
    (S, "A sign-in request appears that you didn't start. What do you do?", "Decline it and report it. Someone may have your password."),
    (P, "Four warning signs of phishing", "Pressure to act fast, unexpected attachments, a slightly wrong sender address, and requests for gift cards or new bank details."),
    (P, "You clicked a phishing link. What are the three steps?", "Call the security desk within 15 minutes, disconnect from the network and leave the computer switched on."),
    (P, "How do you check a supplier's new bank details?", "Call the number we already hold, then have a second person in Finance approve the change."),
    (D, "The three information labels", "Public, Internal and Confidential. No label means Internal."),
    (D, "What is always Confidential?", "Customer records, payroll and contracts."),
    (D, "When are customer records deleted?", "24 months after the customer's last order."),
    (V, "Public Wi-Fi", "Always use the company VPN. Your phone's hotspot is a safer choice."),
    (V, "You find a USB drive. What do you do?", "Hand it to the security desk without plugging it in."),
    (I, "Lost or stolen device", "Report it within 1 hour, at any time of day, on extension 4400."),
    (I, "What do you say when you report an incident?", "What happened, when, which device or data is involved and what you have done so far."),
]

MAP = node(
    "Security Onboarding",
    node(S, "14 characters or more", "Use the password manager", "Decline unexpected requests"),
    node(P, "Use the Report button", "Call within 15 minutes", node("New bank details", "Call the known number", "Second approval")),
    node(D, node("Labels", "Public", "Internal", "Confidential"), "Share through file share", "No public AI tools"),
    node(V, "Lock your screen", "Update within 7 days", "VPN on public Wi-Fi"),
    node(I, "Extension 4400", "Lost device: 1 hour", "Don't fix it yourself"),
)
