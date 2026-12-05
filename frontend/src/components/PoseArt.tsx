import { Image, Text } from 'react-native';
import Svg, { Path } from 'react-native-svg';

import { poseFigure, poseStep } from '@/lib/poseArt';
import { colors } from '@/theme';

/**
 * The picture of a pose.
 *  - If the admin uploaded a picture (a photo of the instructor), that is shown.
 *  - Otherwise the app draws the outline figure (and, for a step, highlights what the step adds).
 */
export function PoseArt({
  name, size = 100, step, imageUri, dim, fill,
}: { name: string; size?: number; step?: number; imageUri?: string | null; dim?: boolean; fill?: boolean }) {
  if (imageUri) {
    // fill: a real photo that covers its whole frame (cropped to fit). Without it, the picture is shown whole inside a square.
    if (fill) return <Image source={{ uri: imageUri }} style={{ width: '100%', height: '100%', opacity: dim ? 0.4 : 1 }} resizeMode="cover" accessibilityLabel={name} />;
    return <Image source={{ uri: imageUri }} style={{ width: size, height: size, opacity: dim ? 0.4 : 1 }} resizeMode="contain" />;
  }

  const parts = step !== undefined ? poseStep(name, step) : null;
  const base = parts ? parts.base : poseFigure(name);
  if (!base && !parts) {
    return <Text style={{ fontSize: size * 0.45, opacity: dim ? 0.4 : 1 }}>🧘</Text>;
  }

  return (
    <Svg width={size} height={size} viewBox="0 0 100 100" opacity={dim ? 0.4 : 1}>
      <Path d="M6 94H94" stroke="#9FB8AE" strokeWidth={2.5} strokeLinecap="round" fill="none" />
      {(base ?? []).map((d, i) => (
        <Path key={`b${i}`} d={d} stroke={colors.forest} strokeWidth={5} strokeLinecap="round" strokeLinejoin="round" fill="none" />
      ))}
      {(parts?.hi ?? []).map((d, i) => (
        <Path key={`h${i}`} d={d} stroke={colors.saffron} strokeWidth={6} strokeLinecap="round" strokeLinejoin="round" fill="none" />
      ))}
    </Svg>
  );
}
