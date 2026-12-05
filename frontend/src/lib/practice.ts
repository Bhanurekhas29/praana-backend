/**
 * The timed Practice mode for an asana. Pure functions, so the rules are easy to test:
 * every step has a hold time in seconds, a tick counts one second down, and the next step
 * starts by itself. Only seconds that really ran count as practice, never skipped time.
 */

export type Phase = 'idle' | 'running' | 'paused' | 'finished';

export interface PracticeState {
  phase: Phase;
  step: number;       // index of the step being held
  remaining: number;  // seconds left on this step
  elapsed: number;    // seconds actually practised so far
}

/** Less than this much real practice is not logged. It stops "Skip, Skip, Skip" from earning credit. */
export const MIN_LOGGED_SECONDS = 30;

export const idle: PracticeState = { phase: 'idle', step: 0, remaining: 0, elapsed: 0 };

export function start(holds: number[]): PracticeState {
  if (!holds.length) return idle;
  return { phase: 'running', step: 0, remaining: holds[0], elapsed: 0 };
}

function moveOn(state: PracticeState, holds: number[]): PracticeState {
  const next = state.step + 1;
  if (next >= holds.length) return { ...state, phase: 'finished', remaining: 0 };
  return { ...state, step: next, remaining: holds[next] };
}

/** One second passes. Does nothing unless running. */
export function tick(state: PracticeState, holds: number[]): PracticeState {
  if (state.phase !== 'running') return state;
  const remaining = state.remaining - 1;
  const elapsed = state.elapsed + 1;
  if (remaining > 0) return { ...state, remaining, elapsed };
  return moveOn({ ...state, elapsed }, holds);
}

/** Jump to the next step. The seconds not held are not counted as practice. */
export function skip(state: PracticeState, holds: number[]): PracticeState {
  if (state.phase !== 'running' && state.phase !== 'paused') return state;
  return moveOn({ ...state, phase: 'running' }, holds);
}

export function pause(state: PracticeState): PracticeState {
  return state.phase === 'running' ? { ...state, phase: 'paused' } : state;
}

export function resume(state: PracticeState): PracticeState {
  return state.phase === 'paused' ? { ...state, phase: 'running' } : state;
}

/** Whole minutes to log for the practice, or 0 when it was too short to count. */
export function minutesFor(elapsedSeconds: number): number {
  if (elapsedSeconds < MIN_LOGGED_SECONDS) return 0;
  return Math.max(1, Math.round(elapsedSeconds / 60));
}

/** 25 -> "0:25", 125 -> "2:05" */
export function clock(seconds: number): string {
  const s = Math.max(0, Math.round(seconds));
  return `${Math.floor(s / 60)}:${String(s % 60).padStart(2, '0')}`;
}

/** Share of the current step still to go, 0 to 1 (for the ring). */
export function fractionLeft(state: PracticeState, holds: number[]): number {
  const hold = holds[state.step];
  return hold ? Math.min(1, Math.max(0, state.remaining / hold)) : 0;
}
