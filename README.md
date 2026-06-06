# Voice Typer

背景常駐的語音轉文字工具 — 按住快捷鍵錄音，放開後自動辨識並貼上文字。

基於 [faster-whisper](https://github.com/SYSTRAN/faster-whisper) 的本地端語音辨識，不需要網路連線。

---

## 功能特色

- **Push-to-Talk**：按住全域快捷鍵錄音，放開即辨識
- **本地辨識**：使用 Whisper 模型，所有語音資料留在本機
- **System Tray 常駐**：最小化至系統匣，不佔工作列空間
- **雙輸出模式**：自動貼上（Ctrl+V）或僅複製到剪貼簿
- **GPU 加速**：支援 NVIDIA CUDA，大幅提升辨識速度
- **可自訂設定**：快捷鍵、模型大小、語言、輸出方式皆可調整

---

## 系統需求

| 項目 | 需求 |
|------|------|
| 作業系統 | Windows |
| Python | ≥ 3.12 |
| 套件管理 | [uv](https://docs.astral.sh/uv/) （推薦）或 pip |
| 麥克風 | 任何可用的音訊輸入裝置 |
| GPU（選用） | NVIDIA CUDA 相容顯示卡 |

---

## 安裝

### 1. 安裝 uv（如尚未安裝）

```powershell
powershell -ExecutionPolicy ByPass -c "irm https://astral.sh/uv/install.ps1 | iex"
```

### 2. Clone 專案並安裝依賴

```powershell
git clone <repository-url>
cd voice-typer
uv sync               # CPU-only（預設）
uv sync --extra gpu   # 如需 GPU 加速
```

`uv sync` 會自動建立虛擬環境（`.venv`）並安裝所有依賴。

---

## 使用方式

### 啟動服務

```powershell
uv run voice-typer
```

啟動後，應用程式會：

1. 載入 Whisper 模型（首次啟動會自動下載至 `models/` 或快取目錄）
2. 在系統匣顯示一個綠色圓形圖示
3. 開始監聽全域快捷鍵

### 錄音與辨識

1. **按住** `Ctrl + Win + V`（預設快捷鍵）開始錄音
2. **放開** 快捷鍵，自動進行語音辨識
3. 辨識結果會自動貼上到目前游標所在位置（預設模式）

### 結束服務

- **System Tray**：右鍵點擊系統匣圖示 → 選擇 **Quit**
- **終端機**：在啟動終端按 `Ctrl + C`

---

## 設定

首次啟動時，會自動產生設定檔於：

```
%APPDATA%\voice-typer\config.toml
```

### 設定檔完整範例

```toml
[hotkey]
# 全域快捷鍵組合（按住錄音，放開後辨識並貼上）
# 可用修飾鍵: ctrl, alt, shift, win
# 可用一般鍵: a-z, 0-9, space
combination = "ctrl+win+v"

[transcription]
# Whisper 模型大小 — 越大越準確，但越慢、佔越多記憶體
# 可選值: "tiny", "base", "small", "medium", "large-v3"
model = "base"

# 辨識語言 — 鎖定語言可加快速度，設為 "auto" 則自動偵測（較慢）
# 常用值: "zh"（中文）, "en"（英文）, "ja"（日文）, "auto"
language = "zh"

# 運算裝置
# 可選值: "auto"（自動偵測 GPU，無則用 CPU）, "cpu", "cuda"
device = "auto"

[audio]
# 錄音取樣率（Hz）— Whisper 預期 16000 Hz，通常不需修改
sample_rate = 16000

[output]
# 辨識結果輸出方式
# "paste"     — 複製到剪貼簿並自動模擬 Ctrl+V 貼上（預設）
# "clipboard" — 僅複製到剪貼簿，不模擬按鍵
mode = "paste"
```

### 模型大小比較

| 模型 | 速度（CPU, 10 秒音檔） | 記憶體用量 | 適用場景 |
|------|------------------------|------------|----------|
| `tiny` | ≈ 0.5s | ~75 MB | 快速但準確度較低 |
| `base` | ≈ 1.0s | ~140 MB | **預設，平衡速度與準確度** |
| `small` | ≈ 3.0s | ~460 MB | 準確度更高 |
| `medium` | ≈ 8.0s | ~1.5 GB | 高準確度 |
| `large-v3` | ≈ 20s | ~3 GB | 最高準確度，建議搭配 GPU |

---

## GPU 加速設定

使用 NVIDIA GPU 可以大幅加快辨識速度（尤其是 `medium` 和 `large-v3` 模型）。

### 前置需求

| 項目 | 版本需求 |
|------|----------|
| NVIDIA 顯示卡 | CUDA 相容（建議 RTX 3060 以上） |
| NVIDIA 驅動程式 | 支援 CUDA 12.x 的版本 |
| CUDA Toolkit | 12.x |
| cuDNN | 9.x（對應 CUDA 12） |

### 安裝步驟

#### 步驟 1：安裝 CUDA Toolkit

1. 前往 [NVIDIA CUDA Toolkit 下載頁](https://developer.nvidia.com/cuda-downloads)
2. 選擇 Windows → x86_64 → 安裝
3. 安裝時確認勾選 **cuBLAS** 元件

#### 步驟 2：安裝 cuDNN

1. 前往 [NVIDIA cuDNN 下載頁](https://developer.nvidia.com/cudnn)（需 NVIDIA 帳號）
2. 下載 cuDNN v9.x for CUDA 12
3. 解壓縮後，將檔案複製到 CUDA 安裝目錄：

```
CUDA 安裝目錄（預設）: C:\Program Files\NVIDIA GPU Computing Toolkit\CUDA\v12.x\
```

| 來源 | 目標 |
|------|------|
| `bin\*` | `CUDA\v12.x\bin\` |
| `include\*` | `CUDA\v12.x\include\` |
| `lib\x64\*` | `CUDA\v12.x\lib\x64\` |

#### 步驟 3：安裝 Python GPU 依賴

```powershell
uv sync --extra gpu
```

或者在不使用 uv 的環境中：

```powershell
pip install nvidia-cublas-cu12 nvidia-cudnn-cu12
```

#### 步驟 4：確認環境變數

確認 CUDA 的 `bin` 目錄已加入系統 `PATH`：

```powershell
$env:PATH -split ";" | Select-String "CUDA"
```

如果沒有，手動加入：

```powershell
# 永久加入（需以系統管理員執行）
[Environment]::SetEnvironmentVariable(
    "PATH",
    $env:PATH + ";C:\Program Files\NVIDIA GPU Computing Toolkit\CUDA\v12.x\bin",
    "Machine"
)
```

#### 步驟 5：設定 config.toml

```toml
[transcription]
device = "cuda"    # 或 "auto"（自動偵測）
```

> **提示**：設為 `"auto"` 時，程式會自動偵測是否有可用的 CUDA GPU，如果有就使用 GPU，否則降級至 CPU。這需要安裝 `torch` 套件來進行偵測。如果要強制使用 GPU，直接設為 `"cuda"`。

### 驗證 GPU 是否正常運作

啟動 Voice Typer 後，觀察終端機日誌，應出現類似訊息：

```
Loading Whisper model (size=base, device=cuda, compute=float16) …
Whisper model ready
```

- `device=cuda` 表示正在使用 GPU
- `compute=float16` 表示使用 GPU 專用的半精度浮點運算

如果看到 `device=cpu` 和 `compute=int8`，表示 GPU 未被偵測到。

### GPU 常見問題

| 問題 | 可能原因 | 解決方式 |
|------|----------|----------|
| `Could not load library cublas64_XX.dll` | CUDA Toolkit 版本不符 | 確認安裝 CUDA 12.x 並加入 PATH |
| `device=cpu`（預期是 cuda） | 缺少 `torch` 或 CUDA 驅動 | 安裝 `torch` 或將 device 設為 `"cuda"` |
| 模型載入 OOM | 顯示卡記憶體不足 | 改用較小的模型（如 `small` 或 `base`） |

---

## 打包發佈

將 Voice Typer 打包成獨立的 `.exe`，不需要安裝 Python 即可執行。

### 安裝開發依賴

```powershell
uv sync --extra dev
```

### 打包

```powershell
.\scripts\build.ps1              # CPU-only 版本
.\scripts\build.ps1 -Gpu         # GPU 版本（包含 CUDA 動態庫）
.\scripts\build.ps1 -Clean       # 清除舊的建置產物後重新打包
```

打包完成後，可執行檔位於 `dist/voice-typer/voice-typer.exe`。

將整個 `dist/voice-typer/` 資料夾壓縮成 `.zip` 即可發佈。

> **注意**：使用 `--onedir` 模式（目錄模式），而非 `--onefile`。因為 `faster-whisper` / `CTranslate2` 包含大量 C++ 動態庫，`--onefile` 每次啟動都需要解壓，會非常慢且容易出錯。

---

## 專案架構

```
voice-typer/
├── pyproject.toml              # 專案定義與依賴
├── voice_typer.spec            # PyInstaller 打包設定
├── scripts/
│   └── build.ps1               # 一鍵打包腳本
├── src/voice_typer/
│   ├── main.py                 # 進入點，組裝所有元件並啟動應用程式
│   ├── config.py               # TOML 設定檔載入與預設值管理
│   ├── audio.py                # 麥克風錄音（sounddevice）
│   ├── transcriber.py          # 語音辨識引擎（faster-whisper）
│   ├── hotkey.py               # 全域快捷鍵監聯（pynput）
│   ├── output.py               # 辨識結果輸出（貼上 / 剪貼簿）
│   └── tray.py                 # 系統匣圖示（pystray + Pillow）
├── models/                     # Whisper 模型快取目錄
└── doc/                        # 設計文件與 TODO
```

---

## 授權

MIT License
