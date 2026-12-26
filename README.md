# 日本株おすすめ分析・保有管理・シミュレーションPWA

完全無料・サーバーレス構成（GitHub Pages + GitHub Actions + 標準Web Push API）で動作する、個人投資家向けの日本株分析＆ポートフォリオ管理PWAです。

## ファイル構成

```text
.
├── index.html                        # 単一HTMLのPWA本体（Tailwind CSS + Chart.js CDN）
├── manifest.json                     # PWAマニフェスト（standalone / ダークテーマ / SVGアイコン）
├── sw.js                             # Service Worker（キャッシュ・push受信・notificationclick）
├── scripts/
│   ├── send-push.js                  # 売買シグナル判定＆Web Push送信スクリプト
│   └── portfolio.json                # 通知バッチが参照する保有・監視銘柄サンプルデータ
├── .github/
│   └── workflows/
│       └── daily-push.yml            # 毎日 17:00 JST (08:00 UTC) 自動実行ワークフロー
└── README.md
```

## 主な機能

1. **銘柄おすすめ＆分析ダッシュボード**
   - 証券評価、予想配当利回り、株主優待（内容・権利確定月・最低投資額）、PER/PBR をカード／テーブル表示
   - 総合スコア（`証券評価 × 配当利回り × 優待魅力度`）でのソート・絞り込み
   - NTT、トヨタ自動車、イオン、三菱UFJ FG、JT などのサンプルデータ内蔵
2. **保有証券管理＆シミュレーション**
   - 保有銘柄の登録・編集・削除（`localStorage` 自動保存、`portfolio.json` の入出力対応）
   - 評価額・含み損益・年間予想配当金（税引前 / 税引後 20.315%）・優待込み総合利回りのリアルタイム計算＆円グラフ表示
   - 「あとN株買い増したら平均取得単価と利回りがどう変わるか」スライダー試算
3. **売買シグナル判定＆Web Push通知**
   - 目標価格・証券評価・配当利回りから「買い推奨」「売り推奨」「ホールド」を自動判定
   - ユーザー操作トリガーで通知許可を取得し、`PushSubscription` JSON をコピー／ダウンロード（iOS Safari 16.4+ 対応）
   - 毎日17:00 JSTに損益サマリー・売買アラート・注目銘柄を簡潔なプッシュ通知で配信

---

## 最小セットアップ手順（約5分）

### 1. VAPID鍵ペアを生成する

ローカル端末で以下のコマンドを実行します。

```bash
npx web-push generate-vapid-keys
```

出力される `Public Key` と `Private Key` を控えておきます。
※ **`Private Key` は絶対にHTMLやリポジトリ内にコミットしないでください。**

### 2. GitHubリポジトリ作成 & GitHub Pages公開

1. GitHubに新しいリポジトリを作成し、このファイル一式をプッシュします。
2. リポジトリの **Settings → Pages** を開きます。
3. **Build and deployment** の Source で `Deploy from a branch` を選び、`main` ブランチの `/ (root)` を指定して保存します。
4. 数十秒〜1分後に `https://<ユーザー名>.github.io/<リポジトリ名>/` が公開されます。

### 3. アプリから PushSubscription JSON を取得する

1. 公開した GitHub Pages のURLをブラウザで開きます。
   - **iOS Safari の場合**: 共有ボタン → **「ホーム画面に追加」** を行い、ホーム画面のアイコンから起動してください（iOS 16.4以降）。
2. **「通知設定」** タブを開きます。
3. 手順1で生成した **VAPID Public Key** を入力します。
4. **「通知を有効にする（Web Push購読）」** ボタンを押して通知を許可します。
5. 表示された `PushSubscription` JSON をコピーまたはダウンロードします。

### 4. GitHub Secrets を登録する

リポジトリの **Settings → Secrets and variables → Actions → New repository secret** から以下を登録します。

| Secret名 | 設定値の例 |
|---|---|
| `VAPID_PUBLIC_KEY` | 手順1で生成した Public Key |
| `VAPID_PRIVATE_KEY` | 手順1で生成した Private Key |
| `VAPID_SUBJECT` | `mailto:your-email@example.com` |
| `PUSH_SUBSCRIPTION` | 手順3でコピーした `PushSubscription` JSON（複数端末は配列 `[sub1, sub2]` も可） |
| `APP_URL` | （任意）`https://<ユーザー名>.github.io/<リポジトリ名>/` |

### 5. 動作確認（手動テスト）

1. GitHubリポジトリの **Actions** タブを開きます。
2. **Daily Web Push Notification** を選択し、**Run workflow** から手動実行します。
3. 端末に17:00用のサマリー通知が届けば完了です！

---

## ローカルで送信内容をドライラン確認

```bash
node scripts/send-push.js --dry-run
```

## 保有銘柄データを通知バッチへ反映する方法

1. アプリの **「保有管理・試算」** タブで **「JSON出力」** をクリックし、`portfolio.json` をダウンロードします。
2. リポジトリの `scripts/portfolio.json` を差し替えてプッシュします。
3. 以降、毎日 17:00 JST（08:00 UTC）の実行時に最新の保有銘柄でサマリーと売買シグナルが判定されます。

> **免責事項**: 本アプリおよびサンプルデータは学習・試算・デモ目的のものです。表示株価・配当・優待・証券評価はモックデータを含みます。実際の投資判断は必ず最新の公式情報をご確認ください。
