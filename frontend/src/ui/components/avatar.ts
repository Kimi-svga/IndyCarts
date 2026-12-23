export function createTelegramAvatar(username: string, className = ''): HTMLDivElement {
  const avatar = document.createElement('div');
  avatar.className = ['tg-avatar', className].filter(Boolean).join(' ');

  const showFallback = () => {
    avatar.innerHTML = '<iconify-icon icon="lucide:user" width="24" height="24"></iconify-icon>';
  };

  const photoUrl = window.Telegram?.WebApp.initDataUnsafe?.user?.photo_url;
  if (!photoUrl) {
    showFallback();
    return avatar;
  }

  const image = document.createElement('img');
  image.src = photoUrl;
  image.alt = username ? `@${username}` : 'Telegram avatar';
  image.loading = 'eager';
  image.decoding = 'async';
  image.referrerPolicy = 'no-referrer';
  image.draggable = false;
  image.addEventListener('error', showFallback, { once: true });
  avatar.appendChild(image);

  return avatar;
}
