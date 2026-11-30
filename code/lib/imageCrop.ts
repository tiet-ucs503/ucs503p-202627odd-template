import sharp from "sharp";
import { readExif, type ExifMeta } from "./exif";
import type { BBox } from "./schema";

const MAX_DIM = 1280;

export async function normalizeUpload(
  raw: Buffer,
  _mimeType?: string
): Promise<{
  buffer: Buffer;
  mimeType: string;
  width: number;
  height: number;
  exif: ExifMeta;
}> {
  const exif = await readExif(raw);
  const img = sharp(raw, { limitInputPixels: 100_000_000 }).rotate();
  const meta = await img.metadata();
  const resized = img
    .resize({ width: MAX_DIM, height: MAX_DIM, fit: "inside", withoutEnlargement: true })
    .jpeg({ quality: 82 });
  const buffer = await resized.toBuffer();
  const outMeta = await sharp(buffer).metadata();
  return {
    buffer,
    mimeType: "image/jpeg",
    width: outMeta.width ?? meta.width ?? 1024,
    height: outMeta.height ?? meta.height ?? 1024,
    exif,
  };
}

export async function cropFromBBox(
  buffer: Buffer,
  bbox: BBox
): Promise<{ buffer: Buffer; mimeType: string }> {
  const meta = await sharp(buffer).metadata();
  const w = meta.width ?? 1024;
  const h = meta.height ?? 1024;
  const [ymin, xmin, ymax, xmax] = bbox;
  const left = Math.max(0, Math.min(w - 1, Math.floor(xmin * w)));
  const top = Math.max(0, Math.min(h - 1, Math.floor(ymin * h)));
  const width = Math.max(16, Math.min(w - left, Math.ceil((xmax - xmin) * w)));
  const height = Math.max(16, Math.min(h - top, Math.ceil((ymax - ymin) * h)));

  const cropped = await sharp(buffer)
    .extract({ left, top, width, height })
    .jpeg({ quality: 90 })
    .toBuffer();

  return { buffer: cropped, mimeType: "image/jpeg" };
}

export function bufferToDataUrl(buffer: Buffer, mimeType: string): string {
  return `data:${mimeType};base64,${buffer.toString("base64")}`;
}
