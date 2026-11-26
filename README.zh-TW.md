# Linux Setup TUI
適用 Fedora 45 的個人部署工具。先連網、`sudo dnf upgrade --refresh`，若核心更新請先重開機。將整個專案複製到 `~/linux-setup`，一般使用者執行 `bash bootstrap.sh`。選擇項目、預覽、執行。安裝時會暫時回到終端以便輸入 sudo 密碼及查看原生輸出，完成再返回 UI。

預設安裝 CLI、Yazi、Hyprland、Noctalia v5、Zen Flatpak、Zsh 插件、RIME 與 NVIDIA 驅動。RIME 從 Wmomood/rime-data 的 data/ 複製，不刪除本機其他詞庫。請在 fcitx5-configtool 加入 Rime 並重新部署。首次啟動 Hyprland 後，再選自動啟動功能；檢查其他載入的設定有無重複服務。Super+E 可自行綁定 foot yazi。登入管理器只安裝，不會啟用，請自行選擇配置。預設不改登入 shell。

RTX 5060 Ti 需要開放核心模組；使用 RPM Fusion akmod-nvidia 自動偵測方案。Secure Boot 如啟用，須依 https://rpmfusion.org/Howto/Secure%20Boot 手動完成金鑰登錄及必要的重建。重開機前檢查 `modinfo -F license nvidia`，重開後確認 `nvidia-smi`。不自動關閉 Secure Boot。

設定檔由 GNU Stow 管理，備份在 ~/.local/state/linux-setup/backups/時間戳。手動還原時先解除連結，再複製備份。不要將連結指向 Ventoy 或刪除本機專案。原始 ZIP 沒有獨立 tmux、p10k 設定；保留 Zsh 內 tmux、fzf、zoxide、eza 整合。移除 Arch 專屬與不安全的暫存檔函式及遠端安裝 alias。Powerlevel10k 外觀、Nerd Font 請自行配置；Helix 語言伺服器與 Yazi 版本差異待實機驗證。

上傳自己的 GitHub 後可 `git pull --ff-only` 更新。現有插件 checkout 不自動覆蓋。未在 Fedora 實機測試。
