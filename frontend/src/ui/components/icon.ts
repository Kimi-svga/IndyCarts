export function lucideIcon(name: string | null | undefined, fallback = 'circle'): string {
  const value = name?.trim().toLowerCase() ?? '';
  const candidate = value.startsWith('lucide:') ? value.slice(7) : value;
  if (!candidate || !/^[a-z0-9-]+$/.test(candidate)) {
    return `lucide:${fallback}`;
  }
  return `lucide:${candidate}`;
}

export function iconHtml(name: string | null | undefined, size = 18): string {
  return `<iconify-icon icon="${lucideIcon(name)}" width="${size}" height="${size}" aria-hidden="true"></iconify-icon>`;
}
