window.addEventListener('DOMContentLoaded', () => {
  const button=document.getElementById('installApp');
  const dialog=document.getElementById('installHelp');
  const message=document.getElementById('installHelpText');
  let promptEvent;
  const standalone=() => window.matchMedia('(display-mode: standalone)').matches || navigator.standalone === true;
  const refresh=() => button.classList.toggle('hidden',standalone());
  refresh();
  window.addEventListener('beforeinstallprompt',(event) => {
    event.preventDefault();
    promptEvent=event;
    refresh();
  });
  window.addEventListener('appinstalled',() => { promptEvent=null; refresh(); });
  document.getElementById('closeInstallHelp').addEventListener('click',() => dialog.close());
  button.addEventListener('click',async () => {
    if(promptEvent) {
      const current=promptEvent;
      promptEvent=null;
      await current.prompt();
      await current.userChoice;
      refresh();
      return;
    }
    const ios=/iPhone|iPad|iPod/.test(navigator.userAgent) || (navigator.platform==='MacIntel' && navigator.maxTouchPoints>1);
    const embedded=/FBAN|FBAV|Messenger|Instagram|Line\//i.test(navigator.userAgent);
    message.textContent=embedded
      ? '請先從右上角選單選擇「以 Safari 開啟」或「以 Chrome 開啟」，再將網站加入手機主畫面。'
      : ios
        ? '請用 Safari 開啟本網站，點「分享」，再選「加入主畫面」，最後點「加入」。之後就能從桌面圖示開啟。'
        : '請用 Chrome 開啟本網站，在選單中選「安裝應用程式」或「加到主畫面」。';
    dialog.showModal();
  });
});
window.addEventListener('load',() => {
  if('serviceWorker' in navigator && window.isSecureContext) {
    navigator.serviceWorker.register('./sw.js',{scope:'./',updateViaCache:'none'})
      .catch(() => { /* The online activity remains usable if browser caching is unavailable. */ });
  }
});
