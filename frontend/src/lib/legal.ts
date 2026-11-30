/**
 * The words of the Terms & Conditions and the Privacy Policy.
 * Edit the three constants below, then have a lawyer read both texts before the app goes public.
 */
export const COMPANY = 'Praana';
export const SUPPORT_EMAIL = 'prettythingsbyb.2023@gmail.com'; // TEST address: replace with a real support inbox before release
export const LEGAL_UPDATED = '30 November 2026';

export interface LegalSection {
  title: string;
  body: string[]; // one string per paragraph; a line starting with "- " is shown as a bullet
}

export interface LegalDoc {
  title: string;
  intro: string;
  sections: LegalSection[];
}

export const TERMS: LegalDoc = {
  title: 'Terms & Conditions',
  intro: `Welcome to ${COMPANY}. These terms are the agreement between you and ${COMPANY} for using the app. Please read them. By creating an account or using the app, you agree to them.`,
  sections: [
    {
      title: 'Who can use Praana',
      body: [
        'You must be 18 or older, or use the app with the permission and supervision of a parent or guardian.',
        'You need to give us a real name and an email address that belongs to you. We check the email with a 6-digit code.',
      ],
    },
    {
      title: 'Your account',
      body: [
        'Keep your password private. You are responsible for what happens under your account.',
        'Tell us at once if you think someone else is using your account. One person may not share an account with others.',
        'We may suspend or close an account that breaks these terms, is used to cheat the free trial, or harms other members or the service.',
      ],
    },
    {
      title: 'Your health and safety',
      body: [
        'Praana offers yoga, breathing and meditation guidance for general wellness. It is not medical advice and does not replace a doctor, physiotherapist or other health professional.',
        'Speak to a doctor before you start if you are pregnant, injured, recovering from surgery, or have a heart, blood pressure, spine, joint or any other medical condition.',
        'Practise within your comfort. Stop at once if you feel pain, dizziness or shortness of breath. You do the poses and breathing exercises at your own risk.',
      ],
    },
    {
      title: 'Free and Pro plans',
      body: [
        'Some asanas, videos and live classes are free. Others need a Praana Pro plan.',
        'Prices, plan length and any free trial are shown on the Plans screen before you start. A free trial can be used once for each member.',
        'You can cancel a plan from the Plans screen. After you cancel, you keep Pro until the end of the period you already have.',
        'Payments are handled by our payment partner. We do not store your card details. Refunds, if any, follow the rules shown when you buy.',
      ],
    },
    {
      title: 'What you may and may not do',
      body: [
        'Use Praana for your own personal, non-commercial practice.',
        '- Do not copy, record, resell or share our videos, classes, photos or text.',
        '- Do not try to break into the app, its servers or other members\' accounts.',
        '- Do not upload anything unlawful, harmful or that belongs to someone else.',
        '- Do not use bots or tools to collect content from the app.',
      ],
    },
    {
      title: 'Our content',
      body: [
        `The videos, pose guides, photos, text, logo and design in Praana belong to ${COMPANY} or the people who license them to us. We give you a personal, limited right to view them in the app. We keep all other rights.`,
        'Some videos are played from other services such as YouTube or Vimeo. Their own terms apply to those players.',
      ],
    },
    {
      title: 'Live classes and videos',
      body: [
        'Class times, teachers and topics can change. We may cancel or move a class. We will try to tell you in the app.',
        'We work to keep the app running, but we cannot promise it will always be free of errors or interruptions.',
      ],
    },
    {
      title: 'Our responsibility',
      body: [
        `To the fullest extent the law allows, ${COMPANY} is not responsible for injury, loss or damage that comes from your practice, from relying on the content, or from the app being unavailable. Nothing in these terms removes rights you have under Indian consumer law.`,
        'If we are found responsible for a loss, it is limited to the amount you paid us for Praana in the 12 months before the problem.',
      ],
    },
    {
      title: 'Ending your account',
      body: [
        'You can stop using Praana at any time. To delete your account, open Profile and tap Delete account. You will be asked for your password. See the Privacy Policy for what is removed.',
      ],
    },
    {
      title: 'Changes to these terms',
      body: [
        'We may update these terms. When we make an important change, we will tell you in the app or by email. If you keep using Praana after the change, you accept the new terms.',
      ],
    },
    {
      title: 'Law and contact',
      body: [
        'These terms follow the laws of India. Courts in India have jurisdiction over any dispute.',
        `Questions? Write to us at ${SUPPORT_EMAIL}.`,
      ],
    },
  ],
};

export const PRIVACY: LegalDoc = {
  title: 'Privacy Policy',
  intro: `${COMPANY} respects your privacy. This page explains what we collect, why, who sees it, and the choices you have. We follow the Digital Personal Data Protection Act, 2023 of India.`,
  sections: [
    {
      title: 'What we collect',
      body: [
        '- Your name, email address and password. The password is stored in a scrambled form that we cannot read.',
        '- Your phone number and profile photo, only if you add them.',
        '- Your practice: poses and videos you finish, minutes practised, streaks, classes joined, badges earned, and the poses and videos you save as favourites.',
        '- Your settings, such as class reminders and your daily reminder time.',
        '- Your plan and payment status (for example trial, active or cancelled). We keep a record of each payment, but not your card or bank details.',
      ],
    },
    {
      title: 'Why we use it',
      body: [
        '- To create your account and keep it safe, and to check your email with a code.',
        '- To show your progress, favourites and plan, and to give you the right Free or Pro access.',
        '- To send emails you need, such as your verification code and password reset.',
        '- To send reminders you switch on.',
        '- To fix problems and improve the app.',
        'We do not sell your personal data, and we do not show ads.',
      ],
    },
    {
      title: 'Who we share it with',
      body: [
        'We use trusted companies to run Praana. They handle your data only to do their job for us:',
        '- Hosting and database services, to keep the app and your data running.',
        '- An email service (Brevo), to deliver our emails to you.',
        '- A payment partner, to take payments for Pro plans.',
        '- A file storage service, to keep photos and images.',
        'When you play a video from YouTube or Vimeo, that service may collect information under its own privacy policy.',
        'We may also share data if the law requires it, or to protect your safety or ours.',
      ],
    },
    {
      title: 'How long we keep it',
      body: [
        'We keep your data while your account is open. When you delete your account, we remove your profile, practice history, favourites and settings, and sign you out of every device. We may keep payment records for as long as tax and accounting law requires.',
      ],
    },
    {
      title: 'Keeping it safe',
      body: [
        'Your connection to our servers is encrypted, and passwords are stored scrambled. No system is perfectly safe, so please use a strong password and keep it private.',
      ],
    },
    {
      title: 'Your choices',
      body: [
        'You can:',
        '- See and change your name, email and phone on the Profile screen.',
        '- Switch reminders on or off on the Profile screen.',
        '- Remove favourites at any time.',
        '- Delete your account and data yourself: Profile, then Delete account.',
        `- Ask us for a copy of your data, or for help correcting it, by emailing ${SUPPORT_EMAIL} from your sign-up email.`,
        '- Withdraw your consent at any time. Some features will stop working without it.',
        'If you are not happy with our answer, you may complain to the Data Protection Board of India.',
      ],
    },
    {
      title: 'Children',
      body: [
        'Praana is meant for people aged 18 and over. A young person may use it only with a parent or guardian\'s consent and supervision. If you think a child has signed up without consent, tell us and we will delete the account.',
      ],
    },
    {
      title: 'Changes to this policy',
      body: [
        'We may update this policy. We will change the date at the top, and tell you in the app or by email when the change is important.',
      ],
    },
    {
      title: 'Contact us',
      body: [`Privacy questions or requests: ${SUPPORT_EMAIL}.`],
    },
  ],
};
