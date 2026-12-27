// In-game downloads are intercepted by navigation.js, including middle-click.
(async () => {
  if (document.documentElement.classList.contains('in-game')) return;
  const response = await fetch('/launcher/packs/latest.json', { cache: 'no-cache' });
  if (!response.ok) return;
  const { channels, launcher, pcl2 } = await response.json();
  const downloads = {
    pcl: channels?.pcl,
    fcl: channels?.fcl,
    launcherInstaller: launcher?.installer,
    pcl2Installer: pcl2?.installer,
  };
  for (const link of document.querySelectorAll('a[data-release]')) {
    const kind = link.dataset.release;
    const records = downloads?.[kind];
    if (!records) continue;
    let latest = 0n;
    for (const key of Object.keys(records)) {
      if (!/^[1-9]\d{0,19}$/.test(key)) continue;
      const id = BigInt(key);
      if (id < 2n ** 64n && id > latest) latest = id;
    }
    if (!latest) continue;
    const name = records[latest]?.file;
    const extension = kind === 'pcl' ? '.p.zip' : kind === 'fcl' ? '.f.zip' : '.exe';
    if (typeof name !== 'string' || !name.endsWith(extension) || /[\\/:?#%\x00-\x1f]/.test(name)) continue;
    link.href = '/v3/download/' + encodeURIComponent(name);
    if (!link.hasAttribute('download')) link.download = name;
    link.removeAttribute('aria-disabled');
  }
})().catch(error => console.warn('Unable to load Niijima downloads', error));
