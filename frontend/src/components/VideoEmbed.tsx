import { StyleSheet } from 'react-native';
import { WebView } from 'react-native-webview';

import { isPlayerHost } from '@/lib/video';

/** Phone version: the video page is shown inside a web view. It cannot leave the known video sites. */
export function VideoEmbed({ url }: { url: string }) {
  return (
    <WebView
      source={{ uri: url }}
      style={StyleSheet.absoluteFill}
      javaScriptEnabled
      allowsInlineMediaPlayback
      allowsFullscreenVideo
      mediaPlaybackRequiresUserAction={false}
      originWhitelist={['https://*']}
      onShouldStartLoadWithRequest={(request) => isPlayerHost(request.url) || request.url === 'about:blank'}
      setSupportMultipleWindows={false}
      accessibilityLabel="Video player"
    />
  );
}
