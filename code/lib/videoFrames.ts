export async function extractFrames(
  videoFile: File,
  opts?: { frameCount?: number; onProgress?: (done: number, total: number) => void }
): Promise<File[]> {
  const frameCount = Math.max(1, Math.min(24, opts?.frameCount ?? 8));
  const url = URL.createObjectURL(videoFile);
  const video = document.createElement("video");
  video.muted = true;
  video.playsInline = true;
  video.preload = "auto";
  video.src = url;

  try {
    await new Promise<void>((resolve, reject) => {
      video.onloadedmetadata = () => resolve();
      video.onerror = () => reject(new Error("Could not load video metadata"));
    });

    const duration = Number.isFinite(video.duration) && video.duration > 0 ? video.duration : 1;
    const canvas = document.createElement("canvas");
    canvas.width = video.videoWidth || 1280;
    canvas.height = video.videoHeight || 720;
    const ctx = canvas.getContext("2d");
    if (!ctx) throw new Error("Canvas 2D context unavailable");

    const baseName = videoFile.name.replace(/\.[^.]+$/, "");
    const files: File[] = [];

    for (let i = 0; i < frameCount; i++) {
      const t = frameCount === 1 ? duration * 0.5 : (duration * (i + 0.5)) / frameCount;
      video.currentTime = Math.min(duration - 0.05, Math.max(0, t));
      await new Promise<void>((resolve) => {
        video.onseeked = () => resolve();
      });
      ctx.drawImage(video, 0, 0, canvas.width, canvas.height);
      const blob = await new Promise<Blob>((resolve, reject) => {
        canvas.toBlob(
          (b) => (b ? resolve(b) : reject(new Error("Frame capture failed"))),
          "image/jpeg",
          0.9
        );
      });
      files.push(
        new File([blob], `${baseName}-frame-${String(i + 1).padStart(2, "0")}.jpg`, {
          type: "image/jpeg",
        })
      );
      opts?.onProgress?.(i + 1, frameCount);
    }

    return files;
  } finally {
    URL.revokeObjectURL(url);
  }
}
