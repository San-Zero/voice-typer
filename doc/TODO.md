# Voice Typer — TODO

---

## ✅ 1. 輸出模式設定：自動貼上 vs. 複製到剪貼簿

### 目標

在 `config.toml` 中新增設定項，讓使用者選擇辨識結果的輸出方式：

| 模式 | 行為 |
|------|------|
| `"paste"` （預設） | 複製到剪貼簿 + 自動模擬 Ctrl+V 貼上到當前視窗 |
| `"clipboard"` | 僅複製到剪貼簿，不模擬按鍵 |

### 影響範圍

- **`config.py`**
  - `_DEFAULT_CONFIG_CONTENT` 新增 `[output]` 區段，加入 `mode = "paste"` 預設值與中文註解
  - 新增 `OutputConfig` dataclass（`mode: str = "paste"`）
  - `AppConfig` 加入 `output: OutputConfig` 欄位
  - `_parse_raw()` 解析 `[output]` 區段

- **`output.py`**
  - 將 `paste_text()` 重構為兩個策略：
    - `paste_text(text)` — 現有行為（複製 + Ctrl+V）
    - `copy_to_clipboard(text)` — 僅 `pyperclip.copy()`
  - 或引入一個統一入口 `deliver_text(text, mode)` 依據 mode 分派

- **`main.py`**
  - `VoiceTyperApp._stop_and_transcribe()` 根據設定中的 `mode` 決定呼叫哪個輸出函式
  - `"clipboard"` 模式下可跳過 `time.sleep()`、suppress 邏輯等貼上相關步驟

### 設定檔範例

```toml
[output]
# 辨識結果輸出方式
# 可選值: "paste"（自動貼上）, "clipboard"（僅複製到剪貼簿）
mode = "paste"
```

---

## 2. 服務關閉機制

### 現狀分析

目前已有以下關閉途徑：

| 途徑 | 觸發方式 | 狀態 |
|------|----------|------|
| System Tray → Quit | 右鍵 tray icon 選 Quit | ✅ 已實作 |
| `Ctrl+C`（終端模式） | 在啟動終端按 Ctrl+C | ✅ 已實作（`KeyboardInterrupt`） |

### 待評估的額外關閉方式

- [ ] **快捷鍵關閉** — 新增一組 hotkey（如 `ctrl+alt+q`）直接關閉服務
  - 需在 `config.toml` 新增 `[hotkey] quit_combination = "ctrl+alt+q"`
  - 需新增第二個 `HotkeyListener` 或擴充現有 listener 支援多組快捷鍵

- [ ] **CLI 命令關閉** — 用 named pipe / socket / PID file 實現 `voice-typer --stop`
  - 適合腳本化操作
  - 需考慮 Windows 平台上的 IPC 機制（如 named pipe `\\.\pipe\voice-typer`）

- [x] **Tray 選單增強** — 確認目前 Quit 能優雅釋放所有資源
  - `tray.handle_quit()` → `icon.stop()` → `on_quit()` → `VoiceTyperApp._shutdown()`
  - `_shutdown()` 現在依序清理：`HotkeyListener.stop()` → `AudioRecorder.close()` → `Transcriber.close()`
  - `KeyboardInterrupt` 也會走完整 `_shutdown()` 流程

### 建議優先順序

1. **先補齊現有 Tray Quit 的資源清理**（最小改動、最高價值）
2. 再依需求選擇是否加上快捷鍵或 CLI 關閉方式
