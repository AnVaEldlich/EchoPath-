/**
 * Sends a file straight to object storage with a presigned URL (the file never goes through
 * the API). Send the headers exactly as given: they are part of the signature.
 */
export async function putToStorage(url: string, headers: Record<string, string>, body: Blob) {
  let response: Response;
  try {
    response = await fetch(url, { method: "PUT", headers, body });
  } catch {
    throw new Error("We couldn't reach the file storage. Check your connection and try again.");
  }
  if (!response.ok) throw new Error("The file storage rejected the upload. Try again.");
}
