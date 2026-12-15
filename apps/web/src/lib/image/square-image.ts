/** Largest photo we try to read; the result is always a few KB. */
export const MAX_SOURCE_BYTES = 15 * 1024 * 1024;

export class ImageError extends Error {}

async function toBlob(canvas: HTMLCanvasElement, type: string, quality: number): Promise<Blob | null> {
  return new Promise((resolve) => canvas.toBlob(resolve, type, quality));
}

/**
 * Crops the centre of an image to a square and scales it down (profile photo).
 * Encodes WebP, or JPEG where the browser cannot (Safari), so the upload stays small.
 */
export async function squareImage(file: File, size = 256): Promise<Blob> {
  if (!file.type.startsWith("image/")) throw new ImageError("Choose an image file.");
  if (file.size > MAX_SOURCE_BYTES) throw new ImageError("That image is too big. Pick one under 15 MB.");

  let bitmap: ImageBitmap;
  try {
    bitmap = await createImageBitmap(file, { imageOrientation: "from-image" });
  } catch {
    throw new ImageError("We couldn't read that image. Try a JPEG, PNG or WebP.");
  }

  try {
    const side = Math.min(bitmap.width, bitmap.height);
    const canvas = document.createElement("canvas");
    canvas.width = size;
    canvas.height = size;
    const context = canvas.getContext("2d");
    if (!context) throw new ImageError("This browser can't process images.");
    context.imageSmoothingQuality = "high";
    context.drawImage(
      bitmap,
      (bitmap.width - side) / 2,
      (bitmap.height - side) / 2,
      side,
      side,
      0,
      0,
      size,
      size,
    );
    const webp = await toBlob(canvas, "image/webp", 0.85);
    if (webp?.type === "image/webp") return webp;
    const jpeg = await toBlob(canvas, "image/jpeg", 0.88);
    if (jpeg) return jpeg;
    throw new ImageError("This browser can't process images.");
  } finally {
    bitmap.close();
  }
}
