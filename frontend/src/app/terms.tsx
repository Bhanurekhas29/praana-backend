import { LegalScreen } from '@/components/Legal';
import { TERMS } from '@/lib/legal';

export default function Terms() {
  return <LegalScreen doc={TERMS} other={{ label: 'Privacy Policy', href: '/privacy' }} />;
}
