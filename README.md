# 銀髮伸展小教室 WebAR 原型

## 本機預覽

在此資料夾啟動任一靜態網站伺服器，例如：

```powershell
node preview-server.mjs
```

開啟終端顯示的 localhost 網址。頁面需要網路載入 A-Frame 與 AR.js。

## AR 圖卡

目前使用 AR.js 內建的 Hiro marker。用另一個螢幕顯示或列印 Hiro 圖卡後，讓相機完整拍到圖卡即可。若只想檢查介面流程，可點「沒有圖卡？開啟本機示範」。

## 活動內容

1. 雙手向前抬舉：緩慢向前抬起雙手，至舒適高度後放下。
2. 手肘彎曲伸直：雙手慢慢彎曲靠近肩膀，再自然伸直。
3. 手掌張開與握拳：慢慢張開五指，再輕輕握拳。

支援重播、上一步、完成後重新開始。按鈕立即切換關卡，角色動畫以約 0.55 秒混合銜接。第三關示範模式會平滑放大角色。

## 人物與動畫

`assets/stretch-coach.glb` 包含角色、材質及五段動畫：

- 待機動作：Dwarf Idle
- 雙手向前抬舉
- 手肘彎曲伸直
- 手掌張開與握拳：手指姿勢參考 Walking Backwards
- 完成慶祝：Rumba Dancing

使用者提供的 Mixamo FBX 原檔及 Blender 工作檔未包含在儲存庫。`tools/` 保留 Blender 製作、整合與驗證腳本。

## 網站部署

這是純靜態網站，根目錄的 `index.html` 可供 GitHub Pages 或其他靜態網站服務使用。相機功能須透過 HTTPS 或本機 localhost 開啟；一般 HTTP 區網網址可能無法取得相機權限。

尚未完成手機實機圖卡辨識測試。
