# WiFi Stress Log Analyzer（UI）中文使用說明（線上工程師版）

版本：對應程式內 `APP_VERSION` 顯示版本（建議與 exe 同步發佈）

## 0. 3 分鐘快速 SOP（少 log / 異常 log 快速判斷）

目標：用最短時間判斷「是否少 log（缺號/漏檔）」以及「是否有異常結果（FAIL/TERMINATED）」並輸出可回報附件。

### 快速 Checklist（貼機台旁）

| 你想確認的問題 | 打開哪個檔 | 看哪一行/欄位 | 怎麼判讀 | 下一步 |
|---|---|---|---|---|
| 是否少 log / 漏檔 / 跳號 | `{PN_}sn_sequence_check.txt` | `Missing SN count`、`Missing SN (by range)` | `Missing SN count > 0` 代表在 SN 數值 min~max 範圍內缺號 | 回到 Log Folder 搜尋缺的 SN（例：`SN0123`），確認是否缺檔或被放到別處 |
| TERMINATED 是否偏高 | `wifi_stress_yield_*.txt` | `TERMINATED Count`、`TERMINATED Rate` | 比例突然升高通常代表流程中斷、DUT 掉線、station 資源不足等 | 用 `wifi_stress_report_*.csv` 篩 `Result=TERMINATED` 找到時間區間，對照 station 狀態 |
| FAIL 是否偏高（注意口徑） | `wifi_stress_yield_*.txt` | `FAIL Count`、`(FAIL-only)` | `FAIL Count = FAIL + TERMINATED`；要看純 FAIL 用 `(FAIL-only)` | 用 `wifi_stress_report_*.csv` 篩 `Result=FAIL` 找對應檔名/時間 |
| 某 SN 是否重測、多次結果 | `wifi_stress_yield_*.txt` | `Retest Details (grouped by SN)` | 同 SN 多筆會列出 `PASS/FAIL/TERMINATED@時間` 序列 | 若需定位原始檔名，去 `wifi_stress_report_*.csv` 查該 SN |
| 某些 log 沒被工具讀到 | （無） | — | 通常是檔名格式不符 / RESULT 不支援 / 含 dummy 被排除 | 檢查第 3 章「檔名格式要求」與 dummy 規則 |

### A) 一鍵產出所有報表（建議每次都用這個）
1. 開啟 UI → `Log Folder` 點 `Browse` → 選擇 log 資料夾
2. 直接按 `Report/CSV`
3. 按 `Open outfiles` 開啟輸出資料夾：`<Log Folder>\outfiles\`

### B) 先看 3 個關鍵檔（快速判斷）

1) `{PN_}sn_sequence_check.txt`（少 log / 跳號）
- 看 `Missing SN count`
  - `0`：SN 連續（報告會寫 `SN為正常連續`）
  - `>0`：代表在 **SN 數值 min~max** 的範圍內有缺號，優先判定「少 log / 漏測 / 檔案缺失」
- 看 `Missing SN (by range)`：缺號區間（最適合現場快速讀）

2) `wifi_stress_yield_*.txt`（良率與 TERMINATED）
- 看 `FAIL Count`（口徑是 `FAIL + TERMINATED`）
- 看 `TERMINATED Rate`：若突然偏高，通常代表 station/流程中斷或 DUT 掉線等異常
- 看 `Retest Details`：同一 SN 多次測試時，追查重測序列

3) `wifi_stress_report_*.csv`（逐筆對應到檔名）
- 想找「哪個 SN/時間點出問題」：用 Excel 篩 `Result=FAIL` 或 `Result=TERMINATED`
- 想找「缺的 SN 是不是沒檔」：回到原 Log Folder 搜尋該 SN（例如搜尋 `SN0123`）

### C) 現場回報建議（最小附件）
回報「少 log / 異常 log」時，建議打包提供 outfiles 內：
- `wifi_stress_yield_*.txt`
- `wifi_stress_report_*.csv`
- `{PN_}sn_sequence_check.txt`

（如有需要，再附整包 logs 或原始檔案清單）

## 1. 這個工具用來做什麼

這個 UI 工具用來：

- 讀取指定資料夾內的 WiFi stress 測試 log 檔（`.txt`，內容不解析，**只看檔名**）
- 以「SN」為主軸做 **去重（保留最新一筆）**，並統計 PASS / FAIL / TERMINATED
- 產出報表到固定位置：`<Log Folder>\outfiles\`
- 額外產出 **SN 連續性檢查**（用 SN 數值 min/max 來找缺號），用來排查「少 log / 漏測 / 檔案缺失」

適合現場情境：

- 想快速確認某批 logs 是否「少檔、漏檔、跳號」
- 想快速確認 FAIL/TERMINATED 比例，並得到最新的 SN 狀態（latest）CSV
- 同一 SN 可能重測多次，希望統計時以最新一次為準

## 2. 重要規則（一定要先看）

### 2.1 這個工具只解析檔名
- 程式使用檔名 regex 解析出：時間、SN、MAC、結果（PASS/FAIL/TERMINATED）
- **不會讀取檔案內容**，所以內容損壞/空檔不影響；但「檔名格式不對」會被跳過

### 2.2 去重規則：同一 SN 只保留最新時間
- 以 SN（程式內欄位 `LogRecord.mac` 實際存放 SN）當 key
- 若同一 SN 出現多筆，保留「時間（YYYYMMDD_HHMMSS）較新的那一筆」
- 統計、報表、CSV 顯示都是以「去重後結果」為主

### 2.3 FAIL 計算口徑包含 TERMINATED
- UI 顯示為：`FAIL(+TERM)`
- Yield report（txt）中：
  - `FAIL Count` ＝ `FAIL + TERMINATED`
  - 另外會列出 `(FAIL-only)` 與 `TERMINATED Rate`

### 2.4 會排除 dummy 檔
- 檔名包含 `dummy`（不分大小寫）會被排除，不計入任何統計

## 3. 檔名格式要求（不符合會被跳過）

支援兩種檔名格式（副檔名必須是 `.txt`）：

### 格式 v1（舊）
`YYYYMMDD_HHMMSS_SN_MAC_RESULT.txt`

範例：
- `20260110_083000_SN0001_00112233AABB_PASS.txt`

### 格式 v2（新）
`YYYYMMDD_HHMMSS_SN_MAC1_MAC2_RESULT.txt`

範例：
- `20260110_083000_SN0001_00112233AABB_445566778899_FAIL.txt`

### RESULT 支援值
- `PASS`
- `FAIL`
- `TERMINATED`
- 歷史拼字 `TERNINATED` 會自動正規化成 `TERMINATED`

## 4. 基本操作流程（建議現場標準作業）

### Step 1：選擇 Log Folder
1. 在 `Log Folder` 點 `Browse`
2. 選擇存放 log `.txt` 的資料夾（建議只放同一批測試的 logs）

注意：
- 選定後工具會把輸出路徑固定設成：`<Log Folder>\outfiles\`
- 不需要另外選報表輸出位置

### Step 2：快速看統計（Parse）
- 點 `Parse`
- UI 會顯示：
  - Total（去重後總數：PASS + FAIL + TERMINATED）
  - PASS
  - FAIL(+TERM)
  - TERMINATED

用途：
- 用於快速確認「整體成功率、TERMINATED 是否異常偏高」

### Step 3：一鍵產出報表（Report/CSV）
- 點 `Report/CSV`
- 它會自動：
  1) 重新掃描 Log Folder
  2) 依 SN 去重
  3) 在 `<Log Folder>\outfiles\` 產出所有報表/CSV
  4) 彈窗顯示 Summary（單行）＋ 本次新增/更新的檔案清單

### Step 4：打開 outfiles
- 點 `Open outfiles` 直接開啟 `<Log Folder>\outfiles\`

## 5. outfiles 會產出哪些檔案、怎麼看

### 5.1 wifi_stress_report_*.csv（逐筆明細）
檔名：
- `wifi_stress_report_<ProductName>_<timestamp>.csv`

內容：
- 每筆「去重後」的測試結果明細（包含 TERMINATED）
- 欄位：Product / Date / Time / SN / MAC / Result / Filename

用途：
- 想查「某個 SN 最新一次結果是什麼」
- 想查「某個 FAIL/TERMINATED 對應到哪個原始檔名」

### 5.2 wifi_stress_yield_*.txt（良率摘要 + retest）
檔名：
- `wifi_stress_yield_<ProductName>_<timestamp>.txt`

內容重點：
- Total Tests（去重後）
- PASS Count / PASS Rate
- FAIL Count / FAIL Rate（**FAIL = FAIL + TERMINATED**）
- (FAIL-only) Count / Rate
- TERMINATED Count / TERMINATED Rate
- Retest Details：用 raw records（未去重）按 SN 分組，列出同 SN 的多次嘗試序列

用途：
- 現場要報告良率時用這份（口徑固定）
- 追查「某 SN 為何重測多次」

### 5.3 {PN_}all_sn_in_order.csv 與 latest 系列（需要 helper 可用）
這系列檔案在 outfiles 中，並且會加上產品前綴：

- `<PN_Product_>all_sn_in_order.csv`
- `<PN_Product_>sn_overall_latest.csv`
- `<PN_Product_>sn_pass_latest.csv`
- `<PN_Product_>sn_fail_latest.csv`
- `<PN_Product_>sn_terminated_latest.csv`

用途：
- 用 Excel 快速篩選最新狀態
- 針對 PASS/FAIL/TERMINATED 各自出一份最新清單

### 5.4 {PN_}sn_sequence_check.txt（少 log / 跳號檢查重點）
檔名：
- `<PN_Product_>sn_sequence_check.txt`

邏輯（重點）：
- 從解析到的「含數字」SN 裡抓出數字部分
- 取 **最小數字 SN（min）** 到 **最大數字 SN（max）** 的完整區間
- 計算缺號（missing SN）
- 若無缺號，輸出：`SN為正常連續`

報告內你會看到：
- `Min SN (numeric)` / `Max SN (numeric)`：本次用來當範圍的端點
- `Range (min~max numeric): a ~ b`
- `Missing SN count`
- `Missing SN (by range)`：缺號區間（若連續缺很多會用區間表示）
- `Missing SN (all)`：逐筆列出缺號

用途：
- 現場排查「為什麼少 log」的第一份報表

## 6. 現場常見問題與排查流程

### 情境 A：懷疑少 log（檔案缺失、漏測、拷貝不完整）
建議流程：
1. `Browse` 選好 Log Folder
2. 按 `Report/CSV`
3. 打開 `<Log Folder>\outfiles\`，先看：`<PN_>sn_sequence_check.txt`
4. 如果看到 `Missing SN count > 0`：
   - 先看 `Missing SN (by range)` 的區間
   - 再去原始 Log Folder 用檔案總管搜尋 SN（例如搜尋 `SN0123`）確認是否真的缺檔

判斷建議：
- 若 SN 在現場是按順序分配（線性遞增），缺號通常代表：
  - 測試未執行（漏測）
  - 測試做了但 log 沒寫出來/寫到別處
  - log 被刪除/拷貝不完整

### 情境 B：SN 不是純數字，或格式很多種，導致 SN check 不準
`sn_sequence_check.txt` 需要 SN 中能抽出一段數字 token（例如 `SN0001`、`ABC-00123`）。

若 SN 格式混雜（prefix/suffix 不一致），報告會：
- 仍以數字 min/max 來算缺號
- 但 `SN Format` 可能顯示 prefix/suffix 不穩定（prefix/suffix 可能變成空字串）

建議：
- 先確認產線 SN 規則是否固定
- 若 SN 可能包含多段數字或不同格式，請回報我們調整解析規則

### 情境 C：同一 SN 多次重測，UI 的 PASS/FAIL 跟現場認知不同
這是正常的：
- UI 統計採「同 SN 保留最新一次」
- 你要看重測過程，請打開 `wifi_stress_yield_*.txt` 的 `Retest Details`

### 情境 D：TERMINATED 很多，怎麼判讀
- UI 會把 TERMINATED 顯示出來，並計入 `FAIL(+TERM)`
- Yield report 會另外列出 `TERMINATED Rate`

排查建議：
- 若 TERMINATED 比例突然升高，通常代表：測試流程中斷、DUT 掉線、power/reset 問題、腳本被停止、設備資源不足等
- 先從 `wifi_stress_report_*.csv` 找到 TERMINATED 的檔名與時間區間，再對照 station log/設備狀態

### 情境 E：Report/CSV 沒有產出檔案或檔案很少
可能原因：
- Log Folder 裡檔名格式不符合（被 regex 跳過）
- 檔名的 RESULT 不是 PASS/FAIL/TERMINATED
- 檔名含 dummy 被排除

建議：
- 先用檔案總管確認副檔名是否 `.txt`
- 確認檔名是否符合第 3 章格式

## 7. 建議的交付物（回報/上傳給 RD 時）

如果現場要回報「少 log / 有問題 log」，建議打包提供：

- `<Log Folder>\outfiles\wifi_stress_yield_*.txt`
- `<Log Folder>\outfiles\wifi_stress_report_*.csv`
- `<Log Folder>\outfiles\<PN_>sn_sequence_check.txt`
- （可選）原始 log 檔案清單（或整包 logs）

## 8. 快速 FAQ

Q1：我只想要一鍵出所有報表，不想先 Parse。
- 直接按 `Report/CSV` 就行，它會自動 parse。

Q2：outfiles 在哪裡？
- 固定在你選的 Log Folder 裡：`<Log Folder>\outfiles\`。

Q3：為什麼 FAIL 看起來變多了？
- 因為 FAIL 統計口徑是 `FAIL(+TERM)`，TERMINATED 會算進 FAIL。

---

如需調整 SN 規則、檔名格式、或新增 station/lot 相關欄位，請把 outfiles 內三個核心檔案一起提供給 RD。