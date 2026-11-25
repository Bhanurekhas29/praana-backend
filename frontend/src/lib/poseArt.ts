/**
 * Outline drawings of the poses, as SVG path strings (100 x 100 box), from the design mockups.
 *
 * Until the admin uploads real pictures (cover_image and step images), the app draws these.
 * A step is drawn as "what is already there" (base, green) plus "what this step adds" (hi, gold).
 * No React or Expo imports here, so it can be tested on its own.
 */

/** A circle (the head) as a path. */
export function circle(x: number, y: number, r: number): string {
  return `M${x - r} ${y}a${r} ${r} 0 1 0 ${2 * r} 0a${r} ${r} 0 1 0 ${-2 * r} 0`;
}

export interface Parts {
  base: string[];
  hi: string[];
}

// ---- the parts of each pose
const mountain = { legs: 'M50 62L44 92M50 62L56 92', body: 'M50 25V62', head: circle(50, 17, 8), armsDown: 'M50 34L38 58M50 34L62 58', armsUp: 'M50 34L40 8M50 34L60 8' };
const tree = { stand: 'M50 62V92', body: 'M50 30V62', head: circle(50, 20, 8), foot: 'M50 64L68 72L52 82', prayer: 'M50 34L42 44L50 50M50 34L58 44L50 50', armsUp: 'M50 34L40 20L50 8M50 34L60 20L50 8' };
const easy = { legs: 'M50 66L24 78L44 86M50 66L76 78L56 86', body: 'M50 38V66', head: circle(50, 29, 8), arms: 'M50 46L34 64M50 46L66 64', breath: 'M34 16Q50 6 66 16M28 24Q50 2 72 24' };
const child = { legs: 'M68 70L64 88L86 88', back: 'M30 72Q50 56 68 70', head: circle(22, 78, 8), arms: 'M30 78L8 88' };

const mountainFull = [mountain.legs, mountain.body, mountain.head, mountain.armsDown];
const treeFull = [tree.stand, tree.body, tree.head, tree.foot, tree.armsUp];
const easyFull = [easy.legs, easy.body, easy.head, easy.arms];
const childFull = [child.legs, child.back, child.head, child.arms];

/** The finished pose, for the library cards. Keyed by the pose's English name. */
const FIGURES: Record<string, string[]> = {
  Mountain: mountainFull,
  Tree: treeFull,
  'Easy Pose': easyFull,
  "Child's Pose": childFull,
  'Warrior II': [circle(50, 22, 8), 'M50 32V62', 'M50 42L14 42M50 42L86 42', 'M50 62L28 70L26 92M50 62L78 92'],
  'Downward Dog': [circle(30, 68, 7), 'M14 90L56 32L92 90'],
  Cobra: [circle(32, 32, 8), 'M50 84Q40 62 36 44', 'M92 86L50 84', 'M40 62L38 86'],
  Bridge: [circle(12, 82, 7), 'M26 84L56 50L76 62L72 90', 'M26 88L58 88'],
  Chair: [circle(44, 22, 8), 'M46 31L54 58', 'M48 38L36 12', 'M54 58L72 70L56 92'],
  Plank: [circle(18, 44, 8), 'M28 54L88 76', 'M30 56L30 92', 'M88 76L90 92'],
};

/** The step-by-step drawings (the four free poses have them). */
const STEPS: Record<string, Parts[]> = {
  Mountain: [
    { base: [], hi: [mountain.legs] },
    { base: [mountain.legs], hi: [mountain.body, mountain.head] },
    { base: [mountain.legs, mountain.body, mountain.head], hi: [mountain.armsDown] },
    { base: [mountain.legs, mountain.body, mountain.head], hi: [mountain.armsUp] },
  ],
  Tree: [
    { base: [], hi: [tree.stand, tree.body, tree.head] },
    { base: [tree.stand, tree.body, tree.head], hi: [tree.foot] },
    { base: [tree.stand, tree.body, tree.head, tree.foot], hi: [tree.prayer] },
    { base: [tree.stand, tree.body, tree.head, tree.foot], hi: [tree.armsUp] },
  ],
  'Easy Pose': [
    { base: [], hi: [easy.legs] },
    { base: [easy.legs], hi: [easy.body, easy.head] },
    { base: [easy.legs, easy.body, easy.head], hi: [easy.arms] },
    { base: [easy.legs, easy.body, easy.head, easy.arms], hi: [easy.breath] },
  ],
  "Child's Pose": [
    { base: [], hi: [child.legs] },
    { base: [child.legs], hi: [child.back] },
    { base: [child.legs, child.back], hi: [child.head] },
    { base: [child.legs, child.back, child.head], hi: [child.arms] },
  ],
};

export function poseFigure(name: string): string[] | null {
  return FIGURES[name] ?? null;
}

/** Drawing for step number `index` (0 = first step), or null if there is none for this pose. */
export function poseStep(name: string, index: number): Parts | null {
  return STEPS[name]?.[index] ?? null;
}

export function stepCount(name: string): number {
  return STEPS[name]?.length ?? 0;
}
