import React, { useEffect, useState } from 'react';
import { mediaUrl } from '../utils/mediaUrl';

/** Renders an uploaded avatar or its initials when the image is missing or fails. */
export default function Avatar({ src, initials, alt = '', imageClassName = '', fallbackClassName = 'avatar-fallback' }) {
  const [failed, setFailed] = useState(false);

  useEffect(() => setFailed(false), [src]);

  if (!src || failed) {
    return <span className={fallbackClassName}>{initials}</span>;
  }

  return (
    <img
      src={mediaUrl(src)}
      alt={alt}
      className={imageClassName}
      onError={() => setFailed(true)}
    />
  );
}
