import { createElement } from 'react';

/** Browser version: a normal iframe. */
export function VideoEmbed({ url }: { url: string }) {
  return createElement('iframe', {
    src: url,
    title: 'Video player',
    allow: 'autoplay; fullscreen; picture-in-picture; encrypted-media',
    allowFullScreen: true,
    referrerPolicy: 'strict-origin-when-cross-origin',
    style: { position: 'absolute', top: 0, left: 0, width: '100%', height: '100%', border: 0 },
  });
}
