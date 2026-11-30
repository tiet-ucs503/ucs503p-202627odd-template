import exifr from "exifr";

export type ExifMeta = {
  lat?: number | null;
  lon?: number | null;
  altitudeM?: number | null;
  takenAt?: number | null;
  make?: string | null;
  model?: string | null;
};

export const EMPTY_EXIF: ExifMeta = {
  lat: null,
  lon: null,
  altitudeM: null,
  takenAt: null,
  make: null,
  model: null,
};

export async function readExif(buffer: Buffer): Promise<ExifMeta> {
  try {
    const parsed = await exifr.parse(buffer, {
      gps: true,
      pick: ["latitude", "longitude", "GPSAltitude", "DateTimeOriginal", "CreateDate", "Make", "Model"],
    });
    if (!parsed || typeof parsed !== "object") return { ...EMPTY_EXIF };
    const dt = parsed.DateTimeOriginal ?? parsed.CreateDate;
    const takenAt = dt instanceof Date && !Number.isNaN(dt.getTime()) ? dt.getTime() : null;
    return {
      lat: typeof parsed.latitude === "number" ? parsed.latitude : null,
      lon: typeof parsed.longitude === "number" ? parsed.longitude : null,
      altitudeM: typeof parsed.GPSAltitude === "number" ? parsed.GPSAltitude : null,
      takenAt,
      make: typeof parsed.Make === "string" ? parsed.Make.trim() : null,
      model: typeof parsed.Model === "string" ? parsed.Model.trim() : null,
    };
  } catch {
    return { ...EMPTY_EXIF };
  }
}
