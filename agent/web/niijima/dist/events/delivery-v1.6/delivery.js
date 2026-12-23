(() => {
  const notice = document.getElementById('ack');
  let timer;

  async function copyCommand(code) {
    try {
      await navigator.clipboard.writeText(code.textContent);
      return true;
    } catch {
      // Embedded browsers may not expose the Clipboard API. Keep the selection if copying fails.
      const selection = window.getSelection();
      selection.selectAllChildren(code);
      try {
        return document.execCommand('copy');
      } catch {
        return false;
      }
    }
  }

  for (const button of document.querySelectorAll('.slip button')) {
    const code = button.querySelector('code');
    button.setAttribute('aria-label', '复制指令 ' + code.textContent);
    button.addEventListener('click', async () => {
      const copied = await copyCommand(code);
      if (!copied) notice.textContent = '已选中指令，请手动复制';
      else if (code.querySelector('em')) notice.textContent = '已复制，请将 <订单号> 换成订单号';
      else notice.textContent = '已复制 ' + code.textContent;

      notice.hidden = false;
      clearTimeout(timer);
      timer = setTimeout(() => { notice.hidden = true; }, 2300);
    });
  }
})();
