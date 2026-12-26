# MGS Ground Zeroes（Steam）繁體中文模組

目前版本：**Beta 0.3**（測試階段，**AI 協助製作**）

> **本繁體中文模組由 AI 製作**：翻譯、程式與文件由 AI（Anthropic 的 Claude）協助製作，並經製作者逐步檢視與修正；仍可能有誤譯、不通順或用詞不一致，歡迎回報。

> **本繁體中文模組以日文版為翻譯來源**，適用於 Steam 的《METAL GEAR SOLID V: GROUND ZEROES》。

非官方的玩家自製繁體中文模組。

## 繁體中文模組內容
- 劇情字幕、無線電、錄音帶與任務文字，由日文原文翻譯。
- 字型：重新製作的繁體字形（英文、數字與標點一併調整）。
- 圖片：片尾歌詞畫面、CESA 警告、語言選擇畫面、人物字卡。
- 用語依 PW、官方繁體中文（MGS Delta、MGSV 繁中版）的定案譯名統一。
- 未翻譯：未列在上面的圖片與影片維持原樣。

## 安裝需求
- 自備正版遊戲（Steam）、日文版資料（遊戲未被其他 MOD 或其他繁中包修改過）。
- 硬碟暫存空間約 6 GB、安裝時間約數分鐘；安裝前請關閉遊戲。
- 若已安裝其他繁中包，請先用 Steam「驗證遊戲檔案完整性」還原，否則安裝程式會因原檔不符而停止（不會改動任何檔案）。

## 安裝
執行安裝程式，依畫面步驟（免責聲明 → 選擇遊戲資料夾 → 安裝）。
命令列：`zhtw_gz_installer.py --cli --accept install --game "<遊戲資料夾>"`；動作為 `install`、`remove`、`status`、`jp`、`zh`（命令列視同已同意免責聲明）。
安裝程式會用 **MGSV_QAR_Tool**（需自行下載，因授權未明本包不內附；放在安裝程式旁的 MGSV_QAR_Tool 資料夾即可自動偵測）。請保留該工具壓縮檔裡的全部檔案（`MGSV_QAR_Tool.exe`、`dictionary.txt`、`pathid_list_ps3.bin`、`zlib1.dll` 等），缺少任何一個，安裝程式不會讓你進下一步解開你自己的 `data_01.g0s`、`data_02.g0s`，覆蓋我們改過的檔案後重新封裝，並驗證結果的雜湊；`data_00.g0s` 不動。

## 日文原版／繁體中文切換
再次執行安裝程式，選「切換為日文原版」：繁體中文的檔案留在遊戲資料夾（`.zhtw_mod`），不需要移除；想用中文時選「切換為繁體中文」，數秒完成。保留兩份會多占用約 3 GB。

## 移除與還原
選「移除繁體中文模組」會還原被取代的原檔；也可以用 Steam「驗證遊戲檔案完整性」。

## 回報問題
請至 [GitHub Issues](https://github.com/BarretShellBear/MGS-GZ-ZHTW/issues) 回報，附上**版本號**（也記錄在遊戲資料夾的 `zhtw_gz_version.txt`）、問題類型、發生位置、描述與截圖。

## 版本沿革
見 [CHANGELOG.txt](CHANGELOG.txt)。

## 免責聲明
1. 本繁體中文模組為非官方的玩家自製作品，與 Konami 及任何版權方無關。
2. **翻譯、程式與文件由 AI（Anthropic 的 Claude）協助製作**，並經製作者逐步檢視與修正；仍可能有誤譯或缺字漏字。
3. 本模組不含遊戲本體。
4. 安裝前請自行備份存檔；製作者對任何資料損失、遊戲無法執行或其他後果不負責任。
5. 禁止商用，禁止轉售。遊戲內容與商標的著作權屬於原權利人。
6. 請自行確認所在地區的法律是否允許使用。
7. 目前為測試階段，歡迎回報。

## 授權與致謝
字型字形取自思源黑體／Noto Sans（SIL OFL）；貼圖處理用 FtexTool（Atvaark，MIT）；開發端使用 GzsTool、FoxEngine.TranslationTool（皆 MIT）；玩家端另需自備 MGSV_QAR_Tool（不內附）。詳見 [CREDITS.md](CREDITS.md)。

## 下載
到 [Releases](https://github.com/BarretShellBear/MGS-GZ-ZHTW/releases) 下載最新版 zip，解壓縮後依上面的說明安裝（需另外自備 MGSV_QAR_Tool）。

## 這個倉庫裡有什麼
- `installer/`：安裝程式原始碼與 payload 製作腳本（安裝包本體在 Releases）
- `CHANGELOG.txt`、`CREDITS.md`、`LICENSE.md`
