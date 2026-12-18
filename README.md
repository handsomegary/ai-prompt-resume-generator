# AI Prompt Resume Generator

Open this folder in your AI assistant and paste a [starter prompt](PROMPTS.md#english). The assistant matches your experience to each job. One build creates an editable Word document and standalone LaTeX source for each version, plus HTML and plain text. You can also generate a PDF locally.

把舊履歷、專題和職缺說明交給 AI 選材。Python 依照同一份資料，預設為每個職缺產出 **Word（.docx）和 LaTeX（.tex）** 兩種可編輯檔案。每個專題能有多種寫法，每個數字都能回到原始證據核對。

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
執行 check 和 build，從同一份資料產出 DOCX 和 LaTeX。核對文字和版面，列出各版本檔名、選材理由和待確認事項。
如果無法安裝 python-docx，先用 --format latex 產出 TEX、HTML 和 TXT。不要上傳、公開或代投。
```

只想試跑的話，在專案根目錄執行 `python resume.py demo --format latex`，用瀏覽器開啟 `outputs/demo/eda.html`，或用文字編輯器開啟 `outputs/demo/eda.tex`。這一步只需 Python 3.10 或更新版本。依電腦環境可把 `python` 換成 `python3` 或 `py`。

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

`demo` 只讀 `examples/`，結果在 `outputs/demo/`。`init` 會建立缺少的空白 JSON，保留原有資料。依 [欄位說明](DATA.md) 和範例填好私人資料之後執行下列指令。

```sh
python resume.py check
python resume.py build
```

只更新一份時，執行 `python resume.py build --version eda`，把 `eda` 換成你在 `versions.json` 設定的 ID。修改文字時請回到 JSON，兩種格式就能同步更新。重跑會取代本次產生的同名檔案，未選的格式仍保留舊檔。

### 選擇可編輯格式

`demo` 和 `build` 都支援下列選項，每次也會產出 HTML、TXT 和兩份私人報告。

| 選項 | 可編輯檔案 | 產檔需求 |
| --- | --- | --- |
| `--format both`（預設） | DOCX 和 TEX | Python 和 `python-docx` |
| `--format docx` | DOCX | Python 和 `python-docx` |
| `--format latex` | TEX | 只需 Python |

舊指令 `--no-docx` 等同 `--format latex`，請擇一使用，勿與 `--format` 並用。

### 檢查輸出

| 輸出 | 用法 |
| --- | --- |
| `outputs/<id>.docx` | 可編輯的 Word 履歷，需要 `python-docx` |
| `outputs/<id>.tex` | 獨立的 UTF-8 LaTeX 原始檔，用文字編輯器即可修改 |
| `outputs/<id>.pdf` | 加上 `--pdf` 時才會由 XeLaTeX 編譯 |
| `outputs/<id>.html` | 用瀏覽器預覽，列印時選擇儲存成 PDF、Letter 紙張並關閉頁首頁尾 |
| `outputs/<id>.txt` | 核對純文字閱讀順序、關鍵字、數字與單位 |
| `outputs/review.md` | 私人職缺評估，包含未做履歷的職缺 |
| `outputs/catalog.md` | 私人專題總表，包含證據、備選寫法與未選專題 |

產生 `.tex` 時不會執行 TeX。若已安裝 XeLaTeX 且能在終端機執行 `xelatex`，可用 `python resume.py build --pdf` 同時產生兩種可編輯檔與 PDF。也可用 `python resume.py build --format latex --pdf` 略過 Word。僅 `both` 和 `latex` 支援 `--pdf`。

也能手動編譯。試跑後，在 `outputs/demo/` 開啟終端機，執行 `xelatex -no-shell-escape eda.tex`。個人版的 `.tex` 含有聯絡資料，請留在本機編譯。

沒有 XeLaTeX 時，可用瀏覽器列印 HTML 另存 PDF。不同格式的換頁和字型可能有差異，送出前請檢查實際檔案的頁數、斷行與缺字。若頁數過多，優先刪掉關聯性較低的條列。

## 資料保護

產生器在本機執行，沒有內建模型、API 金鑰或上傳動作。使用外部 AI 前，先確認它如何處理檔案。`.gitignore` 會略過私人輸入、產物和常見文件格式，無法阻止手動上傳、強制加入 Git 或雲端同步。不要分享填過資料的整包資料夾。只分享你親自核對過的履歷。

## English quick start

Download the ZIP, unzip it and open the folder with `resume.py` in a file-capable AI assistant. Place a redacted CV, project evidence and one job description per role in `private/sources/`. Paste the [English starter prompt](PROMPTS.md#english). The assistant curates evidence, chooses projects and records its choices in four private JSON files. The Python builder needs no AI account or API key.

With Python 3.10+, run `python -m pip install -r requirements.txt` and `python resume.py demo` to see both editable formats in `outputs/demo/`. For personal use, run `python resume.py init`, populate the [four files](DATA.md), then run `python resume.py check` and `python resume.py build`. One set of JSON files drives every format.

Both `demo` and `build` accept `--format both` (default), `--format docx` or `--format latex`. All three include HTML, TXT and the private reports. Word requires `python-docx`. Generating standalone UTF-8 LaTeX source needs only Python. For a dependency-free demo, try `python resume.py demo --format latex`. The older `--no-docx` alias means `--format latex`. Use it separately from `--format`.

Only `--pdf` runs XeLaTeX. If `xelatex` is on your PATH, run `python resume.py build --pdf` or `python resume.py build --format latex --pdf`. For manual compilation, open a terminal in `outputs/demo/` after a LaTeX demo and run `xelatex -no-shell-escape eda.tex`. The source contains your personal details, so keep personal builds local. You can also print the HTML to PDF with browser headers and footers disabled.

Check page breaks and verify every claim. Keep the two Markdown reports private. Run the test suite after installing dependencies with `python -m unittest discover -s tests`.

[MIT License](LICENSE)
