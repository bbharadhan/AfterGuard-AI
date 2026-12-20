from dataclasses import dataclass
from datetime import date


@dataclass(frozen=True)
class GuidanceSource:
    key: str
    title: str
    publisher: str
    url: str
    scope: str
    reviewed_on: date


@dataclass(frozen=True)
class ActionTemplate:
    key: str
    incident_type: str
    priority: int
    title: str
    description: str
    rationale: str
    source_keys: tuple[str, ...]


SOURCES = {
    "google_account": GuidanceSource(
        key="google_account",
        title="Secure a hacked or compromised Google Account",
        publisher="Google Account Help",
        url="https://support.google.com/accounts/answer/6294825?hl=en",
        scope="Google accounts; use your provider's official help for other services",
        reviewed_on=date(2026, 12, 7),
    ),
    "android_play_protect": GuidanceSource(
        key="android_play_protect",
        title="Use Google Play Protect to help keep your apps safe",
        publisher="Android Help",
        url="https://support.google.com/googleplay/answer/2812853?hl=en",
        scope="Android devices with Google Play; device menus may vary",
        reviewed_on=date(2026, 12, 7),
    ),
    "rbi_transactions": GuidanceSource(
        key="rbi_transactions",
        title="RBI directions on unauthorised electronic banking transactions",
        publisher="Reserve Bank of India",
        url="https://www.rbi.org.in/Scripts/NotificationUser.aspx?Id=11040&Mode=0",
        scope="India only; rules and provider procedures vary by jurisdiction",
        reviewed_on=date(2026, 12, 8),
    ),
    "rbi_wrong_credit": GuidanceSource(
        key="rbi_wrong_credit",
        title="RBI guidance on wrong-account credits and bank redress",
        publisher="Reserve Bank of India",
        url="https://rbi.org.in/commonperson/English/Scripts/Notification.aspx?Id=1195",
        scope="India only; ask your bank to verify an unexpected credit and its reversal process",
        reviewed_on=date(2026, 12, 9),
    ),
    "npci_upi_help": GuidanceSource(
        key="npci_upi_help",
        title="NPCI UPI Help complaint guidance",
        publisher="National Payments Corporation of India",
        url="https://www.npci.org.in/what-we-do/upi/faqs",
        scope="India only; UPI complaint options depend on transaction direction and type",
        reviewed_on=date(2026, 12, 9),
    ),
    "icici_unexpected_credit": GuidanceSource(
        key="icici_unexpected_credit",
        title="Bank safety guidance on unexpected credits and refund requests",
        publisher="ICICI Bank",
        url="https://www.icici.bank.in/campaigns/TOB/the-orange-book-vol-48/assets/images/the-orange-book-vol-48.pdf#page=5",
        scope="General fraud-prevention guidance; verify any actual credit with your own bank",
        reviewed_on=date(2026, 12, 9),
    ),
    "rbi_ombudsman": GuidanceSource(
        key="rbi_ombudsman",
        title="RBI Integrated Ombudsman Scheme 2026 FAQs",
        publisher="Reserve Bank of India",
        url="https://www.rbi.org.in/scripts/FAQDisplay.aspx?Id=153",
        scope="India only; complaint eligibility and timelines depend on the current scheme",
        reviewed_on=date(2026, 12, 8),
    ),
    "rbi_cms": GuidanceSource(
        key="rbi_cms",
        title="RBI Complaint Management System",
        publisher="Reserve Bank of India",
        url="https://cms.rbi.org.in/",
        scope="India only; use only after first raising the issue with the regulated entity",
        reviewed_on=date(2026, 12, 8),
    ),
    "cybercrime_portal": GuidanceSource(
        key="cybercrime_portal",
        title="National Cyber Crime Reporting Portal",
        publisher="Ministry of Home Affairs, Government of India",
        url="https://cybercrime.gov.in/",
        scope="India only; use for cybercrime reports, including financial cyber fraud",
        reviewed_on=date(2026, 12, 8),
    ),
    "trai_spam": GuidanceSource(
        key="trai_spam",
        title="Report or complain about unsolicited commercial communication",
        publisher="Telecom Regulatory Authority of India",
        url="https://www.trai.gov.in/complain-or-report-against-ucc",
        scope="India only; report to your telecom provider through 1909 or an approved DND channel",
        reviewed_on=date(2026, 12, 8),
    ),
    "chakshu": GuidanceSource(
        key="chakshu",
        title="Report suspected fraud communication with Chakshu",
        publisher="Department of Telecommunications, Government of India",
        url="https://sancharsaathi.gov.in/sfc/",
        scope="India only; suspected fraud calls, SMS, and WhatsApp communications",
        reviewed_on=date(2026, 12, 8),
    ),
    "mha_emergency": GuidanceSource(
        key="mha_emergency",
        title="Emergency Response Support System 112",
        publisher="Ministry of Home Affairs, Government of India",
        url="https://www.mha.gov.in/emergency-response-support-system-erss",
        scope="India only; call 112 for an immediate safety emergency",
        reviewed_on=date(2026, 12, 8),
    ),
}


ACTION_TEMPLATES = (
    ActionTemplate(
        "account_provider_recovery", "account_compromise", 1,
        "Secure or recover the affected account",
        "Open the provider's official app or type its known website address yourself. If you can sign in, change the password to a new, unique one. If you are locked out, start the provider's account-recovery flow and follow its identity checks. Do not use a recovery link from the suspicious message or pay anyone claiming they can recover the account.",
        "Only the provider can restore or secure access. Never give AfterGuard or a person contacting you a password or one-time sign-in code.",
        ("google_account",),
    ),
    ActionTemplate(
        "account_review_access", "account_compromise", 2,
        "Review account activity and recovery settings",
        "In the provider's security settings, review recent sign-ins and active sessions, sign out devices you do not recognize, check recovery email/phone and forwarding rules, and revoke unfamiliar connected apps. If the alert email is available, compare it with the provider's security notices inside the official app/site.",
        "Unfamiliar sessions or changed recovery details may allow continued access.",
        ("google_account",),
    ),
    ActionTemplate(
        "account_enable_mfa", "account_compromise", 3,
        "Turn on a strong additional sign-in method",
        "After regaining control, turn on the provider's two-step verification or passkey option, review recovery methods, and secure the email account used to reset this account. Contact the provider through its verified support flow if you cannot remove an unknown recovery method.",
        "An additional sign-in factor can help protect the account if a password is exposed.",
        ("google_account",),
    ),
    ActionTemplate(
        "account_review_deactivation", "account_compromise", 4,
        "Review the official deactivation option if this is a social account",
        "If the affected account is a social-media account and you want to deactivate it, open that platform through its official app or website, secure the account first when possible, and use its account settings to review the deactivation option. AfterGuard cannot access or deactivate the account for you.",
        "Deactivation controls differ by platform and may affect access to evidence or recovery.",
        (),
    ),
    ActionTemplate(
        "app_use_device_protection", "suspicious_application", 1,
        "Review the app with your device's built-in protection",
        "On Android with Google Play, open Play Protect in the Play Store and review its status and prompts. AfterGuard does not inspect or scan your device.",
        "The device provider describes Play Protect as a way to check apps and respond to harmful-app warnings.",
        ("android_play_protect",),
    ),
    ActionTemplate(
        "app_review_permissions", "suspicious_application", 2,
        "Review the app's access and installation details",
        "Note the app name, where it came from, and any SMS, accessibility, or other sensitive access you observe in device settings. Do not share passwords or verification codes here.",
        "This information can help you decide what accounts or data may need attention.",
        ("android_play_protect",),
    ),
    ActionTemplate(
        "app_remove_or_seek_help", "suspicious_application", 3,
        "Decide whether to remove the app or get device support",
        "If you choose to remove it, use your device's normal app settings or the device maker's official instructions. If you are unsure, seek support from the device maker or a qualified technician.",
        "Use trusted device controls and support; AfterGuard cannot remove apps or verify a device is clean.",
        ("android_play_protect",),
    ),
    ActionTemplate(
        "transaction_contact_provider", "unauthorized_transaction", 1,
        "Report the transaction to the bank or payment provider that sent the money",
        "Contact your sending bank/payment provider immediately using its official app, website, card or statement contact details. Ask it to register a formal unauthorised-transaction complaint, protect or block the affected payment channel if appropriate, and give you an acknowledgement/reference number. Tell it the receiving bank name if known and ask your provider to coordinate with the beneficiary-side provider. Do not share a PIN, password, OTP, or full card/account number in AfterGuard.",
        "RBI tells customers to notify their bank at the earliest and obtain an acknowledgement. Reporting promptly matters; AfterGuard cannot freeze a payment or reverse it.",
        ("rbi_transactions",),
    ),
    ActionTemplate(
        "transaction_report_cybercrime", "unauthorized_transaction", 2,
        "Report suspected financial cyber fraud through India's cybercrime channels",
        "If this appears to be cyber-enabled financial fraud in India, call 1930 promptly and follow the helpline's instructions for completing the report on cybercrime.gov.in. Keep the date/time, sending bank or wallet, transaction reference, receiving bank/payee if known, and screenshot ready for the official reporting channel. Preserve your original bank alert and statement entry. Do not enter full payment credentials or OTPs in AfterGuard.",
        "The Government of India directs people affected by financial cyber fraud to report through 1930 or the National Cyber Crime Reporting Portal. This report is separate from the complaint to your bank.",
        ("cybercrime_portal",),
    ),
    ActionTemplate(
        "transaction_escalate_rbi", "unauthorized_transaction", 3,
        "Escalate an unresolved bank complaint to RBI CMS when eligible",
        "RBI CMS is a second-stage grievance route, not the first report of a transaction. First submit a written complaint to the bank/payment provider and keep proof and its acknowledgement. Under the current RBI Integrated Ombudsman Scheme, you may approach RBI if you receive an unsatisfactory/rejected response, or if the entity has not replied within 30 days (or a longer applicable RBI/NPCI/card-network timeline). On cms.rbi.org.in, choose the complaint filing route, identify the regulated entity, enter your earlier complaint reference/date and the response or delay, explain the resolution you seek, attach the bank complaint and reply, then save the CMS acknowledgement. Check current eligibility and time limits on RBI's site before filing.",
        "RBI's 2026 Scheme FAQs say the customer must first approach the regulated entity; first-resort complaints are not maintainable. AfterGuard prepares guidance only and does not submit a bank or RBI complaint.",
        ("rbi_ombudsman", "rbi_cms"),
    ),
    ActionTemplate(
        "credit_verify_and_preserve", "unexpected_credit", 1,
        "Verify the credit and preserve its details",
        "Check your balance and transaction history in your own bank's official app or statement; do not rely only on a message or screenshot from someone else. Keep the transaction entry and a screenshot. Until your bank advises you, do not spend the money, transfer it to another account, scan a refund QR code, approve a payment request, or share a PIN or OTP with anyone asking for a return.",
        "An unexpected credit does not prove who sent it or that a caller's refund request is genuine. Let your bank verify the transaction.",
        ("icici_unexpected_credit",),
    ),
    ActionTemplate(
        "credit_contact_receiving_bank", "unexpected_credit", 2,
        "Report the unexpected credit to the bank that received it",
        "Contact the bank/provider where the credit appeared using its official app, website, or a contact detail independently verified from its official site. Ask it to register an unexpected-credit report, verify the transaction with the originating bank, explain the bank's formal handling or return process, and give you a reference number. Provide the amount and transaction reference only in the bank's verified channel if requested; AfterGuard does not store those values.",
        "RBI guidance describes banks using a grievance process to investigate wrong credits and coordinate with the originating bank. Do not independently send money to an account supplied by a caller.",
        ("rbi_wrong_credit",),
    ),
    ActionTemplate(
        "credit_follow_bank_process", "unexpected_credit", 3,
        "Follow the bank's verified process and keep the reference",
        "Keep the bank acknowledgement and any reply with your evidence. Follow instructions only after confirming them through the bank's official channel. For UPI, use your bank or UPI provider's available support route for the actual credit; NPCI's UPI Help complaint flow is for eligible debit-side issues and does not accept credit-transaction complaints. If a scam has caused you to send money or another cybercrime has occurred in India, report that separate loss through 1930/cybercrime.gov.in.",
        "A bank can check the transaction path and tell you how an actual mistaken credit is handled. A suspected fraudulent credit is not the same case as money taken from your account.",
        ("npci_upi_help", "cybercrime_portal"),
    ),
    ActionTemplate(
        "spam_call_preserve_and_protect", "spam_call", 1,
        "Preserve the call details and avoid engaging",
        "Record the caller ID, date/time, what the caller claimed, and whether you answered or shared anything. Keep the call log or a screenshot. Do not call back, follow instructions, install an app, or share a password, OTP, banking detail, or remote-access code. After preserving the record, block the number if you choose. If you feel in immediate danger in India, call 112.",
        "Caller IDs can be spoofed. A displayed number alone does not confirm who called.",
        ("mha_emergency",),
    ),
    ActionTemplate(
        "spam_call_block_contact", "spam_call", 2,
        "Block the threatening caller on your device",
        "After preserving the call log, use your phone's built-in call settings to block this number if you choose. The exact steps depend on Android, iPhone, and the phone application. AfterGuard cannot change your phone settings or verify that blocking succeeded.",
        "Blocking can reduce repeat contact, but caller IDs can be spoofed and blocking does not replace reporting a credible threat.",
        ("mha_emergency",),
    ),
    ActionTemplate(
        "spam_call_report_fraud", "spam_call", 2,
        "Report a suspected fraud call to DoT Chakshu",
        "For a call impersonating a bank, government official, telecom provider, or other trusted service, open Sanchar Saathi and choose Chakshu. Select Call as the medium, choose the closest fraud category, enter when it happened and the caller details, add a screenshot if available, complete the portal's verification, and submit it yourself. Chakshu is for suspected communications; if money was taken or cybercrime already occurred, report that separately through 1930/cybercrime.gov.in.",
        "DoT says Chakshu accepts suspected fraud calls, SMS, and WhatsApp reports from the preceding 30 days. It does not replace reporting a completed crime.",
        ("chakshu", "cybercrime_portal"),
    ),
    ActionTemplate(
        "spam_call_report_commercial", "spam_call", 3,
        "Report commercial spam to your telecom provider",
        "For unwanted marketing or commercial calls in India, contact your telecom provider through 1909 or its approved DND app/portal. Provide the caller number, date/time, and category, and save the complaint/reference ID. TRAI says complaints about unsolicited commercial communication should be made within 3 days to count as a valid complaint. Use Chakshu for suspected fraud calls instead.",
        "TRAI's 1909 process is for unsolicited commercial communication; it is different from cybercrime reporting.",
        ("trai_spam", "chakshu"),
    ),
    ActionTemplate(
        "spam_message_preserve", "spam_message", 1,
        "Preserve the message and do not interact with its links",
        "Keep the original SMS, email, or chat, sender ID/address, date/time, and a screenshot. Do not reply, open links, download attachments, forward it to other people, pay, or share a password or verification code. If it threatens immediate physical harm, move to a safe place and contact local emergency services; in India call 112.",
        "Preserving the original message and sender details can help the telecom provider or authorities assess it.",
        ("mha_emergency",),
    ),
    ActionTemplate(
        "spam_message_block_contact", "spam_message", 2,
        "Block the threatening sender in your messaging app",
        "After preserving the original message, use your phone or messaging app's block and report controls if you choose. The exact steps depend on the app. AfterGuard cannot block the sender or verify that the block succeeded.",
        "Blocking can reduce repeat messages, but it does not replace reporting a credible threat or preserving evidence.",
        ("mha_emergency",),
    ),
    ActionTemplate(
        "spam_message_report", "spam_message", 2,
        "Choose the official reporting route for the message",
        "For commercial spam SMS in India, report to your telecom provider using 1909 or its approved DND app/portal within 3 days. For a suspected scam or impersonation message, use Sanchar Saathi's Chakshu: choose SMS/WhatsApp as the medium, select the closest category, enter the date/time and sender details, attach a screenshot if available, complete verification, and submit. Do not report the same issue by sending your full message or private information to an unverified number.",
        "TRAI handles unsolicited commercial communication; DoT Chakshu accepts suspected fraud communications from the preceding 30 days.",
        ("trai_spam", "chakshu"),
    ),
    ActionTemplate(
        "spam_message_report_threat", "spam_message", 3,
        "Escalate threats, extortion, or loss through the appropriate channel",
        "If the message contains a credible threat, extortion, or targeted harassment, preserve the evidence and contact local police. In India, call 112 if anyone faces immediate danger. If a scam caused financial loss or another cybercrime has occurred, call 1930 promptly for financial cyber fraud or file a report at cybercrime.gov.in. A spam report alone is not a police complaint.",
        "Use the cybercrime portal for a crime that occurred, not only for routine unwanted marketing messages.",
        ("cybercrime_portal", "mha_emergency"),
    ),
)


def actions_for(incident_type: str) -> tuple[ActionTemplate, ...]:
    return tuple(sorted(
        (item for item in ACTION_TEMPLATES if item.incident_type == incident_type),
        key=lambda item: item.priority,
    ))
