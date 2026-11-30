import { LegalScreen } from '@/components/Legal';
import { PRIVACY } from '@/lib/legal';

export default function Privacy() {
  return <LegalScreen doc={PRIVACY} other={{ label: 'Terms & Conditions', href: '/terms' }} />;
}
