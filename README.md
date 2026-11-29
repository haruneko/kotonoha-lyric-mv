# 言の葉／彩りは澄み刹那を寿ぐ — MV 制作コード

Hal@修羅場P の曲「言の葉／彩りは澄み刹那を寿ぐ」（歌：彩澄りりせ／Synthesizer V 2）のリリック MV を作ったときのコードです。映像は素人の作者が言葉で注文し、Claude Code（Anthropic）が WSL から Windows 版 Blender を操作して作りました。

- 完成した動画：https://www.nicovideo.jp/watch/sm47098323

## これは何か・何でないか

- 本番の動画（1920×1080、312 秒）を作るのに実際に使ったスクリプトだけを、作業用のリポジトリから切り出したものです。途中で捨てた版は入れていません。
- **このままでは最初から最後まで再現できません。**
  - 作業中の中間ファイル（480／960 幅の時代の配置計画、Blender の設定の保存、描画済みのコマ）が要ります。
  - 手で走らせた工程もあります。
  - モデル・音源・フォント・紙のテクスチャは入っていません。
  - 歌詞はダミーです（字数と時刻は本物、字は「ら」に置き換え）。過去作の歌詞の断片（`assets/past_lyric_phrases.txt`、`assets/heap_words.txt`、星座の句）もダミーです。本物の歌詞は動画を見てください。
- 読み物・手本として出しています。「これと Claude Code を一緒に食わせれば、だいたい動くんじゃないか」くらいの温度です。動作の保証やサポートはしません。

## 前提の環境

- Windows 11 ＋ WSL2（Ubuntu）。スクリプトは WSL 側で動き、Blender は Windows 版を呼びます。
- Blender 5.2 ＋ MMD Tools
- ffmpeg（WSL 側）
- [uv](https://docs.astral.sh/uv/)：Python の依存（Pillow、numpy、scipy、matplotlib、opencv-python-headless）は `uv run --with …` でその場で入れます
- 各自で用意するもの：
  - MMD モデル（彩澄りりせ）。配布元の利用規約に従ってください。
  - 音源
  - 紙のテクスチャ：ambientCG の Paper001・Paper005（CC0、取り方は `assets/fx/LICENSES.txt`）
  - フォント：Noto Serif JP、Noto Sans JP、Noto Sans CJK、BIZ UD明朝、HG明朝E

## 使い方

```bash
# 1. 環境に合わせて lm_env.sh を書き換える（パスはすべてここにまとめてある）
# 2. 動かす前に毎回読み込む
source lm_env.sh
```

コードの中には絶対パスがありません。`LM_ROOT`、`LM_BLENDER`、`LM_MODEL_PMX_WIN`、フォントの場所などは、すべて `lm_env.sh` の環境変数から読みます。変数がないと、その場でエラーで止まります。

## 構成

| 場所 | 中身 |
|---|---|
| `tools/assemble_1080.py` | 区間ごとのコマを `tools/r1080/manifest_final_v4.json` の順につなぎ、音を付けて書き出す |
| `tools/r1080/` | 1080p 本番の各区間を作るスクリプト（Blender の描画、2D の合成、カメラの補間） |
| `tools/` | 共通の部品（MMD のポーズ・IK、降る歌詞、紙の質感などの仕上げ `fx.py`、描画キュー） |
| `scenes/` | Blender の中で走る場面スクリプト |
| `build/`、`lyrics.json` | 歌詞の時刻と行の配置 |
| `assets/` | 背景で降る言葉の断片（ダミー）。紙のテクスチャは `assets/fx/LICENSES.txt` の出典から各自で取得 |

区間ごとの入口（`manifest_final_v4.json` の区間名）：

| 区間 | 入口 |
|---|---|
| A1・題字 | `tools/r1080/a1_blender.sh` → `a1_compose.sh` |
| A2 | `tools/r1080/a2_blender.sh` → `sec_compose.py a2` |
| B・1S の頭（言葉の奔流） | `tools/r1080/s1_entry_torrent_post.sh` → `entry_torrent_fix_b.sh 1s` |
| 1S | `tools/r1080/s1_sand_build.sh` |
| 間奏1 | `tools/il_hourglass.sh` → `tools/r1080/il1_r1080.sh` |
| 2A | `tools/r1080/s2a_blender.sh` → `sec_compose.py 2a` |
| 2B・2S の頭 | `tools/r1080/s2b_entry_torrent_post.sh` → `entry_torrent_fix_b.sh 2s` |
| 2S・間奏2 | `tools/r1080/s2_final_1080_v7.sh`、`il2sky_v4_build.sh` |
| 奔流・3S | `tools/r1080/s3cs_build.sh` |
| 3S の終わり → 1A′ | `tools/r1080/w3cs_1080.sh`、`a1r_build.sh` |

ファイル名の `v15`、`v57` などは作業中の版の番号です。本番で使った版をそのまま残しています。

## クレジット

- 作詞・作曲・映像：Hal@修羅場P
- コード：Claude Code（Anthropic）と作者
- 歌声：彩澄りりせ（Synthesizer V 2）

## ライセンス

コードは MIT（`LICENSE`）。紙のテクスチャ（各自で取得）は ambientCG の CC0。
