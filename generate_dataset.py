import csv
import os
import random
from datetime import datetime, timedelta

OUTPUT_DIR = "dataset"
OUTPUT_FILE = os.path.join(OUTPUT_DIR, "cybercrime_complaints.csv")
SAMPLES_PER_CATEGORY = 500
RANDOM_SEED = 42

random.seed(RANDOM_SEED)


CATEGORIES = {
    "Online Financial Fraud": {
        "subcategories": [
            "UPI Fraud", "Credit Card Fraud", "Debit Card Fraud",
            "E-Wallet Scam", "Investment Fraud", "Loan Fraud",
            "Insurance Fraud", "Lottery Scam",
            "Banking Fraud", "EMI Fraud", "QR Code Scam",
            "AePS Fraud (Aadhaar Pay)", "Refund Scam"
        ],
        "templates": [
            "I received a call from someone claiming to be from {bank} bank. They said my account was blocked and asked me to share my OTP. I shared {otp_count} OTPs and Rs. {amount} was debited from my account through {method}.",
            "Someone sent me a link on WhatsApp saying I won a lottery of Rs. {large_amount}. When I clicked the link, it asked for my bank details. After entering them, Rs. {amount} was withdrawn from my {bank} account.",
            "A person contacted me on {social_media} offering high returns on investments. I invested Rs. {amount} through {method}. Initially I received small returns but now they are not responding.",
            "I received an SMS about a KYC update for my {bank} bank account. The link took me to a fake website where I entered my card details. Within minutes, {transaction_count} transactions totaling Rs. {amount} were made.",
            "Someone called pretending to be a {bank} bank manager and said my account will be closed if I don't verify my details. They took my card number, CVV, and OTP. Rs. {amount} was stolen from my account.",
            "I applied for a loan on {platform} and they approved Rs. {large_amount}. But they asked me to first deposit Rs. {amount} as processing fee. After I paid, they stopped responding to my calls.",
            "I got a message saying my UPI ID was selected for a cashback of Rs. {small_amount}. They sent a collect request instead of payment. I approved it thinking I would receive money, but Rs. {amount} was debited.",
            "An online seller on {platform} offered {product} at a very low price. I made the payment of Rs. {amount} via {method}. The product never arrived, and the seller blocked my number.",
            "My {bank} credit card was used for {transaction_count} unauthorized transactions at international merchants. Total unauthorized charges are Rs. {amount}. I had the card in my possession the whole time.",
            "A fake insurance agent called me about a policy maturity from {bank}. They asked me to pay Rs. {amount} as tax to claim Rs. {large_amount}. After paying, I found out no such policy exists.",
            "I was searching for a rental property on {platform} and found a good deal. The owner asked for advance deposit of Rs. {amount} via {method}. The property doesn't exist and the person is unreachable.",
            "I received a call saying I have an unpaid electricity bill of Rs. {small_amount} and my power would be cut off. They sent a link to pay. I entered my card details and Rs. {amount} was deducted.",
            "Someone hacked my {bank} net banking and transferred Rs. {amount} to unknown accounts in {transaction_count} transactions. I did not share my credentials with anyone.",
            "Sir, a QR code was sent to me on WhatsApp from a buyer on OLX who wanted to purchase my old sofa. When I scanned to receive Rs. {small_amount}, instead Rs. {amount} got debited from my {bank} account.",
            "I went to a kirana shop and used Aadhaar enabled payment system (AePS) to withdraw Rs. {small_amount}. The shopkeeper made me put my thumb on the device {otp_count} times and Rs. {amount} was debited without my knowledge.",
            "A person claiming to be from {platform} customer care said my recent order was cancelled and I would get a refund. They guided me to install {app} and walked me through 'refund process'. Rs. {amount} went out of my account instead.",
        ],
        "variables": {
            "bank": ["SBI", "HDFC", "ICICI", "Axis", "PNB", "Kotak", "Bank of Baroda", "Canara Bank", "Union Bank", "IndusInd"],
            "platform": ["OLX", "Facebook Marketplace", "Instagram", "Telegram", "Naukri.com", "Quikr", "Housing.com", "99acres", "Amazon", "Flipkart"],
            "social_media": ["Instagram", "Facebook", "Telegram", "WhatsApp", "Twitter"],
            "method": ["UPI", "Google Pay", "PhonePe", "Paytm", "NEFT", "IMPS", "RTGS", "net banking"],
            "product": ["iPhone 15", "laptop", "gaming console", "gold chain", "camera", "Samsung Galaxy", "MacBook", "furniture", "bike"],
            "app": ["AnyDesk", "TeamViewer", "Quick Support", "Rust Desk"],
            "amount": ["5000", "15000", "25000", "50000", "75000", "100000", "200000", "500000"],
            "large_amount": ["500000", "1000000", "2500000", "5000000", "10000000"],
            "small_amount": ["500", "999", "1500", "2000", "2999"],
            "otp_count": ["2", "3", "4", "5"],
            "transaction_count": ["3", "5", "7", "12", "15"],
        }
    },

    "Cryptocurrency Crime": {
        "subcategories": [
            "Crypto Investment Scam", "Fake Exchange", "Rug Pull",
            "Pig Butchering Scam", "Crypto Phishing Wallet Drainer",
            "Pump and Dump", "Crypto Romance Scam", "Mining Scheme Fraud"
        ],
        "templates": [
            "I was added to a Telegram group called {group} which had {count} members. The admin shared screenshots of huge profits from trading {coin}. I deposited Rs. {amount} on their exchange website and the platform showed {return_percent}% profit. But when I tried to withdraw, they asked for tax of Rs. {large_amount}.",
            "A girl named {name} matched with me on {platform} and we became close over {weeks} weeks. She introduced me to a 'special opportunity' on a crypto trading platform. I invested Rs. {amount} in {coin} and on screen it doubled. Now the website is showing error and her account is deleted.",
            "I connected my MetaMask wallet to a website that claimed to be giving free {coin} airdrop. After I signed the contract, all my {coin} worth Rs. {large_amount} was drained to an unknown address in one transaction.",
            "I bought {coin} tokens worth Rs. {amount} from a new project promoted by an influencer on YouTube. Within {days} days the developer disappeared, the website went offline, and the token price crashed to zero. Classic rug pull.",
            "An online crypto mining platform called {platform_name} promised daily returns of {return_percent}% from cloud mining. I deposited Rs. {amount} from my {bank} account. After {weeks} weeks the dashboard showed earnings but withdrawal requests are pending forever.",
            "I was given a 'sure shot' tip about a small cap coin {coin} pumping. Multiple people in a paid group bought Rs. {amount} worth of it. The price went up briefly and then crashed {return_percent}% in 10 minutes. The group admins had sold their bags.",
            "Someone hacked my Binance/WazirX account and transferred Rs. {large_amount} worth of {coin} to an external wallet in {transaction_count} transactions. I had 2FA enabled but they did a SIM swap on my {telecom} number.",
            "I tried to buy USDT from a person on a P2P exchange. I transferred Rs. {amount} via {method} to his bank account. The seller never released the USDT and the trade is showing 'disputed'.",
            "A fake customer support agent of {platform_name} crypto exchange contacted me after I posted about a withdrawal issue on Twitter. He shared his screen, took my seed phrase pretending to 'verify' and stole {coin} worth Rs. {large_amount} from my wallet.",
            "I downloaded what I thought was the official Trust Wallet app from a Google search ad. After importing my seed phrase, all my holdings worth Rs. {amount} were drained within 30 seconds. The app was a clone.",
        ],
        "variables": {
            "coin": ["Bitcoin", "Ethereum", "Shiba Inu", "Dogecoin", "USDT", "BNB", "Solana", "a new memecoin"],
            "platform": ["Tinder", "Bumble", "Hinge", "Instagram", "WhatsApp"],
            "platform_name": ["CoinPro", "TradeX", "QuantCrypto", "BitVault", "WiseCoin"],
            "group": ["Crypto Crorepati", "Wolves of Wall Street India", "Bitcoin Profit Club", "VIP Trading Tips"],
            "name": ["Sneha", "Priya", "Riya", "Ananya", "Linda", "Jessica"],
            "telecom": ["Jio", "Airtel", "Vi", "BSNL"],
            "bank": ["SBI", "HDFC", "ICICI", "Axis"],
            "method": ["UPI", "IMPS", "NEFT"],
            "amount": ["25000", "50000", "100000", "300000", "500000", "1000000"],
            "large_amount": ["1000000", "2500000", "5000000", "10000000"],
            "count": ["500", "1000", "5000", "10000"],
            "return_percent": ["20", "40", "60", "90"],
            "weeks": ["2", "4", "6", "8"],
            "days": ["3", "7", "15"],
            "transaction_count": ["3", "5", "8"],
        }
    },

    "Matrimonial Fraud": {
        "subcategories": [
            "Fake NRI Groom", "Matrimony Site Catfishing",
            "Dowry Extortion", "Ghosting After Engagement",
            "Fake Documents Fraud", "Marriage Bureau Scam"
        ],
        "templates": [
            "I registered on {site} for marriage. A profile of an NRI from {country} contacted me showing he works in {profession}. After {months} months of video calls, he sent a parcel claiming it had gold and gifts worth Rs. {large_amount}. A 'customs officer' called demanding Rs. {amount} as clearance fee. After paying, both the man and the website profile vanished.",
            "My daughter's marriage was fixed through {site}. The groom's family showed all documents and we paid Rs. {amount} for engagement functions. After taking jewelry and cash gifts at engagement, the boy has stopped picking calls and his profile is deleted.",
            "I matched with a man on {site} who claimed to be a doctor in {country}. We exchanged photos and chatted for {weeks} weeks. He proposed marriage and said he is shifting to India. He kept asking for small amounts for flight, visa, parents medical. Total Rs. {amount} was sent. He has now blocked me everywhere.",
            "A man from {site} married my sister within 2 months of meeting. After marriage, his family started demanding additional dowry of Rs. {amount}. They are now harassing her mentally and threatening to send her back. His Aadhaar and PAN details were fake.",
            "I was contacted on {site} by a woman whose photos and biodata were very impressive. After agreeing to meet, she asked for Rs. {amount} for her mother's surgery. I sent money out of trust. The profile is deleted and the number is switched off.",
            "Marriage bureau {bureau} in {city} took Rs. {amount} as registration and assured premium matches. They are not sharing any genuine profiles. The matches they shared have fake photos taken from Instagram of other people.",
            "Someone created a fake matrimony profile using my photos and personal details on {site}. They are chatting with multiple men, taking money for 'travel to meet' and ruining my reputation. I never registered on any matrimony site.",
            "I am a widow registered on {site}. A man approached saying he is also widower with one child. After {months} months he proposed and I introduced him to family. He took Rs. {amount} for some business emergency and disappeared. His Facebook profile photo was stolen from a Pakistani actor.",
            "Boy's side on {site} confirmed marriage and we did roka ceremony. Gold worth Rs. {amount} was given to the boy. After roka they suddenly demanded a car and Rs. {large_amount} cash. When we refused they broke off and kept the gold.",
        ],
        "variables": {
            "site": ["Shaadi.com", "Jeevansathi", "BharatMatrimony", "Matrimony.com", "a Telegram matrimony group", "a Facebook marriage group"],
            "country": ["USA", "Canada", "UK", "Australia", "Dubai", "Singapore"],
            "profession": ["doctor", "software engineer", "businessman", "army officer", "banker"],
            "bureau": ["Shubh Vivah", "Aasha Marriage Bureau", "Sangam Vivah Kendra", "Aashirwad Matrimony"],
            "city": ["Delhi", "Mumbai", "Pune", "Lucknow", "Jaipur", "Hyderabad"],
            "amount": ["50000", "100000", "200000", "500000", "1000000"],
            "large_amount": ["1000000", "2500000", "5000000"],
            "months": ["2", "3", "4", "6"],
            "weeks": ["3", "4", "6", "8"],
        }
    },

    "Business Email Compromise (BEC)": {
        "subcategories": [
            "CEO Fraud", "Vendor Invoice Fraud", "Payroll Diversion",
            "Domain Spoofing", "Account Takeover BEC",
            "Lawyer Impersonation", "Wire Transfer Fraud"
        ],
        "templates": [
            "Our company {company} received an email that appeared to be from our CEO instructing the finance team to make an urgent wire transfer of Rs. {large_amount} to a new vendor account in {country}. The email header looked legitimate but the sender's domain was 'cornpany' instead of 'company'. The amount has been transferred and the recipient bank confirms the account is now empty.",
            "Our supplier {company} from whom we have been purchasing materials for {years} years sent us a routine invoice. We paid Rs. {large_amount} as usual. Later the supplier called asking why payment is delayed. We discovered their email was hacked and the bank account in the invoice was changed by attackers.",
            "I work in HR at {company}. An email from what appeared to be one of our employees requested that his salary be redirected to a new bank account. I made the change without verification. {months} months later the actual employee found out his salary was being deposited to an unknown account totaling Rs. {amount}.",
            "Our company received a series of emails from someone impersonating our legal counsel about a 'confidential acquisition'. They convinced our CFO to wire Rs. {large_amount} to an escrow account in {country}. The lawyer was real but his email had been compromised for {weeks} weeks.",
            "An attacker registered a domain similar to our company name and sent emails to our clients with new bank details for upcoming payments. {count} clients made payments totaling Rs. {large_amount} to the fraudster before we discovered it.",
            "Our procurement officer's email at {company} was compromised. The attacker monitored conversations with vendors silently for {months} months and then inserted fraudulent invoices with their bank details. Total loss is approximately Rs. {large_amount}.",
            "Someone hacked our finance head's email and used the access to email our accounts team asking for an urgent transfer of Rs. {large_amount} to a 'new partner bank account'. The email even copied our actual internal email signature template.",
            "Our CEO's email account was compromised through a phishing attack. The hackers waited and observed for {weeks} weeks before sending a transfer instruction worth Rs. {large_amount} timed perfectly when the CEO was traveling and could not be reached for verification.",
            "We received a perfectly worded email from a lawyer's office representing an overseas buyer wanting to purchase property from our company. The attorney requested an upfront escrow deposit of Rs. {large_amount} to an account in {country}. The lawyer firm was real but the email was spoofed.",
        ],
        "variables": {
            "company": ["our Pvt Ltd company", "our manufacturing firm", "our IT services company", "our export business", "our pharma firm"],
            "country": ["Hong Kong", "Dubai", "Singapore", "Cyprus", "Cambodia", "Nigeria"],
            "amount": ["500000", "1000000", "2500000", "5000000"],
            "large_amount": ["1000000", "5000000", "10000000", "25000000", "50000000"],
            "count": ["5", "10", "20", "50"],
            "years": ["3", "5", "8", "10"],
            "months": ["2", "3", "6", "8"],
            "weeks": ["2", "4", "6", "8"],
        }
    },

    "Online Job Fraud": {
        "subcategories": [
            "Fake Job Offer", "Work-From-Home Scam", "Task Fraud",
            "Foreign Employment Fraud", "Recruitment Agency Scam",
            "Like-and-Subscribe Task Scam", "Resume Database Scam"
        ],
        "templates": [
            "I applied for a job on {platform} for the role of {role}. I received a call from someone claiming to be HR of {company}. They sent me an offer letter for Rs. {large_amount} per annum. They asked me to deposit Rs. {amount} as registration and document verification fee. After paying, the recruiter stopped responding.",
            "Got a WhatsApp message offering work from home job — like YouTube videos and earn Rs. {small_amount} per task. After {count} tasks they showed earnings in the app. To unlock withdrawal they asked for an 'upgrade' of Rs. {amount}. I paid and they asked for more. Total loss Rs. {amount}.",
            "I was offered a job in {country} as {role} through a consultancy in {city}. They took Rs. {amount} for visa processing and flight booking. The visa was fake and when I reached {country} I was almost forced into a scam call center. I escaped and returned.",
            "Joined a 'rate the hotel and earn' task on Telegram. They added me to a VIP group. After completing initial tasks I got Rs. {small_amount} as proof. Then they started giving 'merge tasks' requiring deposits. I deposited Rs. {amount} chasing my earlier amount and lost everything.",
            "A recruiter on {platform} contacted me with a US-based remote job paying $5000/month. After multiple rounds of fake interviews on Skype, they asked me to purchase equipment worth Rs. {amount} from their 'vendor'. After purchase they ghosted me.",
            "I uploaded my resume on {platform}. Someone called claiming to be from a hiring firm and said they will guarantee me a government job for Rs. {amount}. They sent forged appointment letter with fake stamp. The job didn't exist.",
            "Was offered data entry work-from-home job. They asked for Rs. {small_amount} as security deposit which would be refunded with first salary. I paid and received some documents to type. After {weeks} weeks of work they said my work has 'errors' and forfeited my security and salary.",
            "I joined a 'cryptocurrency arbitrage' work from home task on Telegram. They paid me small amounts initially to gain trust. Then they made me invest Rs. {amount} in fake trades. The investment doubled on screen but withdrawal needs more tax payments.",
        ],
        "variables": {
            "platform": ["Naukri.com", "LinkedIn", "Indeed", "Shine.com", "Monster", "Apna app"],
            "company": ["TCS", "Infosys", "Wipro", "Amazon India", "Flipkart", "Reliance"],
            "role": ["Software Engineer", "Data Entry Operator", "Customer Support", "Digital Marketing Executive", "Accountant"],
            "country": ["Cambodia", "Thailand", "Myanmar", "Laos", "Dubai", "Malaysia"],
            "city": ["Delhi", "Mumbai", "Hyderabad", "Bangalore", "Kochi"],
            "amount": ["10000", "25000", "50000", "100000", "300000"],
            "large_amount": ["800000", "1200000", "2500000", "5000000"],
            "small_amount": ["150", "500", "1000", "2500"],
            "count": ["10", "20", "50", "100"],
            "weeks": ["2", "4", "6", "8"],
        }
    },

    "Child Safety / CSAM Reporting": {
        "subcategories": [
            "CSAM Sharing Online", "Grooming on Social Media",
            "Sextortion of Minor", "Child Exploitation Group",
            "Inappropriate Contact with Child", "Cyberbullying of Minor"
        ],
        "templates": [
            "I am a parent. I discovered that an unknown adult has been chatting with my {age}-year-old child on {platform} for the past {weeks} weeks. They were asking for personal photos and trying to convince my child to video call alone. My child has now refused to use the phone due to fear. We need this account investigated.",
            "I want to report a {platform} group with {count} members where users are sharing and trading child sexual abuse material. I joined while searching for a parenting group and was horrified by the content. Account names and group link have been documented.",
            "My {age}-year-old daughter was tricked into sending a private photo to someone posing as a same-age friend on {platform}. That person is now threatening to share the photo with her school and family unless she sends more photos. Please help us stop this immediately.",
            "I work at a school and have come to know that some senior students are circulating morphed photos of younger students of {age} years on a WhatsApp group. The morphed images are inappropriate. The administration needs cyber cell support to identify and act.",
            "A relative was found to have collected files of child sexual abuse material on his phone. We accidentally discovered this when his phone fell. We want to report this to authorities for investigation and protection of children he may be in contact with.",
            "An anonymous account on {platform} is posting child sexual abuse images and using hashtags that target search engines. The same account has posted {count} times and has {count} followers. The account needs to be taken down and reported to authorities.",
            "My {age}-year-old child was approached on an online game by an adult who slowly built trust over {months} months. The adult asked for photos and offered in-game items in exchange. Logs of the conversation have been preserved. This is grooming.",
            "A school WhatsApp group meant for parents was infiltrated by someone who started sending inappropriate images of children. The group admin removed the user but no one knows their real identity. We want to file a complaint.",
            "I came across a website selling subscriptions to access videos of minors. The website was advertised through pop-up ads on a free streaming site. I want to report this for immediate takedown and investigation.",
            "A YouTube channel is uploading edited videos of children from public events in inappropriate ways. The channel has {count} subscribers. The children's parents are unaware their footage is being used. This needs to be removed and investigated.",
        ],
        "variables": {
            "platform": ["Instagram", "Snapchat", "Telegram", "Discord", "an online game", "WhatsApp"],
            "age": ["8", "10", "12", "13", "14", "15"],
            "count": ["50", "100", "500", "1000", "5000"],
            "weeks": ["2", "3", "4", "6"],
            "months": ["2", "3", "4", "6"],
        }
    },

    "Intellectual Property Theft": {
        "subcategories": [
            "Source Code Theft", "Trademark Misuse", "Trade Secret Leak",
            "Counterfeit Product Listing", "Copyright Infringement",
            "Patent Infringement Online", "Logo and Brand Misuse"
        ],
        "templates": [
            "Our startup spent {years} years developing our core software. A former employee took the entire source code repository when leaving and has launched a competing product with our exact features under a different name. Their product was launched {months} months after he left and the code structure is identical.",
            "Our trademark and logo of {company} is being used by a fake e-commerce site selling counterfeit products. They are confusing our customers and damaging our brand reputation. Over {count} customers have complained about defective products which were not from us.",
            "Our proprietary research data on {field} which took {years} years to compile has been leaked online. We suspect an insider sold it to a competitor for Rs. {large_amount}. Our competitor has launched a product based on our research.",
            "Our patented design for a {product} is being copied and sold on {platform} by sellers from {country}. {count} listings are using our images, design, and technical specifications. We have lost approximately Rs. {large_amount} in sales.",
            "Our copyrighted educational content was uploaded to a torrent site and Telegram channels. Within {weeks} weeks it had been downloaded by {count} people. Our paid subscription model is failing because of this piracy.",
            "Our designer fashion brand's exact designs are being manufactured and sold on Instagram by fake handles using our photos. They are selling at one-third our price and customers think they are buying from us.",
            "We are a small game development studio and our newly released indie game was decompiled and a modified version was uploaded by an unknown developer on Google Play. They have {count} downloads now and are monetizing through ads.",
            "Our company's training videos with our proprietary methodology are being shared on YouTube without permission. The uploader has monetized them and has {count} subscribers. We sent DMCA notices but they re-upload from new accounts.",
            "A book that I wrote and published is being sold as a PDF on {platform} by multiple sellers without my permission. They are selling at one-tenth of the original price. My publisher and I have lost significant royalty.",
            "Our company logo and product images have been used by scammers to set up fake authorized dealer websites. They take advance payment from customers and never deliver. Customers later contact us thinking we are responsible.",
        ],
        "variables": {
            "company": ["our company", "our brand", "our startup", "our business"],
            "field": ["pharmaceutical formulations", "machine learning models", "manufacturing processes", "clinical research", "agricultural science"],
            "product": ["electronic gadget", "kitchen appliance", "industrial machine", "automotive part", "toy"],
            "platform": ["Amazon", "Flipkart", "Meesho", "Indiamart", "Alibaba", "Telegram channels"],
            "country": ["China", "Vietnam", "Bangladesh", "an unknown country"],
            "amount": ["100000", "500000", "1000000"],
            "large_amount": ["1000000", "5000000", "10000000", "50000000"],
            "count": ["100", "500", "1000", "5000", "10000"],
            "years": ["2", "3", "5", "8"],
            "months": ["3", "6", "8", "12"],
            "weeks": ["2", "4", "8"],
        }
    },

    "Identity Theft": {
        "subcategories": [
            "Aadhaar Misuse", "PAN Card Fraud", "Impersonation",
            "Account Takeover", "Document Forgery", "SIM Swap Identity Theft"
        ],
        "templates": [
            "Someone used my Aadhaar number {aadhaar_suffix} to take a loan of Rs. {amount} from {bank} bank. I never applied for any loan. I discovered this when I received a collection notice.",
            "My PAN card details were used to open a fake company and multiple bank accounts. I received income tax notices for transactions worth Rs. {large_amount} that I never made.",
            "Someone created a fake profile using my name and photo on {platform}. They are messaging my friends and family asking for money. Multiple people have been defrauded totaling Rs. {amount}.",
            "My email account on {email_domain} was hacked and the hacker changed my password and recovery options. They are now using it to send fraudulent messages to my contacts and access my linked accounts.",
            "I discovered that someone used my stolen identity documents to get a SIM card from {telecom} in my name. This SIM was then used to receive OTPs and carry out banking fraud worth Rs. {amount}.",
            "My Aadhaar was used to register {count} mobile numbers with {telecom} without my knowledge. These numbers are being used for illegal activities and I received a police notice.",
            "Someone forged my signature and ID documents to sell my property in {city}. The registration was done at the sub-registrar office using fake Aadhaar and PAN with my details.",
            "A loan recovery agent contacted me about a loan of Rs. {amount} from {bank} taken using my identity. My Aadhaar, PAN, and photo were used. I have not taken any such loan.",
            "Someone accessed my {bank} bank account by performing a SIM swap. They got a duplicate SIM issued for my number from {telecom} and used OTPs to transfer Rs. {amount} from my account.",
            "Unauthorized person used my documents to register a company at {city} ROC office. This company is being used for money laundering. I found out when the ED sent me a summon.",
            "My driving license and voter ID copies were misused to open accounts on multiple lending apps. I'm receiving threatening recovery calls for loans I never took, totaling Rs. {amount}.",
        ],
        "variables": {
            "bank": ["SBI", "HDFC", "ICICI", "Axis", "PNB", "Kotak", "Bank of Baroda"],
            "platform": ["Facebook", "Instagram", "LinkedIn", "WhatsApp", "Twitter"],
            "email_domain": ["Gmail", "Yahoo", "Outlook", "Rediffmail"],
            "telecom": ["Jio", "Airtel", "Vi (Vodafone Idea)", "BSNL"],
            "city": ["Mumbai", "Delhi", "Bangalore", "Chennai", "Hyderabad", "Pune", "Kolkata", "Lucknow"],
            "amount": ["50000", "100000", "200000", "500000", "1000000", "2500000"],
            "large_amount": ["1000000", "5000000", "10000000", "25000000"],
            "aadhaar_suffix": ["XXXX-XXXX-4532", "XXXX-XXXX-7891", "XXXX-XXXX-2345", "XXXX-XXXX-6789"],
            "count": ["3", "5", "7", "10", "15"],
        }
    },

    "Phishing / Vishing": {
        "subcategories": [
            "Email Phishing", "SMS Phishing (Smishing)", "Voice Call Scam (Vishing)",
            "Spear Phishing", "Clone Phishing", "Whaling", "Tech Support Scam"
        ],
        "templates": [
            "I received an email that looked exactly like it came from {bank} bank asking me to update my account details urgently. The website looked identical to the real one. I entered my login credentials and lost Rs. {amount}.",
            "Someone called me claiming to be from {authority} and said there was a warrant against me for money laundering. They threatened arrest and asked me to transfer Rs. {amount} to a safe account for verification.",
            "I got an SMS saying my {bank} account was frozen due to suspicious activity. The link in the SMS took me to a fake page where I entered my credentials. Rs. {amount} was stolen within minutes.",
            "A person called claiming to be from {telecom} tech support and said my internet would be disconnected. They asked me to install {app} on my phone for remote access. Then they accessed my banking apps and stole Rs. {amount}.",
            "I received a WhatsApp message from my {relation}'s number saying they were in trouble and needed Rs. {amount} urgently. I transferred the money only to find out later that their WhatsApp was hacked.",
            "An email came saying my {platform} account was compromised and I needed to verify immediately. I clicked the link and entered my password. They used it to access my linked payment methods and spent Rs. {amount}.",
            "I got a call from someone saying they are from the Cyber Crime department. They said my Aadhaar was used in criminal activity and I would be arrested. They made me transfer Rs. {amount} to avoid arrest.",
            "A very professional-looking email from my company's {department} asked me to verify my credentials on a portal. It was a spear phishing attack. My corporate account was compromised and confidential data was stolen.",
            "I received a call saying I had a parcel stuck at customs with illegal items. They transferred me to a fake police officer who asked me to pay Rs. {amount} as fine via {method} to avoid arrest.",
            "Someone sent me a fake {bank} customer care number through Google search results. When I called for help with a failed transaction, they asked for my card details and OTP and stole Rs. {amount}.",
            "I got an email saying my income tax refund of Rs. {small_amount} was pending. The link asked for my bank details and card information. Immediately Rs. {amount} was deducted through multiple transactions.",
            "A caller posing as a {authority} officer said my bank account was linked to drug trafficking. They made me stay on the call for {hours} hours while making me transfer Rs. {amount} to clear my name.",
            "I received an SMS from what appeared to be India Post about a failed delivery. The link asked for Rs. {small_amount} as redelivery charge. After entering my card details, Rs. {amount} was stolen.",
            "A person called saying they are from Microsoft Tech Support and my Windows license is about to expire. They installed remote access and showed me 'fake errors'. Then they accessed my net banking and stole Rs. {amount}.",
        ],
        "variables": {
            "bank": ["SBI", "HDFC", "ICICI", "Axis", "PNB", "Kotak", "RBI"],
            "authority": ["CBI", "Income Tax Department", "Mumbai Police", "RBI", "Customs Department", "Narcotics Bureau", "TRAI"],
            "telecom": ["Jio", "Airtel", "Vi", "BSNL", "Microsoft"],
            "platform": ["Amazon", "Netflix", "Apple", "Google", "PayPal", "Flipkart"],
            "app": ["AnyDesk", "TeamViewer", "Quick Support", "an unknown APK"],
            "relation": ["boss", "father", "mother", "friend", "brother", "colleague"],
            "department": ["HR", "IT Security", "Finance", "Admin"],
            "method": ["UPI", "Google Pay", "NEFT", "cryptocurrency"],
            "amount": ["25000", "50000", "100000", "300000", "500000", "1000000", "2500000"],
            "small_amount": ["25", "50", "100", "199"],
            "hours": ["3", "5", "8", "12"],
        }
    },

    "Hacking / Unauthorized Access": {
        "subcategories": [
            "Email Hacking", "Social Media Hacking", "Website Hacking",
            "Database Breach", "WiFi Intrusion", "Server Compromise"
        ],
        "templates": [
            "My {platform} account was hacked and the attacker changed my password and linked email. They posted inappropriate content and sent messages to my {count} followers. I cannot recover my account.",
            "Our company website {domain} was hacked and defaced with {content}. The hackers also gained access to our customer database containing {count} records of personal information.",
            "Someone gained unauthorized access to my email and forwarded all my emails to an unknown address for the past {months} months. They read my personal conversations and financial documents.",
            "My company's server was compromised through a vulnerability in {software}. The attackers had access for {months} months and exfiltrated {data_size} of sensitive business data.",
            "I found that someone hacked into my home WiFi network and was using it to conduct illegal activities. My IP address was flagged by the ISP for downloading illegal content.",
            "My {platform} account was hacked and used to send phishing links to all my contacts. Over {count} people clicked on the links. The attacker also stole my saved payment information.",
            "Our organization's {system} system was breached. The attacker used {method} to gain initial access and then moved laterally across our network accessing {count} systems.",
            "Someone hacked my CCTV cameras at home and was watching the live feed remotely. I found this when I noticed the camera moving on its own and unknown devices connected to my network.",
            "My {bank} net banking was accessed from an unknown device in {city}. The hacker changed my beneficiary list and initiated {count} transfers totaling Rs. {amount}.",
            "A hacker broke into my business email and sent fake invoices to {count} of our clients. The clients paid to the hacker's account. Total loss is approximately Rs. {amount}.",
            "My computer was remotely accessed after I installed {software}. The hacker took screenshots, stole files, and installed a keylogger that captured all my passwords and banking credentials.",
            "Our web application was attacked using SQL injection and the attacker dumped our entire user database containing {count} user records including emails, passwords, and phone numbers.",
        ],
        "variables": {
            "platform": ["Instagram", "Facebook", "Twitter", "LinkedIn", "Gmail", "Snapchat", "YouTube"],
            "domain": ["www.example.com", "our e-commerce site", "our company portal", "our internal dashboard"],
            "bank": ["SBI", "HDFC", "ICICI", "Axis"],
            "software": ["outdated WordPress", "unpatched Apache", "an old VPN", "pirated software", "a malicious plugin"],
            "system": ["ERP", "CRM", "HR management", "inventory", "email"],
            "method": ["brute force", "social engineering", "a zero-day exploit", "credential stuffing", "phishing"],
            "content": ["political messages", "defamatory content", "propaganda", "competitor advertisements"],
            "city": ["Nigeria", "Russia", "China", "unknown location", "Romania"],
            "count": ["50", "200", "500", "1000", "5000", "10000", "50000"],
            "months": ["2", "3", "4", "6", "12"],
            "data_size": ["5GB", "50GB", "200GB", "1TB"],
            "amount": ["100000", "500000", "1000000", "5000000", "10000000"],
        }
    },

    "Ransomware / Malware": {
        "subcategories": [
            "Ransomware Attack", "Trojan", "Spyware", "Adware",
            "Cryptojacking", "Worm", "Rootkit", "Banking Malware"
        ],
        "templates": [
            "All files on my computer and connected drives are encrypted. A message on screen says I need to pay {crypto_amount} Bitcoin to get the decryption key. The ransomware is called {ransomware}. I have important {data_type} files locked.",
            "Our company's entire network of {count} computers was hit by ransomware. All files are encrypted with {extension} extension. They are demanding Rs. {amount} in cryptocurrency. Our business is completely halted.",
            "I downloaded {software} from the internet and it installed malware on my computer. It's sending spam emails from my account, recording my keystrokes, and my computer is extremely slow.",
            "My phone has been infected with spyware. Someone is monitoring my calls, messages, location, and camera remotely. I suspect my {relation} installed {spyware} on my phone without my consent.",
            "Our hospital's systems were attacked by ransomware and all patient records are encrypted. We cannot access any medical history, prescriptions, or appointment data for our {count} patients. Ransom demand is {crypto_amount} Bitcoin.",
            "After opening an email attachment labeled as {attachment}, all my office documents, photos, and databases got encrypted. The ransom note asks for payment in {crypto} within {days} days or files will be deleted.",
            "My computer is mining cryptocurrency without my knowledge. CPU usage is constantly at 100% and my electricity bill has increased significantly. I suspect cryptojacking malware from visiting {website}.",
            "A malware infected our company's accounting software and has been silently modifying invoice amounts for the past {months} months. We have lost approximately Rs. {amount} due to manipulated transactions.",
            "I received a USB drive as a promotional gift at a {event}. When I plugged it in, it installed ransomware that encrypted all my research data of {years} years. They want {crypto_amount} Bitcoin.",
            "Our school's network was infected with ransomware through a compromised {entry_point}. All student records, exam results, and administrative files for {count} students are locked. Demanding Rs. {amount}.",
            "My Android phone got infected after downloading an app from {source}. It is showing constant popup ads, draining battery, and I suspect it is stealing my personal data and banking credentials.",
            "Trojan malware was found on our server that created a backdoor. Attackers have been using it for {months} months to steal data. Our forensic analysis shows {data_size} of data was exfiltrated.",
        ],
        "variables": {
            "ransomware": ["LockBit", "WannaCry", "REvil", "Conti", "BlackCat", "STOP/Djvu"],
            "extension": [".locked", ".encrypted", ".crypt", ".WNCRY", ".dharma", ".lockbit"],
            "software": ["a cracked version of Photoshop", "a free PDF converter", "a game hack tool", "a pirated MS Office"],
            "spyware": ["Pegasus-like software", "stalkerware", "a spy app", "mSpy"],
            "crypto": ["Bitcoin", "Monero", "Ethereum"],
            "crypto_amount": ["0.5", "1", "2", "5", "10"],
            "attachment": ["Invoice.pdf.exe", "Resume.docx", "Payment_Receipt.xlsx", "COVID_Update.pdf"],
            "website": ["a torrent site", "a free streaming site", "a suspicious download portal"],
            "source": ["a third-party app store", "a WhatsApp link", "an unknown website", "a Telegram channel"],
            "entry_point": ["teacher's email", "admin computer", "student WiFi", "vendor laptop"],
            "event": ["tech conference", "trade fair", "college seminar", "corporate event"],
            "data_type": ["business", "research", "personal", "medical", "legal"],
            "relation": ["ex-spouse", "partner", "stalker", "employer", "family member"],
            "count": ["50", "200", "500", "1000", "5000"],
            "months": ["2", "3", "6", "8", "12"],
            "days": ["3", "5", "7", "14"],
            "years": ["5", "8", "10", "15"],
            "data_size": ["10GB", "100GB", "500GB"],
            "amount": ["500000", "1000000", "5000000", "10000000", "50000000"],
        }
    },

    "Cyberbullying / Harassment": {
        "subcategories": [
            "Online Trolling", "Doxing", "Revenge Porn",
            "Cyberstalking", "Hate Speech", "Defamation", "Sextortion"
        ],
        "templates": [
            "Someone is continuously sending me abusive and threatening messages on {platform} from multiple fake accounts. They have sent over {count} messages in the last {period}. I feel unsafe and mentally disturbed.",
            "My ex-{relation} is sharing my private intimate photos and videos on {platform} and threatening to send them to my family and workplace unless I pay Rs. {amount}.",
            "A group of people are cyberbullying my {age}-year-old child on {platform}. They created a hate page with {count} followers targeting my child with abusive comments and morphed photos.",
            "Someone posted my personal information including home address, phone number, and workplace details on {platform}. I have been receiving threatening calls and my family's safety is at risk.",
            "I am being blackmailed with my private video call recordings. The person recorded me during a video call on {platform} and is demanding Rs. {amount} or they will share the video publicly.",
            "Someone created a fake {platform} profile in my name and is posting defamatory content about my business. They are spreading false information that has caused me to lose {count} clients.",
            "I have been receiving death threats on {platform} from an anonymous account for the past {period}. The threats mention my daily routine and places I visit, which means they are tracking me.",
            "My morphed photographs are being circulated on {platform} and WhatsApp groups. These obscene images are being shared with my colleagues and relatives to harass and humiliate me.",
            "An organized group is running a hate campaign against me on social media because of my {identity}. They have posted hateful content, threatened violence, and encouraged others to harm me.",
            "Someone is impersonating me on dating apps like {dating_app} using my photos and personal details. They are engaging in inappropriate conversations and scamming people in my name.",
            "I am being stalked online by an unknown person who monitors all my social media activity, comments on every post, sends constant messages, and has shown up at locations I check into.",
            "My private conversations and photos from {platform} were leaked online after my account was compromised. The person is threatening to release more unless I comply with their demands.",
        ],
        "variables": {
            "platform": ["Instagram", "Facebook", "Twitter", "WhatsApp", "Snapchat", "Telegram", "YouTube", "Reddit"],
            "dating_app": ["Tinder", "Bumble", "Hinge", "a dating app"],
            "relation": ["boyfriend", "girlfriend", "husband", "wife", "partner"],
            "identity": ["caste", "religion", "gender", "political views", "sexuality", "profession"],
            "age": ["12", "14", "15", "16", "17"],
            "count": ["50", "100", "200", "500", "1000", "5000"],
            "period": ["2 weeks", "1 month", "3 months", "6 months"],
            "amount": ["10000", "50000", "100000", "500000", "1000000"],
        }
    },

    "Online Gambling / Betting": {
        "subcategories": [
            "Illegal Betting App", "Online Casino Fraud", "Match Fixing",
            "Fantasy Sports Scam", "Poker Fraud", "Betting Syndicate"
        ],
        "templates": [
            "I was lured into an online betting app called {app_name} through {platform}. I initially won small amounts but eventually lost Rs. {amount}. The app manipulates results and doesn't allow withdrawals.",
            "I joined an online gambling group on {platform} where they run illegal cricket betting. I placed bets worth Rs. {amount} on IPL matches but the organizer disappeared after the tournament with everyone's money.",
            "I was introduced to an online casino website by a friend. After depositing Rs. {amount}, I won Rs. {win_amount} but they refuse to let me withdraw my winnings citing various fake terms and conditions.",
            "An illegal betting syndicate operating through {platform} took my deposit of Rs. {amount} for match betting. They promised insider tips for {sport} matches but all tips were wrong and my money is gone.",
            "I downloaded a fantasy sports app called {app_name} advertised on {platform}. It looked legitimate but turned out to be a scam. My investment of Rs. {amount} is stuck and the app has been removed from stores.",
            "I found an online poker platform through a {platform} ad. After winning a tournament worth Rs. {win_amount}, they blocked my account and kept my money. The website {response}.",
            "A person on {platform} runs illegal online matka/satta gambling. I lost Rs. {amount} and when I tried to report, they threatened me with violence and said they had my personal details.",
            "My {relation} is addicted to an illegal online gambling app and has lost Rs. {amount} of family savings. The app continues to send promotional messages and bonus offers despite repeated requests to stop.",
            "I was part of a Telegram group for cricket betting. The admin collected Rs. {amount} from {count} members for a sure shot bet. The bet was fake and the admin deleted the group and disappeared.",
            "An online rummy app charged my credit card Rs. {amount} in unauthorized transactions. I had only deposited Rs. {small_amount} initially. They used my saved card details for repeated charges.",
        ],
        "variables": {
            "app_name": ["BetKing", "Lucky777", "WinBig", "MegaBet", "CricketPro", "RummyGold", "PokerAce"],
            "platform": ["Telegram", "WhatsApp", "Instagram", "YouTube ads", "Facebook"],
            "sport": ["cricket", "football", "tennis", "horse racing", "kabaddi"],
            "response": ["is now offline", "shows an error", "has changed domain", "displays a maintenance message"],
            "relation": ["son", "husband", "brother", "friend"],
            "amount": ["25000", "50000", "100000", "300000", "500000", "1000000"],
            "win_amount": ["100000", "200000", "500000", "1000000"],
            "small_amount": ["1000", "2000", "5000"],
            "count": ["20", "50", "100", "200"],
        }
    },

    "Social Media Crime": {
        "subcategories": [
            "Fake Profiles", "Impersonation", "Misinformation",
            "Account Manipulation", "Online Defamation", "Propaganda", "Deepfake Misuse"
        ],
        "templates": [
            "Someone created a fake {platform} profile using my name, photos, and personal information. They are contacting my friends and family, spreading lies and asking for money in my name.",
            "Fake news is being spread about me on {platform} claiming I was arrested for {crime}. The post has been shared {count} times and has seriously damaged my reputation and career.",
            "A fake account impersonating a {authority} official on {platform} is spreading misinformation about government policies. Many people are being misled and making financial decisions based on this false information.",
            "Someone bought {count} fake followers and bots to mass-report my {platform} business page, causing it to be suspended. This is a competitor trying to sabotage my business. I have lost Rs. {amount} in revenue.",
            "My {platform} account with {count} followers was hacked and the hacker is posting extremist content. This is destroying my personal brand and professional reputation that I built over {years} years.",
            "Defamatory content about my business is being posted on {platform} by fake review accounts. They are posting false {count}-star reviews and negative comments to drive away my customers.",
            "An organized group is using {platform} to spread communal hatred and incite violence in my area. They are sharing doctored videos and inflammatory posts targeting our community.",
            "Someone is running a scam page on {platform} using my company's name and logo. They are collecting advance payments from customers for products they never deliver. {count} people have been defrauded so far.",
            "My child's photos are being used on a fake {platform} account without consent. The account is using my minor child's images in an inappropriate context and I want it immediately removed.",
            "Political propaganda accounts on {platform} are using AI-generated deepfake videos of me to spread false statements. These videos are going viral with {count} views and I am receiving threats.",
            "A smear campaign is being run against my restaurant on {platform} using {count} fake accounts posting fabricated food safety complaints. My rating has dropped and business has declined by {percent}%.",
        ],
        "variables": {
            "platform": ["Facebook", "Instagram", "Twitter/X", "LinkedIn", "YouTube", "Google Reviews"],
            "authority": ["police", "government", "health ministry", "RBI", "district collector"],
            "crime": ["fraud", "theft", "assault", "corruption", "drug dealing"],
            "count": ["50", "100", "500", "1000", "5000", "10000", "100000"],
            "years": ["3", "5", "7", "10"],
            "amount": ["100000", "500000", "1000000", "5000000"],
            "percent": ["30", "40", "50", "60", "70"],
        }
    },

    "Data Breach": {
        "subcategories": [
            "Corporate Data Leak", "Personal Data Exposure",
            "Cloud Storage Breach", "Healthcare Data Breach",
            "Financial Data Breach", "Government Data Leak"
        ],
        "templates": [
            "Our company's database was breached and {count} customer records including names, emails, phone numbers, and Aadhaar numbers were leaked on the dark web. We discovered this through a {discovery_method}.",
            "My personal data including Aadhaar, PAN, bank statements, and medical records from {organization} was leaked online. I found my complete personal details being sold on {dark_web_market}.",
            "Our cloud storage on {cloud_provider} was misconfigured and {data_size} of sensitive business documents including contracts, financial records, and employee data were publicly accessible for {months} months.",
            "A data breach at {organization} exposed my credit card details, transaction history, and personal information. I have already seen {count} unauthorized transactions on my card.",
            "Our hospital's patient database was breached and medical records of {count} patients including diagnoses, prescriptions, and insurance details were leaked. The breach happened through {entry_point}.",
            "I discovered that an employee sold our company's proprietary data including source code, client list, and trade secrets to a competitor. The breach involved {data_size} of intellectual property.",
            "A government portal leaked Aadhaar details of {count} citizens due to an API vulnerability. My Aadhaar-linked bank account was subsequently compromised and Rs. {amount} was stolen.",
            "Our e-commerce platform experienced a data breach where {count} customer payment records including CVVs were stolen through a {attack_method} attack on our payment gateway.",
            "Sensitive HR data of our {count} employees including salaries, performance reviews, medical history, and personal details was leaked when a former employee took unauthorized copies before leaving.",
            "Our educational institution's database was breached and student records including marks, personal details, and parent financial information of {count} students were published online.",
            "A third-party vendor we shared data with experienced a breach, exposing our company's confidential {data_type} data. The vendor did not have adequate security measures in place.",
        ],
        "variables": {
            "organization": ["a healthcare provider", "an insurance company", "a bank", "an e-commerce site", "a telecom company", "a government department"],
            "cloud_provider": ["AWS S3", "Google Cloud", "Azure", "a private cloud"],
            "dark_web_market": ["a dark web forum", "a Telegram channel", "a hacking forum", "a data trading website"],
            "discovery_method": ["security audit", "customer complaint", "dark web monitoring", "media report", "anonymous tip"],
            "attack_method": ["SQL injection", "credential stuffing", "supply chain", "man-in-the-middle", "API exploitation"],
            "entry_point": ["a phishing email", "an unpatched system", "an insider threat", "a third-party integration"],
            "data_type": ["financial", "customer", "proprietary", "employee", "strategic"],
            "count": ["1000", "5000", "10000", "50000", "100000", "500000", "1000000"],
            "data_size": ["5GB", "50GB", "200GB", "500GB", "1TB"],
            "months": ["2", "3", "6", "8", "12"],
            "amount": ["50000", "200000", "500000", "1000000"],
        }
    },

    "Cyber Terrorism": {
        "subcategories": [
            "Threat Communications", "Radicalization",
            "Infrastructure Attack", "Propaganda Dissemination",
            "Terror Financing Online", "Bomb Threat"
        ],
        "templates": [
            "Our organization received an email threatening a bomb attack on our {target} unless we pay Rs. {amount} in cryptocurrency. The email contained specific details about our building layout.",
            "A group on {platform} is actively recruiting and radicalizing youth in our area. They are sharing extremist content and propaganda videos targeting {demographic} individuals.",
            "We detected a coordinated cyber attack on our {infrastructure} systems that appears to be state-sponsored. The attackers attempted to disrupt {service} services affecting {count} people.",
            "An anonymous account is posting threats against public figures and government buildings on {platform}. The threats mention specific dates and locations and we believe they should be taken seriously.",
            "We identified a network of accounts on {platform} facilitating terror financing through cryptocurrency transactions. They are using {method} to transfer funds totaling approximately Rs. {amount}.",
            "A threatening message was received on our school's email threatening harm to students and staff on a specific date. The message mentioned specific classrooms and contained extremist ideology references.",
            "Our critical infrastructure control systems for {infrastructure} were targeted by a sophisticated cyber attack. The attackers attempted to manipulate {system} operations which could endanger public safety.",
            "Extremist propaganda videos targeting our community are being mass-distributed on {platform} and {platform2}. These videos incite violence and have been viewed over {count} times.",
            "We received multiple bomb threats via email at our {target} from the same source. The threats are escalating in specificity and the sender claims to have inside knowledge of our security arrangements.",
            "A hacktivist group publicly announced their plan to attack Indian government websites and critical infrastructure on {date}. They have already defaced {count} government portals as a demonstration.",
        ],
        "variables": {
            "platform": ["Telegram", "dark web forums", "Twitter/X", "encrypted messaging apps", "Facebook"],
            "platform2": ["WhatsApp", "YouTube", "Instagram", "Signal"],
            "target": ["corporate office", "hospital", "school", "government building", "shopping mall", "airport", "railway station"],
            "infrastructure": ["power grid", "water supply", "telecommunications", "transportation", "banking"],
            "service": ["essential", "critical", "emergency", "communication"],
            "system": ["SCADA", "control", "monitoring", "distribution"],
            "method": ["cryptocurrency mixing", "hawala", "fake e-commerce", "donation fronts"],
            "demographic": ["young", "unemployed", "student", "vulnerable"],
            "date": ["Republic Day", "Independence Day", "an upcoming national event", "the election period"],
            "count": ["50", "500", "5000", "50000", "100000"],
            "amount": ["1000000", "5000000", "10000000", "50000000"],
        }
    },

    "Online Trafficking": {
        "subcategories": [
            "Human Trafficking", "Drug Trafficking", "Arms Trafficking",
            "Organ Trafficking", "Forced Labor"
        ],
        "templates": [
            "I discovered an online network on {platform} that appears to be trafficking {victims} under the guise of {front}. They are advertising across multiple cities including {city}.",
            "Illegal drugs are being sold openly on {platform} using code words. Dealers are using {method} for payment and {delivery} for delivery. I have screenshots of their conversations.",
            "I was offered a job abroad through {platform} but upon arriving, my passport was confiscated and I was forced to work in a {operation}. I managed to escape and I can identify the recruiters' online profiles.",
            "A website on the dark web is selling illegal weapons and ammunition with delivery across India. They accept payment in {crypto} and use {delivery} for shipping. I discovered this while researching.",
            "My {relation} was lured through a fake job posting on {platform} and is now being held against their will in {country}. The traffickers are communicating through encrypted {platform2} groups.",
            "Illegal pharmaceutical drugs are being sold without prescriptions through {platform} and delivered via {delivery}. These include controlled substances that are dangerous without medical supervision.",
            "A fake modeling agency on {platform} is luring young women with promises of career opportunities. Multiple victims have reported being forced into compromising situations after meeting them.",
            "I discovered a {platform} group facilitating illegal immigration services. They charge Rs. {amount} per person and use dangerous routes. Several people in my village have gone missing after using their services.",
            "An illegal organ trafficking racket is operating through {platform}, targeting economically vulnerable individuals. They promise Rs. {amount} for organ donation but the actual operation is dangerous and exploitative.",
        ],
        "variables": {
            "platform": ["Telegram", "dark web", "Facebook", "Instagram", "WhatsApp", "encrypted apps"],
            "platform2": ["WhatsApp", "Signal", "Telegram"],
            "victims": ["women", "migrant workers", "vulnerable individuals"],
            "front": ["job placement", "modeling agency", "marriage bureau", "education consultancy"],
            "operation": ["cyber fraud call center", "sweatshop", "illegal factory", "scam operation"],
            "city": ["Mumbai", "Delhi", "Kolkata", "Chennai", "Hyderabad", "Goa"],
            "country": ["Myanmar", "Cambodia", "Laos", "Thailand", "Malaysia", "Dubai"],
            "crypto": ["Bitcoin", "USDT", "Monero"],
            "delivery": ["courier", "private delivery", "local contacts", "dead drops"],
            "method": ["cryptocurrency", "UPI to multiple accounts", "hawala"],
            "relation": ["brother", "sister", "friend", "neighbor", "son", "daughter"],
            "amount": ["200000", "500000", "1000000", "2000000", "5000000"],
        }
    },

    "Other Cyber Crime": {
        "subcategories": [
            "SIM Swap Fraud", "Denial of Service", "Website Defacement",
            "Software Piracy", "Email Spoofing",
            "Cyber Espionage", "Domain Squatting", "Fake Mobile App"
        ],
        "templates": [
            "My mobile number with {telecom} was swapped without my knowledge. A duplicate SIM was issued and used to receive OTPs. By the time I noticed, Rs. {amount} was transferred from my bank accounts.",
            "Our company website has been under a DDoS attack for the past {days} days. We are receiving {traffic} requests per second from a botnet. Our online business is completely down with losses of Rs. {amount} per day.",
            "Someone registered a domain name very similar to our company's website and is using it for {purpose}. This is causing confusion among our customers and damaging our brand reputation.",
            "Our organization's website was defaced with {content} by a hacking group. The defacement has been seen by {count} visitors before we could take the site down.",
            "Pirated copies of our proprietary software worth Rs. {amount} are being distributed through {platform}. This is causing significant revenue loss and intellectual property theft.",
            "Someone is sending emails spoofing our company's domain to our clients with fake invoices. {count} clients have already made payments to the fraudster's account totaling Rs. {amount}.",
            "I suspect my phone's SIM has been cloned. I am not receiving OTPs and calls, while someone else is using my number to authorize banking transactions. My {telecom} operator says my SIM is active.",
            "Our competitor appears to be conducting cyber espionage against our company. We found suspicious software on {count} executive laptops that was sending our business strategy documents externally.",
            "A DDoS attack brought down our e-commerce platform during our {event} sale. We estimate losses of Rs. {amount} in sales and significant damage to customer trust.",
            "Someone is using email spoofing to send threatening messages that appear to come from my email address. Recipients are reporting me to police. I need to prove these emails are not from me.",
            "Fake mobile apps mimicking our company's official app are available on third-party stores. These apps are stealing users' login credentials and financial information. {count} users have been affected.",
        ],
        "variables": {
            "telecom": ["Jio", "Airtel", "Vi", "BSNL"],
            "platform": ["torrent sites", "Telegram channels", "dark web forums", "file sharing sites", "WhatsApp groups"],
            "purpose": ["phishing", "selling counterfeit products", "collecting user data", "running scams"],
            "content": ["political messages", "defamatory content", "extremist propaganda", "competitor advertisements"],
            "event": ["Diwali", "festive season", "year-end", "Republic Day", "flash"],
            "days": ["3", "5", "7", "14", "30"],
            "traffic": ["10000", "50000", "100000", "500000"],
            "count": ["5", "10", "20", "50", "100", "500"],
            "months": ["2", "3", "6", "8"],
            "amount": ["100000", "500000", "1000000", "5000000", "10000000"],
        }
    },
}


NOISE_PREFIXES = [
    "I want to report a cybercrime. ",
    "Please help me. ",
    "I am filing this complaint because ",
    "This is urgent. ",
    "I am a victim of cybercrime. ",
    "Dear Sir/Madam, ",
    "I need help urgently. ",
    "I am writing to report that ",
    "Respected officer, ",
    "I am in distress and need immediate help. ",
    "Sir/Madam, kindly look into this matter. ",
    "Namaste sir, ",
    "Hello sir, please help me, ",
    "Sir please do the needful, ",
    "Sir, mai bahut pareshan hu. ",
    "Sir please help, ",
    "Hi, ",
    "", "", "", "", "",
]

NOISE_SUFFIXES = [
    " Please take action immediately.",
    " I have all the evidence including screenshots and transaction records.",
    " I request you to please investigate this matter.",
    " I am attaching supporting documents.",
    " Please help me get my money back.",
    " I want the culprit to be caught and punished.",
    " I am ready to provide any additional information required.",
    " My family is in great distress because of this incident.",
    " I have filed a complaint at the local police station as well.",
    " I am losing sleep over this issue.",
    " Sir kindly do the needful at the earliest.",
    " Please sir mera paisa wapas dilwa do.",
    " I am crying day and night because of this.",
    " I trust the cyber cell to help me.",
    " Mujhe nahi pata aage kya karna hai, please guide me.",
    " I beg you to help.",
    " Sir please sahab kuch kijiye.",
    "", "", "", "", "",
]

HINGLISH_INSERTS = [
    " Maine kuch nahi kiya tha sir. ",
    " Bahut bada nuksaan ho gaya hai. ",
    " Mera number bhi block ho gaya. ",
    " Mujhe kuch samajh nahi aa raha. ",
    " Yeh sab achanak ho gaya. ",
    " Sir paisa wapas chahiye. ",
    " Family ko abhi tak nahi bataya. ",
    " Pata nahi kaise hua. ",
    " Sab khatam ho gaya. ",
    " Itna paisa kaha se laaunga. ",
]

ABBREVIATIONS = {
    "please": "plz",
    "you": "u",
    "your": "ur",
    "should": "shud",
    "thanks": "thx",
    "people": "ppl",
    "amount": "amt",
    "transaction": "trxn",
    "account": "acc",
    "approximately": "approx",
    "received": "recd",
    "regarding": "regd",
    "because": "becoz",
    "messages": "msgs",
    "number": "no.",
}

EMOTIONAL_FRAGMENTS = [
    " i dont know what to do.",
    " i am shaking even now writing this.",
    " ye log bahut chalaak the sir.",
    " my heart is sinking.",
    " how could i be so foolish.",
    " everything everything is gone.",
    " i havent slept since that day.",
    " my whole family is broken.",
    " how do i face anyone now.",
    " they took advantage of my trust.",
]


def fill_template(template, variables):
    result = template
    for key, values in variables.items():
        placeholder = "{" + key + "}"
        while placeholder in result:
            result = result.replace(placeholder, random.choice(values), 1)
    return result


def _adjacent_typo(word):
    if len(word) <= 3:
        return word
    idx = random.randint(1, len(word) - 2)
    return word[:idx] + word[idx + 1] + word[idx] + word[idx + 2:]


def _apply_abbreviations(text):
    words = text.split()
    out = []
    for w in words:
        bare = w.lower().strip(".,!?")
        if bare in ABBREVIATIONS and random.random() < 0.6:
            replacement = ABBREVIATIONS[bare]
            trail = ""
            while w and w[-1] in ".,!?":
                trail = w[-1] + trail
                w = w[:-1]
            out.append(replacement + trail)
        else:
            out.append(w)
    return " ".join(out)


def _insert_hinglish(text):
    sentences = text.split(". ")
    if len(sentences) < 2:
        return text
    insert_at = random.randint(1, len(sentences) - 1)
    filler = random.choice(HINGLISH_INSERTS).strip()
    sentences.insert(insert_at, filler)
    return ". ".join(sentences)


def _to_numbered_steps(text):
    sentences = [s.strip() for s in text.split(". ") if s.strip()]
    if len(sentences) < 3:
        return text
    return "\n".join(f"{i+1}. {s.rstrip('.')}." for i, s in enumerate(sentences))


def _drop_punctuation(text):
    out = []
    for ch in text:
        if ch == "." and random.random() < 0.4:
            continue
        out.append(ch)
    return "".join(out)


def _shouty_burst(text):
    words = text.split()
    if len(words) < 5:
        return text
    idx = random.randrange(len(words))
    if words[idx].isalpha() and len(words[idx]) > 3:
        words[idx] = words[idx].upper()
    return " ".join(words)


def _lowercase_everything(text):
    return text.lower()


def add_noise(text):
    text = random.choice(NOISE_PREFIXES) + text + random.choice(NOISE_SUFFIXES)

    if random.random() < 0.25:
        text = _insert_hinglish(text)
    if random.random() < 0.20:
        text = _apply_abbreviations(text)
    if random.random() < 0.18:
        text = text + random.choice(EMOTIONAL_FRAGMENTS)
    if random.random() < 0.08:
        text = _to_numbered_steps(text)
    if random.random() < 0.10:
        text = _drop_punctuation(text)
    if random.random() < 0.06:
        text = _shouty_burst(text)
    if random.random() < 0.15:
        text = _lowercase_everything(text)

    if random.random() < 0.15:
        words = text.split()
        typo_budget = 3
        for i in range(len(words)):
            if typo_budget <= 0:
                break
            if len(words[i]) > 4 and random.random() < 0.05:
                words[i] = _adjacent_typo(words[i])
                typo_budget -= 1
        text = " ".join(words)

    return text.strip()


def generate_complaint_id():
    ts = datetime.now().strftime("%Y%m%d%H%M%S")
    rand = random.randint(10000, 99999)
    return f"NCRP-{ts}-{rand}"


def generate_dataset():
    os.makedirs(OUTPUT_DIR, exist_ok=True)
    all_records = []

    for category, config in CATEGORIES.items():
        templates = config["templates"]
        variables = config["variables"]
        subcategories = config["subcategories"]

        for _ in range(SAMPLES_PER_CATEGORY):
            template = random.choice(templates)
            complaint = fill_template(template, variables)
            complaint = add_noise(complaint)
            subcategory = random.choice(subcategories)
            complaint_id = generate_complaint_id()
            severity = random.choice(["Low", "Medium", "High", "Critical"])
            date_offset = random.randint(0, 365)
            complaint_date = (datetime.now() - timedelta(days=date_offset)).strftime("%Y-%m-%d")
            all_records.append({
                "complaint_id": complaint_id,
                "complaint_text": complaint,
                "category": category,
                "subcategory": subcategory,
                "severity": severity,
                "date": complaint_date,
            })

    random.shuffle(all_records)

    fieldnames = ["complaint_id", "complaint_text", "category", "subcategory", "severity", "date"]
    with open(OUTPUT_FILE, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(all_records)

    print(f"Wrote {len(all_records)} samples across {len(CATEGORIES)} categories to {OUTPUT_FILE}")
    category_counts = {}
    for r in all_records:
        category_counts[r["category"]] = category_counts.get(r["category"], 0) + 1
    for cat, count in sorted(category_counts.items()):
        print(f"  {cat:<42} {count:>5}")

    return all_records


if __name__ == "__main__":
    generate_dataset()
