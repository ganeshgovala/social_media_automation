// Map a creative's disk image_path (e.g. ".../generated_creatives/post_5/x.png")
// to the web URL served by the backend's /creatives static mount.
export function creativeWebUrl(path: string | null | undefined): string | null {
  if (!path) return null;
  const norm = path.replace(/\\/g, "/");
  const marker = "generated_creatives/";
  const idx = norm.indexOf(marker);
  const tail = idx !== -1 ? norm.slice(idx + marker.length) : norm.split("/").pop();
  return `/creatives/${tail}`;
}
