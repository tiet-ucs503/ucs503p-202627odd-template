'use client';

import { useEffect, useState } from 'react';
import { cx } from '@/components/ui';

const LOCAL_CROP_PHOTOS: Record<string, string> = {
  onion: '/crops/onion.jpg',
  tomato: '/crops/tomato.jpg',
  wheat: '/crops/wheat.jpg',
  rice: '/crops/rice.jpg',
};

/** Reliable CDN art when local public files are unavailable. */
const CDN_CROP_PHOTOS: Record<string, string> = {
  onion:
    'https://images.unsplash.com/photo-1508747703725-719777637510?w=1200&auto=format&fit=crop&q=80',
  tomato:
    'https://images.unsplash.com/photo-1592924357228-91a4daadcfea?w=1200&auto=format&fit=crop&q=80',
  wheat:
    'https://images.unsplash.com/photo-1574323347407-f5e1ad6d020b?w=1200&auto=format&fit=crop&q=80',
  rice:
    'https://images.unsplash.com/photo-1586201375761-83865001e31c?w=1200&auto=format&fit=crop&q=80',
  potato:
    'https://images.unsplash.com/photo-1518977676601-b53f82aba655?w=1200&auto=format&fit=crop&q=80',
  greenpeas:
    'https://upload.wikimedia.org/wikipedia/commons/9/91/Green_pea_pods.jpg',
  peas:
    'https://upload.wikimedia.org/wikipedia/commons/9/91/Green_pea_pods.jpg',
  cardamom:
    'https://upload.wikimedia.org/wikipedia/commons/8/82/Green_Cardamom_Pods.jpg',
  mango:
    'https://images.unsplash.com/photo-1553279768-865429fa0078?w=1200&auto=format&fit=crop&q=80',
  dragonfruit:
    'https://images.unsplash.com/photo-1527325678964-54921661f888?w=1200&auto=format&fit=crop&q=80',
  apple:
    'https://images.unsplash.com/photo-1560806887-1e4cd0b6cbd6?w=1200&auto=format&fit=crop&q=80',
  kinnow:
    'https://images.unsplash.com/photo-1582979512210-99b6a53386f9?w=1200&auto=format&fit=crop&q=80',
  chana:
    'https://upload.wikimedia.org/wikipedia/commons/e/e6/Chickpeas-whole-split.jpg',
  moong:
    'https://upload.wikimedia.org/wikipedia/commons/8/86/Mung_beans_%28Vigna_radiata%29.jpg',
  mustard:
    'https://upload.wikimedia.org/wikipedia/commons/3/35/Sa_yellow_mustard.jpg',
  cumin:
    'https://upload.wikimedia.org/wikipedia/commons/6/61/Whole_Cumin_Seeds.jpg',
  turmeric:
    'https://upload.wikimedia.org/wikipedia/commons/5/5b/Curcuma_longa_roots.jpg',
  redchilli:
    'https://images.unsplash.com/photo-1588252303782-cb80119abd6d?w=1200&auto=format&fit=crop&q=80',
  groundnut:
    'https://images.unsplash.com/photo-1567892328021-e855519808d2?w=1200&auto=format&fit=crop&q=80',
  bajra:
    'https://images.unsplash.com/photo-1639086407827-0dadcd5718c9?w=1200&auto=format&fit=crop&q=80',
};

const DEFAULT_LOCAL = '/crops/wheat.jpg';
const DEFAULT_CDN = CDN_CROP_PHOTOS.wheat;

/** Tiny / corrupt uploads (common after smoke tests) often still HTTP 200. */
const MIN_VALID_PX = 48;

function matchCropKey(crop: string): string | null {
  const normalized = crop.trim().toLowerCase().replace(/[^a-z0-9]/g, '');
  if (normalized in CDN_CROP_PHOTOS) {
    return normalized;
  }
  for (const key of Object.keys(CDN_CROP_PHOTOS)) {
    if (normalized.includes(key) || key.includes(normalized)) return key;
  }
  return null;
}

export function cropPhotoFallback(crop: string): string {
  const normalized = crop.trim().toLowerCase();
  if (normalized in LOCAL_CROP_PHOTOS) {
    return LOCAL_CROP_PHOTOS[normalized];
  }
  const key = matchCropKey(crop);
  return key && key in CDN_CROP_PHOTOS ? CDN_CROP_PHOTOS[key] : DEFAULT_LOCAL;
}

function cropCdnFallback(crop: string): string {
  const key = matchCropKey(crop);
  return key && key in CDN_CROP_PHOTOS ? CDN_CROP_PHOTOS[key] : DEFAULT_CDN;
}

export function ListingPhoto({
  crop,
  src,
  className,
}: {
  crop: string;
  src?: string;
  className?: string;
}) {
  const local = cropPhotoFallback(crop);
  const cdn = cropCdnFallback(crop);
  const [source, setSource] = useState<string>(src || local);

  useEffect(() => {
    // eslint-disable-next-line react-hooks/set-state-in-effect
    setSource(src || local);
  }, [src, local]);

  function advanceFallback(current: string): string {
    if (src && current === src) return local;
    if (current === local && local !== cdn) return cdn;
    return current;
  }

  return (
    // eslint-disable-next-line @next/next/no-img-element
    <img
      src={source}
      alt={crop}
      referrerPolicy="no-referrer"
      className={cx('h-full w-full object-cover', className)}
      onError={() => {
        setSource((current) => advanceFallback(current));
      }}
      onLoad={(event) => {
        const img = event.currentTarget;
        if (img.naturalWidth > 0 && img.naturalWidth < MIN_VALID_PX) {
          setSource((current) => advanceFallback(current));
        }
      }}
    />
  );
}
