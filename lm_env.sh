# 環境の設定。スクリプトを動かす前に一度だけ読み込む:
#   source lm_env.sh
# 自分の環境に合わせて書き換えるのはこのファイルだけ。
# 前提：WSL2 から Windows 版 Blender 5.2（MMD Tools 入り）を呼ぶ。

# このリポジトリの場所（このファイルの置き場から自動で決まる）
export LM_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"

# Windows 側の一時フォルダ（Blender の書き出し先）。Windows の形と WSL から見た形の両方
_lm_wintemp_win="$(cmd.exe /c 'echo %TEMP%' 2>/dev/null | tr -d '\r')"
export LM_WIN_TEMP_WIN="${LM_WIN_TEMP_WIN:-${_lm_wintemp_win//\\//}}"     # 例 C:/Users/<you>/AppData/Local/Temp
export LM_WIN_TEMP_WSL="${LM_WIN_TEMP_WSL:-$(wslpath -u "$LM_WIN_TEMP_WIN" 2>/dev/null)}"
unset _lm_wintemp_win

# Windows 版 Blender の実行ファイル（WSL から見た形）
export LM_BLENDER="${LM_BLENDER:-/mnt/c/Program Files/Blender Foundation/Blender 5.2/blender.exe}"

# MMD モデル（各自で用意。Windows の形のパス）。既定は一時フォルダの lm_ririse/ 以下
export LM_MODEL_PMX_WIN="${LM_MODEL_PMX_WIN:-$LM_WIN_TEMP_WIN/lm_ririse/彩澄りりせ.pmx}"

# フォント。Windows 側（Blender の中）と WSL 側（Pillow・ffmpeg）
export LM_FONT_DIR_WIN="${LM_FONT_DIR_WIN:-C:/Windows/Fonts}"
export LM_FONT_DIR_WSL="${LM_FONT_DIR_WSL:-/mnt/c/Windows/Fonts}"
# 確認用の札（カット番号など）に使う和文フォント
export LM_FONT_LABEL="${LM_FONT_LABEL:-$HOME/.fonts/NotoSansCJK-Regular.ttc}"

# 描画キューが Blender の稼働を調べる tasklist.exe（systemd から動かすと PATH に Windows 側がないため）
export LM_TASKLIST="${LM_TASKLIST:-/mnt/c/Windows/System32/tasklist.exe}"

# 作業用の一時ディレクトリ（ロックファイルや確認用の画）
export LM_TMP="${LM_TMP:-${TMPDIR:-/tmp}/lm}"
mkdir -p "$LM_TMP"

# 任意：明滅の検査に使う Python とスクリプト（公開物には入っていない。空なら検査を飛ばす）
export LM_LUMA_PY="${LM_LUMA_PY:-}"
export LM_LUMA_SCRIPT="${LM_LUMA_SCRIPT:-}"

# Windows の Blender にも渡す変数（値は Windows の形のまま渡る）
export WSLENV="${WSLENV:+$WSLENV:}LM_MODEL_PMX_WIN:LM_FONT_DIR_WIN:LM_WIN_TEMP_WIN"
