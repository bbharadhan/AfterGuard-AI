const bankContacts = [
  {
    bank: 'State Bank of India',
    aliases: ['sbi', 'state bank of india'],
    email: 'contactcentre@sbi.co.in',
    contactUrl: 'https://sbi.bank.in/en/web/customer-care/contact-centre',
    complaintUrl: 'https://crcf.sbi.co.in/ccf/',
  },
  {
    bank: 'HDFC Bank',
    aliases: ['hdfc', 'hdfc bank'],
    email: 'support@hdfcbank.com',
    contactUrl: 'https://www.hdfc.bank.in/contact-us',
    complaintUrl: 'https://www.hdfc.bank.in/need-help/grievance-redressal',
  },
  {
    bank: 'ICICI Bank',
    aliases: ['icici', 'icici bank'],
    email: 'customer.care@icici.bank.in',
    contactUrl: 'https://www.icici.bank.in/contact-us',
    complaintUrl: 'https://www.icici.bank.in/complaint',
  },
  {
    bank: 'Punjab National Bank',
    aliases: ['pnb', 'punjab national bank'],
    email: 'care@pnb.bank.in',
    contactUrl: 'https://pnb.bank.in/lodge-complaint.html',
    complaintUrl: 'https://pnb.bank.in/lodge-complaint.html',
  },
  {
    bank: 'Axis Bank',
    aliases: ['axis', 'axis bank'],
    contactUrl: 'https://application.axis.bank.in/webforms/axis-support/index.aspx',
    complaintUrl: 'https://application.axis.bank.in/webforms/axis-support/index.aspx',
  },
  {
    bank: 'Bank of Baroda',
    aliases: ['bob', 'bank of baroda'],
    contactUrl: 'https://bobcrm.bankofbaroda.bank.in/onlinecomplaint/Default.aspx',
    complaintUrl: 'https://bobcrm.bankofbaroda.bank.in/onlinecomplaint/Default.aspx',
  },
];

function normalize(value) {
  return value.toLowerCase().replace(/[^a-z0-9]/g, '');
}

export function findBankContact(bankName) {
  const normalizedBank = normalize(bankName || '');
  if (!normalizedBank) return null;

  return bankContacts.find((contact) => contact.aliases.some((alias) => {
    const normalizedAlias = normalize(alias);
    return normalizedBank === normalizedAlias || normalizedBank.includes(normalizedAlias);
  })) || null;
}

export function gmailComposeUrl({ email, subject, body }) {
  const params = new URLSearchParams({ view: 'cm', fs: '1', to: email, su: subject, body });
  return `https://mail.google.com/mail/?${params.toString()}`;
}

function toUnicodeBold(text) {
  return [...text].map((character) => {
    const code = character.codePointAt(0);
    if (code >= 0x41 && code <= 0x5a) return String.fromCodePoint(0x1d5d4 + code - 0x41);
    if (code >= 0x61 && code <= 0x7a) return String.fromCodePoint(0x1d5ee + code - 0x61);
    if (code >= 0x30 && code <= 0x39) return String.fromCodePoint(0x1d7ec + code - 0x30);
    return character;
  }).join('');
}

export function formatGmailBody(body, boldPrefixes) {
  return body.split('\n').map((line) => (
    boldPrefixes.some((prefix) => line.startsWith(prefix)) ? toUnicodeBold(line) : line
  )).join('\n');
}

export const RBI_BANK_DIRECTORY_URL = 'https://www.rbi.org.in/Scripts/ComplaintBank.aspx';
