# Voice Typer — 專案流程圖

## 1. 應用程式啟動流程

```mermaid
flowchart TD
    A([▶ 程式進入點 main]) --> B[_configure_logging\n設定 Console + RotatingFile Handler]
    B --> C[load_config\n讀取 TOML 設定檔]
    C --> D{config.toml\n存在？}
    D -- 否 --> E[寫入預設 config.toml\n至 APPDATA/voice-typer/]
    D -- 是 --> F[解析 TOML → AppConfig]
    E --> F
    F --> G[建立 VoiceTyperApp\n注入 AppConfig]
    G --> H[AudioRecorder\n開啟 InputStream,預先暫停]
    G --> I[Transcriber\n載入 WhisperModel\nauto 解析 CUDA / CPU]
    H & I --> J[VoiceTyperApp.run]
    J --> K[建立 HotkeyListener\n啟動 daemon thread]
    J --> L[create_tray\n建立系統匣圖示]
    K & L --> M([⏳ 等待使用者互動\ntray.run 阻塞主執行緒])
```

---

## 2. 推撥錄音 Push-to-Talk 主迴圈

```mermaid
flowchart TD
    M([⏳ 等待使用者互動]) --> N{全域熱鍵\n事件}

    N -- 按下熱鍵 --> O{suppressed？}
    O -- 是 --> N
    O -- 否 --> P[_handle_press\n正規化按鍵 + 加入 pressed set]
    P --> Q{target_keys ⊆ pressed？}
    Q -- 否 --> N
    Q -- 是 --> R[is_active = True\n呼叫 on_activate]
    R --> S[AudioRecorder.start\n清空 buffer, 恢復 stream]
    S --> T([🎙️ 錄音中...\n音訊塊持續寫入 Queue])

    T --> U{任一熱鍵\n被釋放？}
    U -- 否 --> T
    U -- 是 --> V[_handle_release\n移除 pressed set]
    V --> W{target_keys ⊄ pressed？}
    W -- 否 --> T
    W -- 是 --> X[is_active = False\n呼叫 on_deactivate]
    X --> Y[AudioRecorder.stop\n暫停 stream, 合併 chunks → ndarray]
    Y --> Z{audio.size == 0？}
    Z -- 是 --> AA[⚠️ 警告: 無音訊]
    Z -- 否 --> AB[Transcriber.transcribe\nfaster-whisper + VAD filter]
    AB --> AC{text 非空？}
    AC -- 否 --> N
    AC -- 是 --> AD{output mode？}

    AD -- clipboard --> AE[deliver_text clipboard\n僅複製到剪貼簿]
    AD -- paste --> AF[sleep 0.15s\n等待修飾鍵釋放]
    AF --> AG[suppressed = True\n暫停熱鍵偵測]
    AG --> AH[deliver_text paste\n複製到剪貼簿 + 模擬 Ctrl+V]
    AH --> AI[sleep 0.15s]
    AI --> AJ[suppressed = False\n恢復熱鍵偵測]

    AE --> N
    AJ --> N
    AA --> N
```

---

## 3. 輸出交付詳細流程

```mermaid
flowchart LR
    subgraph deliver_text ["output.py — deliver_text()"]
        direction TB
        T1([收到 text + mode]) --> T2{text 為空？}
        T2 -- 是 --> T3([略過])
        T2 -- 否 --> T4{mode}
        T4 -- clipboard --> T5[pyperclip.copy\n寫入剪貼簿]
        T4 -- paste --> T6[pyperclip.copy\n寫入剪貼簿]
        T6 --> T7[sleep 50ms]
        T7 --> T8[pynput 模擬\nCtrl 按下 + V 按下/放開]
        T5 --> T9([✅ 完成])
        T8 --> T9
    end
```

---

## 4. 關閉流程

```mermaid
flowchart TD
    Q1([系統匣點選 Quit\n或 KeyboardInterrupt]) --> Q2[icon.stop\n停止 pystray 主迴圈]
    Q2 --> Q3[VoiceTyperApp._shutdown]
    Q3 --> Q4[HotkeyListener.stop\n停止 pynput daemon thread]
    Q3 --> Q5[AudioRecorder.close\n關閉 PortAudio stream]
    Q3 --> Q6[Transcriber.close\n釋放 WhisperModel 記憶體]
    Q4 & Q5 & Q6 --> Q7([🔴 程式結束])
```

---

## 5. 模組依賴關係

```mermaid
graph LR
    main["main.py\nVoiceTyperApp"] --> config["config.py\nload_config / AppConfig"]
    main --> audio["audio.py\nAudioRecorder"]
    main --> hotkey["hotkey.py\nHotkeyListener"]
    main --> transcriber["transcriber.py\nTranscriber"]
    main --> output["output.py\ndeliver_text"]
    main --> tray["tray.py\ncreate_tray"]

    audio -.->|sounddevice| ext1[PortAudio]
    transcriber -.->|faster-whisper| ext2[WhisperModel]
    transcriber -.->|torch optional| ext3[CUDA / CPU]
    output -.->|pyperclip| ext4[剪貼簿]
    output -.->|pynput| ext5[鍵盤模擬]
    hotkey -.->|pynput| ext6[全域鍵盤監聽]
    tray -.->|pystray + Pillow| ext7[系統匣]
```
