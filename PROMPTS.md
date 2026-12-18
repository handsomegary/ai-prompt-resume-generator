# Copy a prompt into your AI assistant

[繁體中文](#繁體中文) · [English](#english)

## 繁體中文

解壓縮後，用能操作本機檔案的 AI 助手開啟含有 `resume.py` 的資料夾。把舊履歷、專題摘要和職缺原文放進 `private/sources/`，直接貼上下面的指令。只放你願意讓該助手讀取的資料，先確認它的資料處理方式。可用文字摘要取代機密文件。

### 第一次從舊履歷產出多個版本

```text
請先讀 AGENTS.md、README.md 和 examples/，按說明準備環境並執行 python resume.py init。只用 private/sources/ 裡的資料填寫我的四份私人 JSON。範例只用來看格式，保留已經確認過的個人資料。先做能查證的部分，缺少的關鍵資訊一次問我。

請逐一讀完每份職缺，區分必要條件、加分項與限制。把我的專題證據對應到各項要求，指出缺口。每個職缺做一份英文履歷，優先放最有證據的成果。同一專題可以換重點，請保留數字的單位與驗證條件，別把目標寫成成果。

請執行 check 和 build，從同一組 JSON 產出每個版本的 Word 和 LaTeX 原始檔。若不能安裝 python-docx，就用 --format latex 先產生 TEX、HTML 和 TXT。核對文字和能檢視的版面，列出本次檔名、選材理由、待確認事項與本機轉 PDF 的方式。請勿對外上傳、發布或投遞。
```

### 已有專題庫，新增一個職缺

把新職缺放在 `private/sources/new-job.txt`，或把下面的檔名換成你的檔名。

```text
請讀 AGENTS.md、現有四份私人 JSON 和 private/sources/new-job.txt。保留原本的版本與專題 ID。比對這份新職缺的要求與專題證據，新增一筆職缺和一個專屬版本。需要不同寫法時，請新增 variant 並保留原文。若證據不足，請列出缺口。

請執行 python resume.py check，再用 python resume.py build --version 加上新版本 ID，從同一份選材產出 Word 和 LaTeX。核對新履歷，告訴我本次檔名、最值得強調的經歷和仍需確認的條件。請勿對外上傳、發布或投遞。
```

若也需要 PDF，可在指令末尾加上「若本機能執行 xelatex，請在 build 加上 --pdf，檢查 PDF 的斷行、頁數和缺字。否則說明怎麼用瀏覽器列印 HTML 另存 PDF。」

## English

Unzip the kit and open the folder containing `resume.py` in a file-capable AI assistant. Put your CV, project notes and job descriptions in `private/sources/` and paste the prompt below. Review the assistant's data handling before granting access. Use redacted summaries for confidential work.

### First run with one or more job descriptions

```text
Read AGENTS.md, README.md and examples/. Follow the setup steps and run python resume.py init. Use only private/sources/ as evidence to populate the four private JSON files. Use the examples for structure only and preserve confirmed personal data. Complete what you can verify and group essential questions together.

Read each job description in full. Separate requirements, preferences and constraints. Match each requirement to my evidence and flag gaps. Create one English resume per job. Put the strongest relevant evidence first. Vary the emphasis of a project where helpful, preserving units, test conditions and the difference between goals and results.

Run check and build to generate Word and LaTeX from the same JSON for each version. If python-docx is unavailable, use --format latex for TEX, HTML and TXT. Review the text and any layouts you can inspect. Give me the filenames from this run, reasons for your choices, unresolved questions and steps to create a PDF locally. Keep everything private. Do not upload, publish or apply.
```

### Add a role to an existing workspace

Save the new posting as `private/sources/new-job.txt` or substitute your filename below.

```text
Read AGENTS.md, the four existing private JSON files and private/sources/new-job.txt. Preserve previous versions and project IDs. Match this posting to my evidence, add one job and create a tailored version. Add a new bullet variant if needed, keeping the original wording available. Flag any evidence gaps.

Run python resume.py check, then python resume.py build --version followed by the new version ID. Generate Word and LaTeX from the same selections and review the new resume. Tell me the filenames from this run, strongest evidence and outstanding questions. Do not upload, publish or apply.
```

For a PDF, append “If xelatex is available locally, add --pdf to the build and check page breaks, line wrapping and missing characters in the PDF. Otherwise explain how to print the HTML to PDF in my browser.”
