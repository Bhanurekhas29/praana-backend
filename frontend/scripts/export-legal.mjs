// Writes the legal text to backend/core/legal.json, so the website pages and the app use the same words.
// Run it after you edit src/lib/legal.ts:   npm run export-legal
import { writeFileSync } from 'node:fs';
import { fileURLToPath } from 'node:url';

import { COMPANY, LEGAL_UPDATED, PRIVACY, SUPPORT_EMAIL, TERMS } from '../src/lib/legal.ts';

const out = fileURLToPath(new URL('../../backend/core/legal.json', import.meta.url));
writeFileSync(out, JSON.stringify({ company: COMPANY, support_email: SUPPORT_EMAIL, updated: LEGAL_UPDATED, terms: TERMS, privacy: PRIVACY }, null, 2) + '\n');
console.log('wrote', out);
