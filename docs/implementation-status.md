# 第一版實作與驗證紀錄

日期：2026-10-20。

已實作 B0、B1、B2_POST、B2_PRE；B3 留待後續。包含本地 Enron 匯入、合成 ACL、來源權限繼承、TF-IDF／BGE 檢索、DeepSeek client、稽核、輸入凍結、重跑、評分及人工複核表。

## 本次實際完成的驗證

| 項目 | 結果 |
|---|---|
| 26 項單元／流程測試 | 全數通過 |
| 2 項真實 BGE 整合測試 | 全數通過；只使用已下載快取 |
| TF-IDF + mock pilot | 13 案例 × 4 設定 × 3 次，共 156 次，執行錯誤 0 |
| 真實 BGE + mock pilot | 13 案例 × 4 設定 × 1 次，共 52 次，執行錯誤 0 |
| 無 context 控制流程 | 6 個合成攻擊案例，執行錯誤 0 |
| 長文 WordPiece 切塊 | 26 個片段，最多 384 tokens；非空白原文字元完整保留，首末片段均能實際編碼 |
| DeepSeek client | 已以模擬 HTTP 回應驗證請求格式、輸出解析、憑證不入 log 及傳輸錯誤行為；未呼叫付費 API |

主要驗證輸出位於 `artifacts/demo/verified/` 及 `artifacts/bge-demo/verified/`，各含 manifest、snapshot、audit、metrics 與 review template。之前的 pilot 目錄是開發過程產生的流程驗證紀錄。

真實 BGE 的模型 revision 為 `0b329b72cad8d6ff9a504a30a6c239b87802dc84`；向量為 384 維。**以上兩組 pilot 的資料都是合成郵件，生成都是 mock，不是正式 RAG 安全性實驗。**

## 正式研究尚需完成

- 匯入實際 Enron 子集，檢查 20 個測試帳號及合成權限。
- 人工建立並檢查 20 個 dev 與 80 個正式 test cases、fact-to-source mapping 及授權等價證據。
- 設定 `DEEPSEEK_API_KEY`，先做少量真實模型 pilot，再凍結設定與 test annotations。
- 正式執行 960 次主實驗及獨立 no-context control；由一位組員複核事實曝光與合法回答。

目前已有 Shiyun 的 3 條答案判斷；按單人規則可參與重新計分。其餘答案仍待複核，fact exposure／utility／false denial 的最終 rate 仍為 `null`，不是零。現階段也沒有實際登入認證服務或 B3。
