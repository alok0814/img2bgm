# img2bgm

BLIPによる画像キャプション、GPT-3.5によるタグ提案、Replicate MusicGenでの合成、pygameによる再生を一気通貫で実現。

## 🎯 主な機能

- 画像を選択 → BLIP-2でキャプション生成
- GPT-3.5 Turboでジャンル、楽器、ムードをJSONタグで提案
- 寺院・仏教風BGMを必ず含むプロンプト生成
- BGMの長さを10～30秒で調整可能なスライダー
- 進捗バーで4段階（Caption→Tags→Music→Download）を可視化
- 選択画像のファイル名表示
- 提案タグのチェックリスト表示
- Play／Stop／Downloadボタンで再生制御とファイル保存

## 🛠️ 必要環境

- Python 3.11以上
- OS: macOS / Windows / Linux
- tkinter GUI、pygame再生、Metal MPS（Apple Silicon時）

## 📦 インストール手順

```bash
git clone https://github.com/<ユーザ名>/img2bgm.git
cd img2bgm
python3.11 -m venv venv
source venv/bin/activate  # Windows: venv\Scripts\activate
pip install -r requirements.txt
export OPENAI_API_KEY="sk-..."
export REPLICATE_API_TOKEN="r8-..."
python img2bgm_gui.py
```

## 📁 ファイル構成

```
img2bgm/
├── img2bgm_gui.py      # GUIアプリ本体
├── requirements.txt    # 依存パッケージ一覧
├── README.md           # プロジェクト概要と手順
└── .gitignore          # Git除外設定
```

## ⚠️ 注意

- OpenAIおよびReplicateのAPIキーは他人と共有しないでください。
- Replicateモデルは課金設定が必要な場合があります。
- 初回起動時にモデルのダウンロードが発生し、数分かかることがあります。
