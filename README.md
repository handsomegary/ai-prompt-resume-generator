# AI Prompt Resume Generator

Open this folder in your AI assistant and paste a [starter prompt](PROMPTS.md#english). The assistant matches your experience to each job. Python generates editable Word (.docx), HTML and plain text resumes. Print the HTML to save a PDF.

把一份舊履歷、一批專題和多份職缺說明，整理成每個職缺各一份的英文履歷。AI 負責讀資料與選材，Python 負責檢查欄位、套用版本和排版。同一個專題可以有幾種寫法，每個數字都能回到原始證據核對。

[直接複製 AI 指令](PROMPTS.md) · [四份 JSON 範例](examples/) · [欄位說明](DATA.md) · [English quick start](#english-quick-start)

## 下載後直接交給 AI

1. 在 GitHub 選 **Code → Download ZIP**，解壓縮。用能讀寫本機檔案、執行指令的 AI 助手開啟含有 `resume.py` 的資料夾。
2. 把自己的舊履歷、專題摘要、成果紀錄與職缺原文放進 [`private/sources/`](private/sources/)。每個職缺用一個文字檔最方便，附上公司、職稱、職缺編號和來源。先移除機密資訊。
3. 把下方指令貼給 AI。下次只要增加一份職缺，可以用 [追加職缺指令](PROMPTS.md)。

```text
請先讀 AGENTS.md、README.md 和 examples/，執行 python resume.py init。
逐份讀 private/sources/ 裡的舊履歷、專題證據和職缺，建立或更新 private/ 的四份 JSON。
列出每份職缺的必備條件、加分項、限制、對應專題和缺口。只引用我能佐證的成果。
依職缺挑選專題、改變排列和寫法，各產一份英文履歷。保留已確認的資料，不要沿用範例經歷。
執行 check 和 build，核對文字和版面，告訴我各版本檔名、選材理由、待確認事項。
如果不能安裝套件，先用 --no-docx 產出 HTML 和 TXT。不要上傳、公開或代投。
```

只想試跑的話，在專案根目錄執行 `python resume.py demo --no-docx`，用瀏覽器開啟 `outputs/demo/eda.html`。需要 Python 3.10 或更新版本。依電腦環境可把 `python` 換成 `python3` 或 `py`。

## 同一個專題，兩種寫法

範例中的人名、學校、職缺與經歷都是示範資料。電子電路是這套工具的範例領域，換成軟體、研究、營運或其他職種也能沿用四份 JSON。

| 版本 | 專題順序 | 同一個光接收器專題的重點 |
| --- | --- | --- |
| `analog` | SAR ADC → TIA → CTLE | 設計回授放大器，用 AC 模擬觀察增益與頻寬 |
| `eda` | 回歸測試 → DCO → TIA | 用 OCEAN 掃描、Python 比較模擬結果與基準 |

在 [專題庫](examples/project_catalog.json) 裡，`tia` 只存一次。類比版選 `{"id": "tia", "variant": ""}`，自動化版選 `{"id": "tia", "variant": "automation"}`。兩者共用同一組證據。若只做過模擬，兩個版本都要寫清楚。

## 資料怎麼流動

| 在 `private/` 填的檔案 | 用途 | 哪些內容會出現在履歷 |
| --- | --- | --- |
| [profile.json](examples/profile.json) | 姓名、聯絡方式、學歷、工作與技能 | 個人資料與選用的技能組 |
| [project_catalog.json](examples/project_catalog.json) | 每個專題的證據、標籤和不同角度的條列 | 選中的專題和那一版文字 |
| [jobs.json](examples/jobs.json) | 逐份 JD 記錄條件、限制、落差與建議 | 存在私人評估中 |
| [versions.json](examples/versions.json) | 連結職缺，指定標題、摘要和各項順序 | 決定每份履歷的內容和檔名 |

AI 或本人判斷適配性。產生器依明確指定的版本排版，`check` 只檢查資料結構和引用。它不會自動抓職缺、查證經歷或判斷工作資格。範例與私人資料各自獨立。

## 自行執行

建議在獨立的 Python 虛擬環境操作。以下指令都在解壓後的專案目錄執行。

```sh
python -m pip install -r requirements.txt
python resume.py demo
python resume.py init
```

`demo` 只讀 `examples/`。`init` 會建立缺少的空白 JSON，保留原有資料。依 [欄位說明](DATA.md) 和範例填好私人資料之後執行下列指令。

```sh
python resume.py check
python resume.py build
```

只更新一份時，執行 `python resume.py build --version eda`，把 `eda` 換成你在 `versions.json` 設定的 ID。`demo` 和 `build` 都能加 `--no-docx`，只用 Python 標準函式庫。重跑會取代同名產物，其他舊檔仍會留著。修改文字請回到 JSON，以免覆蓋手改成果。

| 輸出 | 用法 |
| --- | --- |
| `outputs/<id>.docx` | 可編輯的 Word 履歷，需要 `python-docx` |
| `outputs/<id>.html` | 用瀏覽器預覽，列印時選擇儲存成 PDF、Letter 紙張並關閉頁首頁尾 |
| `outputs/<id>.txt` | 核對純文字閱讀順序、關鍵字、數字與單位 |
| `outputs/review.md` | 私人職缺評估，包含未做履歷的職缺 |
| `outputs/catalog.md` | 私人專題總表，包含證據、備選寫法與未選專題 |

送出前先預覽實際頁數和斷行。若超過希望的長度，優先刪掉關聯性較低的條列。PDF 由瀏覽器列印，版面會隨字型和紙張設定變動。

## 資料保護

產生器在本機執行，沒有內建模型、API 金鑰或上傳動作。使用外部 AI 前，先確認它如何處理檔案。`.gitignore` 會略過私人輸入、產物和常見文件格式，無法阻止手動上傳、強制加入 Git 或雲端同步。不要分享填過資料的整包資料夾。只分享你親自核對過的履歷。

## English quick start

Download the ZIP, unzip it and open the folder with `resume.py` in a file-capable AI assistant. Place a redacted CV, project evidence and one job description per role in `private/sources/`. Paste the [English starter prompt](PROMPTS.md#english). The assistant curates evidence, chooses projects and records its choices in four private JSON files. The Python builder needs no AI account or API key.

Try `python resume.py demo --no-docx` with Python 3.10+ for an offline HTML and text demo. To add Word output, install `python -m pip install -r requirements.txt` and run `python resume.py demo`. For personal use, run `python resume.py init`, populate the [four files](DATA.md), then run `python resume.py check` and `python resume.py build`. Print the HTML to PDF with browser headers and footers disabled.

Check page breaks and verify every claim. Keep the two Markdown reports private. Run the test suite after installing dependencies with `python -m unittest discover -s tests`.

[MIT License](LICENSE)
