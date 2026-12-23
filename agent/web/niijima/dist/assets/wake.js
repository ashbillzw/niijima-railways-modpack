(() => {
  const button = document.querySelector('button');
  const strings = {
    zh: ['远程启动', button.textContent, '发送中…', '已发送唤醒指令', '请稍后再试', '发送失败，请稍后重试'],
    en: ['Remote start', 'Send wake request', 'Sending…', 'Wake request sent', 'Try again shortly', 'Send failed. Try again later.'],
    ja: ['リモート起動', '起動信号を送信', '送信中…', '起動信号を送信しました', 'しばらくしてから再試行', '送信失敗。後でもう一度お試しください']
  };
  const locale = document.documentElement.lang.split('-')[0];
  const [title, label, sending, sent, retry, failed] = strings[locale] || strings.zh;
  document.title = title;
  if (locale === 'en' || locale === 'ja') document.documentElement.lang = locale;
  button.textContent = label;
  button.addEventListener('click', async () => {
    if (button.disabled) return;
    button.disabled = true;
    button.textContent = sending;
    const controller = new AbortController();
    const timeout = setTimeout(() => controller.abort(), 10000);
    try {
      const response = await fetch('/wake/send', {
        method: 'POST',
        mode: 'same-origin',
        redirect: 'error',
        headers: { 'X-Niijima-Wake': '1' },
        signal: controller.signal
      });
      if (response.status === 204) button.textContent = sent;
      else if (response.status === 429) button.textContent = retry;
      else throw new Error();
    } catch {
      button.textContent = failed;
    } finally {
      clearTimeout(timeout);
      setTimeout(() => {
        button.textContent = label;
        button.disabled = false;
      }, 5000);
    }
  });
})();
