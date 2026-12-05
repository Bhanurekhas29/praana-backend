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
const tree = { stand: 'M50 62V92', body: 'M50 30V62', head: circle(50, 20, 8), foot: 'M50 64L68 72L52 82', footOther: 'M50 64L32 72L48 82', prayer: 'M50 34L42 44L50 50M50 34L58 44L50 50', armsUp: 'M50 34L40 20L50 8M50 34L60 20L50 8' };
const easy = { legs: 'M50 66L24 78L44 86M50 66L76 78L56 86', body: 'M50 38V66', head: circle(50, 29, 8), arms: 'M50 46L34 64M50 46L66 64', breath: 'M34 16Q50 6 66 16M28 24Q50 2 72 24' };
const child = { legs: 'M68 70L64 88L86 88', back: 'M30 72Q50 56 68 70', head: circle(22, 78, 8), arms: 'M30 78L8 88' };

// the six Pro poses
const warrior = { legs: 'M50 62L28 70L26 92M50 62L78 92', legsOther: 'M50 62L72 70L74 92M50 62L22 92', body: 'M50 32V62', head: circle(50, 22, 8), arms: 'M50 42L14 42M50 42L86 42', gaze: 'M10 32L3 27', gazeOther: 'M90 32L97 27' };
const dog = { arms: 'M14 90L35 61', spine: 'M35 61L56 32', legs: 'M56 32L92 90', head: circle(30, 68, 7), breath: 'M62 18Q68 10 76 14M66 28Q72 22 80 26' };
const cobra = { legs: 'M92 86L50 84', arms: 'M40 62L38 86', chest: 'M50 84Q40 62 36 44', head: circle(32, 32, 8), breath: 'M18 20L10 15M16 32L6 32' };
const bridge = { head: circle(12, 82, 7), floor: 'M26 88L58 88', legs: 'M56 50L76 62L72 90', back: 'M26 84L56 50', breath: 'M44 30Q50 22 58 26M50 40Q56 32 64 36' };
const chair = { legs: 'M54 58L72 70L56 92', torso: 'M46 31L54 58', head: circle(44, 22, 8), arms: 'M48 38L36 12', breath: 'M62 28Q68 22 76 26M66 40Q72 34 80 38' };
const plank = { arms: 'M30 56L30 92', toes: 'M88 76L90 92', body: 'M28 54L88 76', head: circle(18, 44, 8), breath: 'M44 36Q50 28 58 32M52 46Q58 38 66 42' };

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
  'Warrior II': [warrior.head, warrior.body, warrior.arms, warrior.legs],
  'Downward Dog': [dog.head, 'M14 90L56 32L92 90'],
  Cobra: [cobra.head, cobra.chest, cobra.legs, cobra.arms],
  Bridge: [bridge.head, 'M26 84L56 50L76 62L72 90', bridge.floor],
  Chair: [chair.head, chair.torso, chair.arms, chair.legs],
  Plank: [plank.head, plank.body, plank.arms, plank.toes],
};

/** The step-by-step drawings (every pose has them). */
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
    // second side: the same pose on the other leg (the foot comes up on the opposite side)
    { base: [tree.stand, tree.body, tree.head], hi: [tree.footOther] },
    { base: [tree.stand, tree.body, tree.head, tree.footOther], hi: [tree.armsUp] },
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
  'Warrior II': [
    { base: [], hi: [warrior.legs] },
    { base: [warrior.legs], hi: [warrior.body, warrior.head] },
    { base: [warrior.legs, warrior.body, warrior.head], hi: [warrior.arms] },
    { base: [warrior.legs, warrior.body, warrior.head, warrior.arms], hi: [warrior.gaze] },
    // second side: the same pose with the legs the other way round
    { base: [warrior.body, warrior.head, warrior.arms], hi: [warrior.legsOther] },
    { base: [warrior.legsOther, warrior.body, warrior.head, warrior.arms], hi: [warrior.gazeOther] },
  ],
  'Downward Dog': [
    { base: [], hi: [dog.arms] },
    { base: [dog.arms], hi: [dog.spine] },
    { base: [dog.arms, dog.spine], hi: [dog.legs] },
    { base: [dog.arms, dog.spine, dog.legs], hi: [dog.head] },
    { base: [dog.arms, dog.spine, dog.legs, dog.head], hi: [dog.breath] },
  ],
  Cobra: [
    { base: [], hi: [cobra.legs] },
    { base: [cobra.legs], hi: [cobra.arms] },
    { base: [cobra.legs, cobra.arms], hi: [cobra.chest, cobra.head] },
    { base: [cobra.legs, cobra.arms, cobra.chest, cobra.head], hi: [cobra.breath] },
  ],
  Bridge: [
    { base: [], hi: [bridge.head, bridge.floor] },
    { base: [bridge.head, bridge.floor], hi: [bridge.legs] },
    { base: [bridge.head, bridge.floor, bridge.legs], hi: [bridge.back] },
    { base: [bridge.head, bridge.floor, bridge.legs, bridge.back], hi: [bridge.breath] },
  ],
  Chair: [
    { base: [], hi: [chair.legs] },
    { base: [chair.legs], hi: [chair.torso, chair.head] },
    { base: [chair.legs, chair.torso, chair.head], hi: [chair.arms] },
    { base: [chair.legs, chair.torso, chair.head, chair.arms], hi: [chair.breath] },
  ],
  Plank: [
    { base: [], hi: [plank.arms] },
    { base: [plank.arms], hi: [plank.toes] },
    { base: [plank.arms, plank.toes], hi: [plank.body] },
    { base: [plank.arms, plank.toes, plank.body], hi: [plank.head] },
    { base: [plank.arms, plank.toes, plank.body, plank.head], hi: [plank.breath] },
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
