# Praana app (React Native, Expo)

Expo SDK 58, Expo Router (file-based screens in `src/app/`), TypeScript. It talks to the Django API in [`../backend`](../backend/).

## What is built

| Screen | File |
|---|---|
| Breathing intro (7 seconds: "Breathe in", "Breathe out", then moves on to Welcome; has Skip; plays once each time the app opens; skipped if the phone has "reduce motion" on) | `src/app/intro.tsx` |
| Welcome | `src/app/welcome.tsx` |
| Create account, Log in, Forgot password | `src/app/(auth)/register.tsx`, `login.tsx`, `forgot-password.tsx` |
| Reset password (opened from the email link `praana://reset-password?uid=..&token=..`) | `src/app/reset-password.tsx` |
| Home (streak, live classes, asanas, videos, photos) | `src/app/(tabs)/index.tsx` |
| Profile (avatar and plan badge, Edit sheet for name, email and phone, stats card with the week bars, plan card, Achievements badges, My favourites, class and daily reminder switches with a time picker, About, Log out with a question first) | `src/app/(tabs)/profile.tsx`, `src/components/profile.tsx`, `src/components/EditProfile.tsx`, `src/lib/profile.ts` |
| My favourites (saved asanas and videos, tap to open, heart to remove, Pro items open the Plans pop-up) | `src/app/favorites.tsx` |
| Asana Library (search, filter chips, Free/Pro locks, paging) | `src/app/(tabs)/asanas.tsx` |
| Asana Detail (step-by-step picture, breathing cue, benefits, safety tip, favourite heart, Finish logs the practice) | `src/app/asana/[id].tsx` |
| Gallery (album tabs with counts, two-column photo wall, full-screen viewer with swipe, arrows and arrow keys; opened from Home's Gallery section) | `src/app/gallery.tsx`, `src/components/PhotoViewer.tsx` |
| Plans (3 plan cards with Best value and Save labels, Free vs Pro table, confirm sheet with a demo payment, "You are Pro" screen; for Pro members it becomes Manage plan with days left, Cancel plan and plan history; opened from every Pro lock and from Profile) | `src/app/plans.tsx`, `src/components/plans.tsx`, `src/lib/plans.ts` |
| Live classes (7-day strip, Live now card, Join on Zoom, Pro locks, rest days) | `src/app/(tabs)/live.tsx` |
| Video Library (featured video, Continue watching, a "From YouTube" shelf of free YouTube videos, search, chips including YouTube, Free/Pro locks, paging) | `src/app/(tabs)/videos.tsx` |
| Video Player (plays the admin's link, remembers where you stopped, Mark done, favourite, Up next) | `src/app/video/[id].tsx` |

Video playback: the admin pastes a normal YouTube, Vimeo or Bunny Stream link. `src/lib/video.ts` turns it into the embed address (and refuses any other website). On a phone the video plays in a web view (`react-native-webview`, `VideoEmbed.tsx`); in a browser it plays in an iframe (`VideoEmbed.web.tsx`).

Saving progress: the embedded players do not tell the app the exact time, so the app counts the seconds while the player is open and the app is in front, saves every 15 seconds and when you leave, and resumes from there. If someone pauses inside the video, the count keeps going, so the saved position can run ahead a little. Exact tracking needs each provider's player SDK, which can be added later if you need it.

Live classes: times and days are worked out in Indian time (IST) in `src/lib/format.ts`, the same on every phone, because classes are scheduled in IST and the API groups days that way. The screen reloads when the tab opens and once a minute, so the Join button turns on by itself 10 minutes before a class.

Plans and payment: the screen reads the plans and prices from the API, so changing a price in the admin changes the app. Payment is a demo for now (the server's `DEMO_PAYMENTS` switch); the UPI, card and net banking choices only look real. A member gets the free trial once, and the screen then says "Subscribe" instead of "Start free trial". Words and numbers (Indian money format, days left, button labels) are in `src/lib/plans.ts` with tests.

Reminders: the switches and the reminder time are saved on the server. They do not send notifications yet: that needs push notifications (Expo notifications plus a build on a real phone), which is a later step.

Pose pictures: when the admin has uploaded a picture, the app shows it. Until then it draws the outline figures from `src/lib/poseArt.ts` (the same drawings as the design mockups), so the demo data looks right.

How it hangs together:

- `src/api/client.ts` is the only code that talks to the API. It adds the login token, renews it when it expires, and turns errors into readable messages. It has its own tests (`npm test`).
- `src/api/index.ts` has one function per API call (`api.login`, `api.home` ...). `src/api/types.ts` describes what the API returns.
- `src/auth/AuthContext.tsx` keeps the signed-in member. `src/app/_layout.tsx` shows the sign-in screens or the tabs depending on that.
- Login tokens are kept in the phone's secure store (`expo-secure-store`). In a web browser they go in localStorage, for testing only.
- Colours and fonts are in `src/theme.ts` (the Praana brand from the mockups).

## Run it

1. Start the API (see `../backend/README.md`), loaded with `python manage.py seed_demo`. The demo member is `priya@example.com`, password `demo1234`.
2. In this folder:

```powershell
npm install
copy .env.example .env
npx expo start
```

Then press `w` for the browser, `a` for an Android emulator, or scan the QR code with the Expo Go app on your phone.

### Where the app finds the API

| Running on | API address |
|---|---|
| Web, iOS simulator | `http://localhost:8000` (default) |
| Android emulator | `http://10.0.2.2:8000` (default) |
| A real phone on the same Wi-Fi | your computer's address, set in `.env`: `EXPO_PUBLIC_API_URL=http://192.168.1.20:8000` |

For a real phone also start Django with `python manage.py runserver 0.0.0.0:8000` and add your computer's address to `ALLOWED_HOSTS` in `backend/.env`.

## Checks

```powershell
npm test            # API client tests (Node's built-in runner)
npm run typecheck   # TypeScript
npx expo-doctor     # project health
```

`npm run typecheck` starts node with `--no-turbofan --no-maglev` because TypeScript crashed with an out-of-memory error on a computer with 4 GB of RAM without it.

## Notes

- The password reset link uses the `praana://` scheme. Custom schemes do not work inside Expo Go, so test that link in a development build.
- The icon and splash are the 512 px logo for now. Stores need a 1024 px icon, so export a bigger one from the logo before publishing.
- The app and bundle ids (`android.package`, `ios.bundleIdentifier`) are not set yet. Pick them before the first Play Store build, because they can never change after publishing.
