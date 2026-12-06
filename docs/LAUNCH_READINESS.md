# EXMATCH 本番ローンチチェックリスト ＆ iOS/Androidアプリ化技術設計書

- **作成日**: 2026-12-06
- **目標マイルストーン**: 2027年1月 本番ローンチ（モバイルWeb＋PWA）→ 2027年春〜 iOS / Android ネイティブアプリ化検討
- **関連ドキュメント**: [RENEWAL_OVERVIEW.md](./RENEWAL_OVERVIEW.md)（社長確認用 刷新サマリー）／ [UI_GUIDE.md](./UI_GUIDE.md)（UI実装基準書）

---

## Section 1. 本番デプロイ前チェックリスト

### 1.1 自動診断コマンド（最初に必ず実行）
本番環境変数（`.env` / ホスティング環境変数）を適用した状態で、新設の Django 管理コマンドを実行します。外部ネットワーク通信を行わず、設定値とローカルDBメタデータのみで高速に判定します。

```bash
# 標準実行（[FAIL] が1件でもあれば非0終了）
python manage.py check_production_readiness

# 厳格実行（[WARN] も非0終了：本番カットオーバー直前の最終ゲート推奨）
python manage.py check_production_readiness --strict
```

### 1.2 本番公開前 必須チェック項目（実コード基準）

| カテゴリ | 確認項目 | 期待状態・実コード仕様 |
|---|---|---|
| **Django基本・秘密鍵** | `DEBUG` / `DJANGO_SECRET_KEY` | `DEBUG=False`、`DJANGO_SECRET_KEY` に十分なランダム長の本番鍵を設定（`insecure-dev-key` / `preview-secret` はNG）。`DEBUG=False` で HSTS（1年）・SSLリダイレクト・Secure Cookie が自動有効化（`config/settings.py`）。 |
| **データベース** | `DATABASE_URL` / マイグレーション | PostgreSQL を使用（SQLiteのまま本番投入しない）。`python manage.py migrate --check` で未適用マイグレーションが 0 件であること。 |
| **メディア・静的配信** | Cloudinary / WhiteNoise | `CLOUDINARY_CLOUD_NAME`, `CLOUDINARY_API_KEY`, `CLOUDINARY_API_SECRET` を本番アカウント値で設定。`python manage.py collectstatic --noinput` が 0 エラーで完了すること。 |
| **決済（Stripe）** | API鍵・Price ID・Webhook | `STRIPE_PUBLIC_KEY` (`pk_live_...`), `STRIPE_SECRET_KEY` (`sk_live_...`), `STRIPE_ENDPOINT_SECRET` (`whsec_...`) を設定。本番キー時はサンドボックス Price ID へのフォールバックが無効化されるため、環境変数 `STRIPE_PRICE_STANDARD_{1M,3M,6M,12M}`・`STRIPE_PRICE_PLUS_{1M,3M,6M,12M}`（および `OPTION_DISCOUNT_ACTIVE=true` 時は `STRIPE_PRICE_PLUS_{1M,3M,6M,12M}_HALF`）をすべて設定し、Webhook エンドポイントの疎通と `ProcessedWebhookEvent` 冪等性を本番テスト決済1件で確認する。 |
| **メール送信** | `post_office` / SMTP | `DJANGO_EMAIL_BACKEND` が `console` / `locmem` ではなく `post_office.EmailBackend`（または本番SMTP/送信サービス）になっており、`DJANGO_EMAIL_HOST` / `USER` / `PASSWORD` / `DJANGO_DEFAULT_FROM_EMAIL` / `CONTACT_EMAIL` が正しく設定され、`send_queued_mail`（定期ジョブ）を含めて実到達を確認すること。 |
| **HTTPS・CORS・CSRF** | ドメイン・オリジン整合 | `BACKEND_DOMAIN`, `FRONTEND_BASE_URL`, `ACCOUNT_PROTOCOL=https` を本番ドメインへ設定。`ALLOWED_HOSTS`・`CORS_ALLOWED_ORIGINS`・`CSRF_TRUSTED_ORIGINS` に本番フロントURLが含まれ、`localhost` / `http://` 依存がないこと。`ACCOUNT_LOGOUT_ON_GET=False` 維持。 |
| **フロントエンドビルド・PWA・ヘッダ** | Viteビルド・`_headers`・OGP・SW | `VITE_API_BASE`（末尾 `/api/` 必須）、`VITE_TERMS_URL`、`VITE_PRIVACY_URL`、`VITE_SALES_DISCLOSURE_URL`（いずれも `https://`）を設定のうえ `cd frontend && npm run build` が 0 エラーで完了すること。`frontend/public/_headers`（`X-Frame-Options`, `X-Content-Type-Options`, `Referrer-Policy`, `Permissions-Policy`, `CSP`, `/sw.js`・`/index.html` の `no-cache`）、ASCIIアイコン `/512x512.png`、絶対URL OGP（`https://exmatch.jp/img/kv.webp`）、`navigateFallbackDenylist`（`/api`・`/admin` 等をSWから除外）、`vite:preloadError` 自動復帰および SPA フォールバック（`_redirects`）が有効であること。 |
| **管理画面・監査運用** | 審査・通報・退会運用 | Django 管理画面（`/admin/`）で ①本人確認書類（`VerificationSubmission` / 非公開 `BinaryField` の `VerificationDocument`、`reviewer`/`reviewed_at` 自動記録）、②通報管理（`ReportAdmin`、`reviewed_by`/`reviewed_at`/`review_note` 自動記録）、③NGワード・レート制限、④スタッフアカウント権限とバックアップ手順を確認すること。 |
| **退会（アカウント削除）** | フロント・バックエンド双方実装済み（◎） | バックエンド `POST /api/me/deactivate/`（`MeDeactivateAPI`：書類バイナリ・写真・カスタム項目・メール・トークン削除＋匿名化ソフトデリート）およびフロントエンド `MyPage.vue` 末尾の `ConfirmSheet` 二重確認付き退会導線を双方実装済み。本番前にテストアカウント1件で退会→`/home` 遷移→再ログイン不可を疎通確認すること。 |

---

## Section 2. 既存Webアプリを包む方式での iOS / Android アプリ化（Capacitor 等）技術設計

### 2.1 技術的な結論：**ラップ可能（◎）**
現行の EXMATCH アーキテクチャは **Vue 3 + Vite（静的ビルド `dist/`）＋ Django REST Framework（`TokenAuthentication`）＋ 430px モバイルアプリシェル** で構成されており、**Capacitor（Ionic）等の WebView ラッパーで画面・ビジネスロジックを作り直さずにそのまま iOS / Android アプリ化できる構造**です。

- Cookie セッション依存ではなく `Authorization: Token <key>` ベースのため、WebView（`capacitor://localhost` / `https://localhost`）からのクロスオリジン API 通信と相性が良い。
- ルーティング・ボトムシート・画像トリミング・フォーム操作がすべて SPA 内で完結している。

### 2.2 今回の刷新で既にクリア済みのモバイルアプリ土台
- **Safe Area & Viewport**: `viewport-fit=cover`、`env(safe-area-inset-top/bottom)`、`100vh → 100svh → 100dvh` の正しいフォールバック順、ルート `overscroll-behavior-y: none`。
- **操作エルゴノミクス**: 全インタラクティブ要素 `>=44px` タップ領域、主CTA `48px`、全フォーム入力 `>=16px`（iOS自動ズーム防止）、ブラウザ `alert()`/`confirm()` 全廃（`BottomSheet` / `ConfirmSheet` 統一）。
- **WebView互換メディア入力**: 証明書・写真アップロードは `<input type="file" accept="image/*">` でカメラ強制（`capture`）なし、提出前プレビュー＆選び直しフロー実装済み。
- **ナビゲーション＆PWA**: 案A 王道4タブ下部ナビ（`探す / いいね / チャット / マイページ`）、フォーカス画面での自動非表示、専用404画面、PWAマニフェスト（`display: standalone`, `orientation: portrait`）整備済み。

### 2.3 App Store / Google Play 審査で必ず対応が必要な 3 大論点

技術的に「包んで動く」ことと「両ストアの審査に通る」ことは別問題です。特に以下の 3 点は事前合意が必須です。

#### 論点①：課金ガイドライン（Stripe Web決済 vs アプリ内課金 IAP）— 最重要
- **規約上の制約**: Apple App Store（Guideline 3.1.1）および Google Play Payments Policy では、マッチングアプリの有料会員権・オプションのような **デジタル機能課金をネイティブアプリ内の Stripe Web Checkout で完結させると審査リジェクト対象** になります。
- **現実的な選択肢**:
  1. **Phase 1（推奨・最速）**: まずは **モバイルWeb＋PWA** でローンチする。ブラウザ配信のため Stripe 決済を現行のまま即稼働でき、手数料（3.6%前後）も抑えられ、ホーム画面追加でネイティブに近い全画面体験を提供可能。
  2. **Phase 2（ストア展開時）**: ネイティブアプリ化に踏み切るタイミングで、**アプリ内課金（StoreKit 2 / Google Play Billing、例：RevenueCat 等で統合）** を導入し、決済完了レシートを Django バックエンドへ連携して `UserProfile.plan_expiry` / `option_expiry` を更新する設計へ拡張する（または日本の改正法・外部課金リンク規定の最新適用条件を法務確認のうえ設計する）。

#### 論点②：マッチングアプリ特有の必須審査要件（実コード適合状況）

| ストア審査要件 | 現行コード実装状況 | ストア申請前の残タスク |
|---|---|---|
| **18歳以上・年齢/本人確認** | **実装済み**（`VerificationSubmission` `identify` 承認制＋管理画面審査＋未確認時の機能制限） | ストアメタデータの年齢レーティング（17+ / 18+）設定・利用規約への明記 |
| **ユーザー通報・ブロック機能** | **実装済み**（`POST /api/reports/`・`POST /api/block/<uid>/toggle/`・双方向遮断・`ReportAdmin` 監査記録） | 現状のまま適合 |
| **不適切コンテンツ対策** | **実装済み**（`NG_WORDS` メッセージフィルタ・画像バイナリ実検証・通報時対応履歴） | 24時間以内の通報確認・強制退会運用フロー（運用ルール文書化） |
| **アプリ内アカウント削除（退会）** | **フロント・バックエンド双方実装済み（◎）**（`POST /api/me/deactivate/` ＋ `MyPage.vue` の `ConfirmSheet` 二重確認フロー → トークン破棄 → `/home` 遷移） | 現状のまま適合（Apple Guideline 5.1.1(v) / Google Play Data Deletion 準拠） |

#### 論点③：ネイティブアプリ品質のための追加実装要素
1. **プッシュ通知（APNs / FCM）**: いいね受信・マッチ成立・新着メッセージ通知をアプリ閉じ時にも届けるため、Capacitor Push Notifications プラグイン＋デバイストークン登録APIを追加。
2. **Universal Links / Android App Links**: パスワード再設定メールやメール認証リンクをタップした際、ブラウザではなくアプリ内対象画面へ復帰させるための `apple-app-site-association` / `assetlinks.json` 配置。
3. **認証トークン永続化**: WebView 環境での `localStorage` 揮発対策として、Capacitor Preferences / Keychain（iOS）・EncryptedSharedPreferences（Android）への移行。
4. **CORS オリジン追加**: `config/settings.py` の `CORS_ALLOWED_ORIGINS` に `capacitor://localhost` / `https://localhost` を許可追加。

### 2.4 推奨 2 段階ローンチ戦略

| フェーズ | 時期目安 | 提供形態 | 狙い・メリット |
|---|---|---|---|
| **Phase 1（先行本番公開）** | **2027年1月** | **モバイルWeb ＋ PWA** | ストア審査待ち・IAP開発コストゼロで最速公開。現行の Stripe 決済・430pxアプリUI・PWA全画面体験をそのまま活かし、初期会員獲得と KPI（登録率・本人確認率・課金率）を検証。 |
| **Phase 2（ストア展開）** | **2027年春〜** | **Capacitor ラップ（iOS / Android）** | 事業の手応えを確認した段階で、IAP（StoreKit / Play Billing）・プッシュ通知・Universal Links を追加し、App Store / Google Play へ申請（退会導線は既に実装済み）。 |

---

## Section 3. 社長確認後の残作業ロードマップ（2026年12月〜2027年1月）

| 時期 | マイルストーン | 主な作業内容 |
|---|---|---|
| **2026年12月 第2週**<br>（12/7〜12/13） | **社長レビュー＆方針確定** | [RENEWAL_OVERVIEW.md](./RENEWAL_OVERVIEW.md) と実機プレビューで確定方針（ログイン後写真鮮明表示・メール認証 `optional`・P0/P1修正済）を共有し、残り論点（相互開示ロック範囲／ゴールドリング条件）を確定。 |
| **2026年12月 第3週**<br>（12/14〜12/20） | **仕様微調整＆法務URL確定** | 確定方針を `core/unlock.py` へ反映。利用規約・プライバシーポリシー・特商法表記の最終URLを確定し環境変数へ設定。 |
| **2026年12月 第4週**<br>（12/21〜12/27） | **本番インフラ・決済・メール結合** | PostgreSQL・Cloudinary本番・Stripe本番 Price ID/Webhook・本番SMTP/post_office を設定し、`python manage.py check_production_readiness --strict` をオールグリーン化。 |
| **2027年1月 第1〜2週** | **最終QA＆ソフトローンチ** | 実機（iOS Safari / Android Chrome / PWAホーム追加）で登録→探す→本人確認審査→決済→チャット→退会まで E2E 通し確認後、**モバイルWeb＋PWA で本番公開**。 |
| **2027年春〜** | **ネイティブアプリ化（Phase 2）** | Phase 1 の稼働指標を踏まえ、Capacitor ラップ＋IAP＋プッシュ通知＋Universal Links を実装し、App Store / Google Play 申請へ移行。 |
