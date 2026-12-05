# EXMATCH UI改善 Codex 依頼プロンプト集

> **伴走ドキュメント**: 本ドキュメントは `docs/UI_GUIDE.md` と対になる実践用プロンプト集です。  
> Codex へ UI 改善を依頼する際は、**毎回 `docs/UI_GUIDE.md` を参照させながら、Phase 0 → Phase 3 の順に 1 タスク 1 画面単位で進める**ことを前提としています。

---

## このプロンプト集で前提とする EXMATCH の UI 方針

| 項目 | 決定事項 |
|---|---|
| **トーン＆ターゲット** | 20代後半〜30代の真剣な婚活ユーザー向け。Pairs / Omiai 水準の**清潔感・誠実さ・信頼感**をベースに、EXMATCH の既存アイデンティティをモダンに洗練する |
| **ブランドカラー** | 既存カラーを継承しセマンティックトークン化：Primary `#004C71`（ネイビー）、Accent `#F07884`（コーラルピンク）、LCIQ `#F6AB00`（アンバー）、Soft Tint `#EAF2F4`（淡いブルーグレー）＋ 白／明るいニュートラル背景 |
| **レイアウト方針** | **完全モバイルファースト**。PC 閲覧時は落ち着いたニュートラル背景の中央にスマホ幅シェル（`max-width: 430px`）を配置。将来の iOS / Android WebView アプリ化に備え Safe Area 対応必須 |
| **技術スタック** | 既存の **Vue 3.5 + Vite 7 + Bootstrap 5.3.7 + Dart Sass + `@tabler/icons-vue`** を維持。**Tailwind CSS は導入しない**（新規 UI フレームワーク追加も禁止） |
| **厳守 NG** | 昔ながらのポータル風枠線・テーブルレイアウト／広告・バナー乱立／派手なグラデーション・ネオン・過剰アニメなど流行りギミック。**普遍的でベーシック、余白が整った清潔な UI** を最優先 |

---

## 全体ロードマップ（`docs/UI_GUIDE.md` 準拠・4フェーズ構成）

| Phase | テーマ | 主な対象 | 目安タスク数 |
|---|---|---|---|
| **Phase 0** | 共通基盤整備 | `_tokens.scss`・SCSS/Bootstrap 整理・`@tabler/icons-vue` 統一・PC 中央 430px シェル・共通ボトムシート基盤 | 1〜2回 |
| **Phase 1** | 代表 1 画面の基準確定 | `/search`（`Search.vue` + `UserCard.vue`）※ここで見た目の基準を確定 | 1回（＋微調整） |
| **Phase 2** | 主要画面への横展開 | **2-A** `/users/:uid`（詳細）／ **2-B** `/mypage`（マイページ）／ **2-C** `/chats`・`/matches`・いいね系 | 3回 |
| **Phase 3** | 段階的機能解放＆LCIQ 導線仕上げ | **3-A** ブラー写真＋アンロックボトムシート・`is_verified` 整合・LCIQ 表示 ／ **3-B** `Onboarding.vue`・`ProfileEdit.vue` | 2回 |
| **仕上げ** | Codex セルフ UI 監査 | 全画面・全スタイルを対象に NG 表現・色直書き・タップ領域・16px フォーム等を自動点検 | 1回（＋要修正分） |

---

## 1. 進め方の基本ルール

### ルール 1：毎回 `docs/UI_GUIDE.md` を最優先参照させる
Codex はセッションが変わると前回の前提を忘れます。すべてのプロンプト冒頭に **「まず `docs/UI_GUIDE.md` を熟読し、全ルールを厳守して実装すること」** を必ず含めてください（本プロンプト集の各テンプレートには組み込み済みです）。

### ルール 2：1 タスク 1 画面（または 1 コンポーネント群）で小さく進める
複数画面を一度に依頼すると、余白の粒度やクラス設計が崩れやすく、差分レビューも困難になります。以下のサイクルを毎回回してください。

1. **依頼**：該当 Phase のプロンプトを 1 つだけ Codex に渡す
2. **ビルド確認**：Codex に `cd frontend && npm run build` を実行させ、エラーゼロを確認
3. **実機幅チェック**：ブラウザの開発者ツールで **375px（iPhone SE 相当）・390px（標準スマホ）・1280px（PC で 430px 中央シェル表示）** の 3 幅を目視確認
4. **コミット**：見た目が OK になったら画面単位で Git コミット（戻せる状態を維持）
5. **次タスクへ**：1 つ前の画面が基準として固まってから次へ進む（特に **Phase 1 が全体の基準**になるため、Phase 1 が納得できるまで Phase 2 に進まない）

### ルール 3：既存ロジック・API 仕様は勝手に変えない
UI 改修フェーズでは、Django バックエンドの API 契約・認証ガード・Pinia ストアの業務ロジックを壊さないことが最重要です。API に未返却のデータが必要な場合は、フロントでダミー値を捏造させず **「フォールバック表示＋必要な API 追加案のメモ」** に留めるよう指示します。

### ルール 4：参考スクリーンショットを添えるときの「真似したい 3 点＋変える点」テンプレ
参考スクショをただ貼るだけだと、Codex がブランド色や構成まで丸コピーして EXMATCH らしさが失われます。スクショを添付するときは、必ず以下のテンプレートに 1 行ずつ記入してプロンプト末尾に差し込んでください。

```text
【参考スクリーンショットの指示（必ずこの意図に沿って反映すること）】
添付画像はレイアウト・余白感の参考です。そのまま丸コピーせず、以下の方針で取り入れてください。

■ 真似したい 3 点（取り入れる要素）
1. [例：写真の比率（4:5）とカード角丸、カード同士の余白のゆとり]
2. [例：カード下部テキストを3行以内に抑えた情報密度と、文字サイズ・ウェイトのメリハリ]
3. [例：検索条件フィルターをボトムシートで開き、チップ選択＋下部固定の確定ボタンにする操作感]

■ EXMATCH 流に変える点（真似しない要素）
- カラーは添付画像の色を使わず、必ず EXMATCH のセマンティックトークン（#004C71 / #F07884 / #F6AB00 / #EAF2F4 基調）を使う
- 添付画像内の広告バナー・キャンペーン帯・過度な装飾バッジは再現しない
- [例：相性表示は添付画像の星評価ではなく、docs/UI_GUIDE.md の LCIQ 相性ピルバッジ仕様に従う]
```

### ルール 5：出力が少しブレたときの修正指示ショートフレーズ集
1 回の出力で 100 点にならなくても、以下のように具体的に軌道修正すると速く仕上がります。

- **情報過多・ゴチャつきを直す**：  
  「`docs/UI_GUIDE.md` のカード情報密度ルールに違反しています。1 カードあたりテキスト 3 行以内・LCIQ バッジ 1 個に絞り、余白を 1 段階広げてください。」
- **古臭い枠線・テーブル感を消す**：  
  「外枠の濃いボーダーや格子状の区切り線を外し、背景色のコントラストと余白（16px / 24px）だけでグルーピングしてください。」
- **派手さ・ギミックを抑える**：  
  「グラデーション・強い影・派手なホバーアニメーションを削除し、フラットで誠実な Pairs / Omiai 水準のベーシック表現に戻してください。」
- **色の直書きを戻させる**：  
  「コンポーネント内に HEX 色の直書きが残っています。すべて `frontend/src/styles/global/_tokens.scss` の CSS 変数に置き換えてください。」

---

## 2. Phase 0〜Phase 3 コピペ用 Codex 依頼プロンプト

### Phase 0：共通基盤整備（トークン・SCSS 整理・アイコン統一・430px 中央シェル・ボトムシート）

> **狙い**：以降すべての画面改修がブレないように、「色・余白・文字・シェル・ボトムシート・アイコン」の土台だけを先に整えます。この段階では各ページの中身には踏み込みません。

```text
まず `docs/UI_GUIDE.md` を最初から最後まで読み込み、デザイン原則・トークン体系・レイアウト仕様・NG ルールをすべて把握してください。

今回のタスクは **Phase 0（共通基盤整備）** です。
個別ページ（Search / MyPage / ProfileDetail 等）の中身はまだ作り変えず、全画面の土台となるスタイル基盤・アプリシェル・共通ボトムシート・アイコン方針を整備してください。

### 対象ファイル
- 新規作成:
  - `frontend/src/styles/global/_tokens.scss`
  - `frontend/src/components/BottomSheet.vue`（共通ボトムシート基盤）
- 更新対象:
  - `frontend/index.html`（`<html lang="ja" data-brand="exmatch">` 付与、`theme-color` を `#FFFFFF` に更新して白基調ヘッダーと統一、`viewport-fit=cover` 維持確認）
  - `frontend/vite.config.js`（PWA マニフェストの `theme_color` を `#FFFFFF`、`background_color` を白／淡ニュートラル系に更新して整合）
  - `frontend/src/styles/bootstrap.scss`
  - `frontend/src/styles/global/_global.scss`
  - `frontend/src/styles/global/_override.scss`
  - `frontend/src/styles/main.scss`
  - `frontend/src/styles/parts/_layout.scss`
  - `frontend/src/styles/parts/_footer.scss`
  - `frontend/src/layouts/MainLayout.vue`
  - `frontend/src/components/FooterNav.vue`

### 実装要件
1. **セマンティック CSS トークン整備（`_tokens.scss`）**
   - `docs/UI_GUIDE.md` に準拠し、`:root, [data-brand="exmatch"]` 配下に Surface / Text / Brand / LCIQ / Border / Status / Typography / Spacing / Radius / Shadow / Safe Area / App Shell / `--photo-blur` の CSS 変数を定義すること。
   - EXMATCH ブランド基準色（Primary `#004C71`、Accent `#F07884`、LCIQ `#F6AB00`、Soft Tint `#EAF2F4`）を正とし、白・明るいニュートラル背景で清潔感と WCAG AA 以上のコントラストを確保すること。
   - 将来のマルチブランド切替（`data-brand="tokyomotion"` / `data-brand="womens"`）に備え、色・フォント・角丸はすべて CSS 変数経由で参照できる構造にすること。
   - Bootstrap 5.3 の `--bs-*` 変数と競合・二重定義が起きないよう、`bootstrap.scss`・`_global.scss`・`_override.scss` の読み込み順と参照関係を整理すること（`_global.scss` の `.container { max-width: 1024px !important; }` など 430px シェルと衝突する指定も整理）。
2. **モバイルファースト中央シェル（`max-width: 430px`）＆ WebView 対応**
   - `MainLayout.vue` と `_layout.scss` で、スマホ幅では全幅・PC 幅では落ち着いたニュートラル背景の中央に `max-width: 430px` のアプリシェルを配置すること（固定ヘッダー・ボトムナビ・ボトムシートも 430px シェル幅内に正しく収めること）。
   - `router.js` のルート定義は変えず、`MainLayout.vue` 側で入力集中ルート（`onboarding`, `onboarding-required`, `profile-edit`, `plan-checkout`, `chat-room`）のとき `FooterNav` を非表示にする制御を追加すること（現行は `auth.isAuthed` 判定のみで未実装のため）。
   - `--app-h` は `100vh` → `100svh` → `100dvh` の正しいフォールバック順序へ修正し、`env(safe-area-inset-top)` / `env(safe-area-inset-bottom)` をヘッダー・`FooterNav` に正しく加算すること。
   - `overscroll-behavior-y: none`、`-webkit-tap-highlight-color: transparent`、ナビ・ボタンの `user-select: none` を整備すること。
3. **ボトムナビゲーション（`FooterNav.vue`）の基準統一**
   - 既存 4 タブのルーティングと未読バッジ動作を維持しつつ、高さ `calc(var(--bottom-nav-h) + var(--safe-bottom))`（コンテンツ領域 `58px`）、`22〜24px` アイコン（`@tabler/icons-vue`）＋ `11px`（`var(--text-xs)`）日本語ラベル、各タブのタップ領域 44×44px 以上に整えること。
   - 未読バッジは 100 件以上で `99+` 表示にすること。
4. **共通ボトムシート（`BottomSheet.vue`）の新規作成**
   - 検索フィルター・アンロック案内・各種確認で使い回せる汎用コンポーネントとして作成すること。
   - 上部ドラッグハンドル（36×4px）、`border-radius: 20px 20px 0 0`、最大高さ `85dvh`、内部のみスクロール（`overscroll-behavior: contain`）、下部 `calc(16px + env(safe-area-inset-bottom))`、PC 時も 430px シェル幅に収まること。
   - 背景タップ・閉じるボタン（44×44px）・`Esc` キーで閉じられること。
5. **アイコン・不要スタイル整理**
   - アイコンは `@tabler/icons-vue` に統一する方針とし、`_global.scss` 内の未使用な Material Symbols / FontAwesome 依存や未読込の `frontend/src/style.css` について、影響範囲を確認したうえで安全に整理（または廃止予定を明記）すること。
   - フォームの `input` / `textarea` / `select` のベーススタイルは `font-size: 16px` 以上を `_override.scss` で保証すること。

### 厳守事項・変更禁止範囲
- Vue 3.5 + Vite 7 + Bootstrap 5.3.7 + Dart Sass + `@tabler/icons-vue` を維持すること。**Tailwind CSS や新しい UI ライブラリは絶対に追加しないこと。**
- バックエンド（Django）ファイル、API 呼び出し、`router.js` のルート定義、各 View の業務ロジックは変更しないこと。
- 派手なグラデーション・過度なドロップシャドウ・装飾ギミックは入れないこと。

### 完了条件・確認観点
- `cd frontend && npm run build` がエラー・警告崩れなく通ること。
- 375px / 390px / 1280px（PC 閲覧時に 430px 中央シェル内に収まり、`FooterNav` がはみ出さない）で崩れがないこと。
- 完了後、以下を簡潔に報告すること：
  1. 変更・新規作成したファイル一覧と要点
  2. 定義した主要トークン一覧
  3. 既存ページへの影響・注意点（もしあれば）
```

---

### Phase 1：代表 1 画面の基準確定（`/search`：`Search.vue` + `UserCard.vue`）

> **狙い**：最も見られる `/search`（お相手検索一覧＋フィルターボトムシート＋ユーザーカード）を **EXMATCH のビジュアル基準画面** として完成させます。  
> 参考スクショを併用する場合は、下の `【参考スクリーンショットの扱い】` 枠を埋めて一緒に送ってください（使わない場合はそのブロックを削除してください）。

```text
まず `docs/UI_GUIDE.md` を読み込み、Phase 0 で整備した `frontend/src/styles/global/_tokens.scss` と `frontend/src/components/BottomSheet.vue` を確認してください。

今回のタスクは **Phase 1（代表 1 画面の基準確定：`/search`）** です。
この画面が今後の全画面のデザイン基準になります。20代後半〜30代の真剣な婚活ユーザーに信頼される、Pairs / Omiai 水準の「清潔感・誠実さ・洗練された余白」を徹底して仕上げてください。

### 対象ファイル
- `frontend/src/views/Search.vue`
- `frontend/src/components/UserCard.vue`
- `frontend/src/styles/pages/_search.scss`
- `frontend/src/styles/pages/_feed.scss`（`Search.vue` / `UserCard.vue` が参照している場合のみ）
- ※未使用残存の `frontend/src/components/SearchSidebar.vue` は参照元がないことを確認し、この画面では使用しないこと

### 実装要件
1. **検索ヘッダー＆フィルター導線（`Search.vue`）**
   - 情報過多や広告・バナー風の帯を一切置かず、清潔なトップバー（画面タイトル＋検索条件ボタン＋適用中条件の簡潔なチップ表示のみ）に整理すること。
   - フィルター UI は Phase 0 の共通 `BottomSheet.vue` を使用し、年齢・居住地・LCIQ レンジ等の絞り込みをモバイルで押しやすく（各チップ・ボタン高さ 44px 相当、フォーム 16px 以上）整理すること。
   - 条件クリア・適用 CTA をボトムシート下部に分かりやすく配置し、Safe Area を考慮すること。
   - ローディング状態（スケルトン等）と検索結果 0 件時の空状態（条件緩和 CTA つき）を清潔に整えること。
2. **ユーザーカード（`UserCard.vue`）の情報設計・ビジュアル基準**
   - **枠線だらけのポータル感を排除**し、クリーンな白カード＋繊細な角丸・控えめな影（トークン参照）＋ゆとりのある余白で構成すること（検索一覧は視認性の高い 2 カラム清潔感カードを基本推奨）。
   - 写真は `4:5`（または `3:4`）比率・`object-fit: cover; object-position: center top;` で顔が切れないように統一し、写真上のバッジは最大 2 個までとすること。
   - **一覧カード内の過剰な Splide 装飾矢印や LCIQ 拡大モーダルは整理し、カードタップで `/users/:uid` 詳細画面へスムーズに遷移させること**（複数枚写真の鑑賞や LCIQ 詳細は詳細画面へ委譲。なお現行 `PublicProfileSerializer` も `lciq_image_url` は未返却）。
   - **カード内テキストは最大 3 行ルール**を厳守すること：
     - 1 行目：ニックネーム・年齢・居住地（視認性の高い階層）
     - 2 行目：LCIQ バッジ 1 個（コンパクトピル、`font-variant-numeric: tabular-nums`、レーダーや 6 因子は入れない）＋ 本人確認バッジ（既存の承認段階アイコンを邪魔にならない配置で整理）
     - 3 行目：一言 PR または共通点・主要プロフィール項目を 1 行省略（`text-overflow: ellipsis`）
   - 「いいね」等の主要アクションボタンは誠実なトーンでタップ領域 44px 以上（主 CTA は 48px 目安）、隣接ボタン間隔 8px 以上を確保すること。
3. **トークン・アイコン徹底**
   - コンポーネント内・SCSS 内の HEX 色直書き（`#0d6efd`, `#111`, `#f5f7f9` 等）を排除し、すべて `_tokens.scss` の CSS 変数に置換すること。
   - アイコンはすべて `@tabler/icons-vue` に統一すること。
   - カードリスト最下部が `FooterNav` に隠れないよう下部余白を確保すること。

【参考スクリーンショットの扱い（スクショを添付しない場合はこのブロックを削除）】
添付画像はレイアウト・余白・情報密度の参考です。丸コピーせず以下の方針で反映してください。
■ 真似したい 3 点：
1. [記入：例）写真の見せ方とカード角丸・余白のバランス]
2. [記入：例）テキスト3行以内の情報整理と文字サイズの強弱]
3. [記入：例）フィルターボトムシートのチップ配置と下部ボタン]
■ EXMATCH 流に変える点：
- 色はすべて EXMATCH のセマンティックトークン（#004C71 / #F07884 / #F6AB00 / #EAF2F4 基調）を使用
- 添付画像内の広告・プロモバナー・過剰装飾は再現しない
- [記入：その他 EXMATCH 仕様に合わせる点]

### 厳守事項・変更禁止範囲
- 検索 API のクエリパラメータ・ページネーション・いいね送信ロジック・詳細遷移（`/users/:uid`）は壊さないこと。
- Tailwind CSS や新規ライブラリの追加は禁止。
- `UserCard.vue` は `/matches` 等からも再利用される可能性があるため、props / emit のインターフェース互換性を維持すること。

### 完了条件・確認観点
- `cd frontend && npm run build` がエラーなく通ること。
- 375px / 390px / 1280px（430px シェル）で、カード一覧・フィルターボトムシート・空状態のレイアウト崩れがないこと。
- 1 カードあたりの情報量が 3 行＋LCIQ バッジ 1 個に収まり、余白にゆとりがあること。
- 完了後、変更ファイル・実装したデザイン基準のポイント・目視確認してほしい箇所を簡潔に報告すること。
```

---

### Phase 2：主要画面への横展開（3 サブタスクに分割）

> **狙い**：Phase 1（`/search`）で確定したトーン・余白・カード基準を、主要画面へ 1 画面ずつ横展開します。**2-A → 2-B → 2-C の順に 1 つずつ**実行してください。

#### Phase 2-A：お相手プロフィール詳細（`/users/:uid`：`UserProfileDetail.vue` + `ProfileCard.vue`）

```text
まず `docs/UI_GUIDE.md` と、Phase 1 で基準確定した `frontend/src/views/Search.vue`・`frontend/src/components/UserCard.vue` を確認し、トーン・余白・タイポグラフィを完全に揃えてください。

今回のタスクは **Phase 2-A（お相手プロフィール詳細画面の刷新：`/users/:uid`）** です。

### 対象ファイル
- `frontend/src/views/UserProfileDetail.vue`
- `frontend/src/components/ProfileCard.vue`
- `frontend/src/styles/pages/_profile-detail.scss`

### 実装要件
1. **写真ギャラリー＆ヘッダー（`ProfileCard.vue` / `UserProfileDetail.vue`）**
   - 戻るボタン・その他メニュー（ブロック/通報等があれば）は 44×44px のタップ領域を確保し、Safe Area 上部余白を考慮すること。
   - 4:5 縦長写真＋複数枚サムネイル切替の良さを活かしつつ、下部グラデーションと名前・年齢・居住地・本人確認バッジの視認性を洗練すること（過度な暗幕や派手な装飾は禁止）。
2. **プロフィール情報の脱テーブル・脱ポータル化**
   - 枠線だらけのテーブル表現を避け、セクション見出し＋すっきりしたキー・バリューリスト（薄い区切り線または余白ベース）で「自己紹介」「基本情報」「結婚観・価値観」等を読みやすく整理すること。
   - 長文の自己紹介は適切な行間（`line-height: 1.65〜1.75`）と余白で誠実・丁寧に読めるようにすること。
3. **LCIQ 表示セクションの追加（現行データ基準＋拡張前提）**
   - 現在 `UserProfileDetail.vue` には LCIQ 表示がないため、`docs/UI_GUIDE.md` の LCIQ 表示ルールに沿った専用セクションを配置すること。
   - **重要（API 整合）**：現行 `PublicProfileSerializer` で返却されているフィールド（`lciq_score` 等）を確認し、存在するデータのみで誠実に表示すること。6 因子データや相性理由が API 未返却の場合は捏造せず、「数値サマリー＋1 行のわかりやすい説明（または相手未診断時の簡潔なフォールバック）」で整え、将来 6 因子水平バーを差し込めるクリーンな構造にすること。
   - スコア表現に信号機カラー（赤/緑）は使わないこと。
4. **下部アクションバー（いいね・メッセージ等）**
   - 画面下部に迷わず押せる CTA（高さ 48〜52px、`env(safe-area-inset-bottom)` 対応、PC 時は 430px シェル幅内に収める）を配置し、コンテンツ末尾が隠れない下部余白を確保すること。
   - 既存の本人確認未完了時の制限挙動やエラーハンドリングは維持すること。

### 厳守事項・変更禁止範囲
- `ProfileCard.vue` は `/mypage` 等でも利用されているため、既存 props 互換を保ちマイページ表示を壊さないこと。
- HEX 色直書き禁止（`_tokens.scss` 参照）、アイコンは `@tabler/icons-vue` 統一、Tailwind 追加禁止。
- バックエンド API・ルーティング・ブロック/いいね送信の業務ロジックは変更しないこと。

### 完了条件・確認観点
- `cd frontend && npm run build` が成功すること。
- 375px / 390px / 1280px（430px シェル）で写真ギャラリー・プロフィール項目・LCIQ セクション・下部 CTA の重なりやはみ出しがないこと。
- 完了後、変更ファイル・API で確認した LCIQ フィールド状況・今後の拡張メモを簡潔に報告すること。
```

#### Phase 2-B：マイページ（`/mypage`：`MyPage.vue` + `ProfileChecklist.vue` + `UserCardMini.vue`）

```text
まず `docs/UI_GUIDE.md` と、Phase 1〜2-A で確定した画面基準（`Search.vue` / `UserProfileDetail.vue`）を確認してください。

今回のタスクは **Phase 2-B（マイページの刷新：`/mypage`）** です。
マイページは「現在の状態確認」と「次にやる 1 アクション（プロフィール充実・本人確認・LCIQ 診断）」が静かに伝わる、整理されたホーム画面に仕上げてください。

### 対象ファイル
- `frontend/src/views/MyPage.vue`
- `frontend/src/components/ProfileChecklist.vue`
- `frontend/src/components/UserCardMini.vue`
- `frontend/src/styles/pages/_mypage.scss`

### 実装要件
1. **残存 Tailwind クラス等のクリーンアップ**
   - `MyPage.vue` 内に残っている未導入 Tailwind クラス名やハードコード色を洗い出し、すべて `_tokens.scss`＋SCSS クラスまたは既存の Bootstrap ユーティリティに置き換えること。
2. **進捗チェックリスト（`ProfileChecklist.vue`）の洗練**
   - `docs/UI_GUIDE.md` の進捗バー方針に合わせ、「あと N ステップで〜」がひと目で伝わるコンパクトで圧迫感のないカードに整理すること。
   - 進捗バー（高さ 6〜8px、丸角）＋**次にやる 1 アクションの明確な CTA** を際立たせ、100% 完了時は邪魔にならない表示（完了状態または折りたたみ）にすること。
   - 各項目の詳細モーダルは共通 `BottomSheet.vue` へ統一できる箇所があれば統一すること。
   - ※なお、`me.id_doc_verified` とバックエンド `is_verified` の判定整合については Phase 3-A で本対応するため、今回は現状フィールド確認メモのみ報告に残すこと（ここで勝手に破壊的変更をしないこと）。
3. **ステータス＆LCIQ メトリクス整理**
   - 上部メトリクス（いいね数・LCIQ スコア等）を広告バナー調にせず、余白とタイポグラフィ（`tabular-nums`）で端正なカードに整えること。
   - LCIQ 再診断／初回診断への導線は、押し付けがましくなく分かりやすい 1 行アクションに整理すること。
4. **「AI 仲人あおいさんのおすすめ」＆ `UserCardMini.vue`**
   - `UserCardMini.vue` のアバター・LCIQ ピルバッジ・本人確認バッジのバランスを Phase 1 の `UserCard.vue` と統一すること。
   - `compat_score`（%バッジ）と `compat_reasons`（最大 3 件）は情報過多にならないよう、控えめなソフト背景（`--brand-primary-soft` や `#EAF2F4` 系トークン）と清潔な余白で整理すること。
5. **設定・導線メニュー**
   - プロフィール編集・プラン確認・各種履歴へのリンク行は最低高さ 48px（タップ領域 44px 以上）、アイコンは `@tabler/icons-vue` で統一すること。

### 厳守事項・変更禁止範囲
- `UserCardMini.vue` はいいね一覧等でも再利用されるため props 互換を維持すること。
- HEX 色直書き禁止、Tailwind 追加禁止、広告・バナー乱立風の表現禁止。
- バックエンド API・認証/ストアロジックは変更しないこと。

### 完了条件・確認観点
- `cd frontend && npm run build` が成功すること。
- `MyPage.vue` から未導入 Tailwind クラス残骸が解消されていること。
- 375px / 390px / 1280px（430px シェル）で横スクロールや崩れがなく、最下部が `FooterNav` に被らないこと。
- 完了後、変更ファイル・削除した Tailwind 残骸・`ProfileChecklist.vue` の `id_doc_verified` 確認メモを簡潔に報告すること。
```

#### Phase 2-C：トーク・マッチング・いいね系一覧（`/chats`・`/chats/:uid`・`/matches` 等）

```text
まず `docs/UI_GUIDE.md` と、Phase 1〜2-B で刷新済みの画面スタイルを確認してください。

今回のタスクは **Phase 2-C（交流系画面の横展開：`/chats`・`/chats/:uid`・`/matches` および関連ミニ一覧）** です。
Pairs / Omiai / LINE に慣れた 20代後半〜30代ユーザーが迷わず安心してやり取りできる、クリーンで落ち着いたチャット＆一覧 UI に統一してください。

### 対象ファイル
- チャット系:
  - `frontend/src/views/Chats.vue`
  - `frontend/src/views/ChatRoom.vue`
  - `frontend/src/styles/pages/_chat.scss`
- マッチ・いいね・足あと一覧系:
  - `frontend/src/views/Matches.vue`
  - `frontend/src/views/LikesReceived.vue`
  - `frontend/src/views/LikesSent.vue`
  - `frontend/src/views/Footprints.vue`
  - `frontend/src/styles/pages/_mini-list.scss`

### 実装要件
1. **トーク一覧（`Chats.vue`）**
   - 1 行あたりアバター＋ニックネーム＋最新メッセージ 1 行省略＋時刻（`tabular-nums`）＋未読バッジ（最大 `99+`）の清潔なリスト設計に統一すること。
   - 行の高さはタップしやすく（最低 64〜72px）、濃い枠線ではなく繊細なセパレータと余白で構成すること。
   - 未マッチ／メッセージ 0 件時の空状態に `/search` への穏やかな導線を用意すること。
2. **チャットルーム（`ChatRoom.vue`）**
   - 上部ヘッダー（戻るボタン 44×44px・相手名・詳細への導線、`env(safe-area-inset-top)` 対応）をシンプルに整理すること。
   - メッセージ吹き出しは自分の発言を Primary 系トーン（可読性・コントラスト AA 以上）、相手の発言を白／ソフトニュートラル背景にし、読みやすい角丸・最大幅（約 78〜80%）・日付区切りピルで整えること。
   - **入力バー（重要・WebView 対応）**：`textarea` / `input` は必ず **`font-size: 16px` 以上**（iOS 自動ズーム防止）、送信ボタンは 44×44px 以上、下部 `env(safe-area-inset-bottom)` を確保し、PC 時も 430px シェル幅内に収めること。Phase 0 で `MainLayout.vue` に追加した入力集中ルート（`chat-room`）での `FooterNav` 非表示制御が正しく機能し、入力バーと競合しないことを確認すること。
   - 本人確認未完了時の制限表示（`IDENTITY_REQUIRED` 等）は、攻撃的・拒絶的な赤アラートにせず、「本人確認を完了するとメッセージを送れます」という誠実なベネフィット案内＋遷移 CTA に整えること。
3. **マッチ・いいね・足あと一覧（`Matches.vue` / `LikesReceived.vue` / `LikesSent.vue` / `Footprints.vue`）**
   - タブ・見出し・空状態・カード余白を Phase 1 の `Search.vue`・`UserCard.vue`・`UserCardMini.vue` の基準に完全に揃えること。
   - 枠線だらけのテーブル風リストがあれば、クリーンなカードまたはセパレータ付きモバイルリストへ統一すること。

### 厳守事項・変更禁止範囲
- メッセージ送受信 API・ポーリング/未読カウント更新（`useUnread.js`）・マッチング判定ロジックは変更しないこと。
- HEX 色直書き禁止（`_tokens.scss` 参照）、アイコンは `@tabler/icons-vue` 統一、Tailwind 追加禁止。

### 完了条件・確認観点
- `cd frontend && npm run build` が成功すること。
- `ChatRoom.vue` の入力欄が 16px 以上で、375px 幅でも送信ボタンと潰れ合わないこと。
- 全対象画面で 375px / 390px / 1280px（430px シェル）の崩れがないこと。
- 完了後、変更ファイル一覧と画面ごとの改善点・未読/制限表示の確認結果を簡潔に報告すること。
```

---

### Phase 3：段階的機能解放＆LCIQ 導線の仕上げ（2 サブタスクに分割）

> **狙い**：EXMATCH の事業上もっとも重要な「ライト登録→段階的アンロック体験」「ぼかし写真＋ボトムシート誘導」「本人確認判定の整合」「離脱しないオンボーディング／プロフィール編集」を仕上げます。

#### Phase 3-A：ブラー写真＋アンロックボトムシート＆`is_verified` 整合・LCIQ 導線

```text
まず `docs/UI_GUIDE.md` の「段階的アンロック（Progressive Unlock）」「ぼかし写真」「LCIQ 表示ルール」の章を再確認してください。

今回のタスクは **Phase 3-A（段階的機能解放 UI・ブラー写真・アンロックボトムシート・`is_verified` 整合確認）** です。

### 対象ファイル
- 新規作成（必要に応じて）:
  - `frontend/src/components/UnlockSheet.vue`（Phase 0 の `BottomSheet.vue` をラップした汎用アンロック案内シート）
  - `frontend/src/utils/unlockStage.js`（`unlockStage` / `capabilities` を判定する共通ヘルパー）
- 更新対象:
  - `frontend/src/components/ProfileChecklist.vue`
  - `frontend/src/components/UserCard.vue`
  - `frontend/src/components/UserCardMini.vue`
  - `frontend/src/components/ProfileCard.vue`
  - `frontend/src/views/UserProfileDetail.vue`
  - `frontend/src/styles/pages/_auth.scss`（旧 `.id-unverified` 残骸の整理）

### 実装要件
1. **`capabilities` / `unlockStage` による判定一元化と `is_verified` 整合確認**
   - まずバックエンドの `/api/me/`（`core/api_serializers.py` の `ProfileSerializer`）および `/api/verifications/`（フロント `listVerifications()`）、`frontend/src/stores/useUser.js`、`ProfileChecklist.vue` を確認すること。現行 `/api/me/` は `is_verified` を未返却（旧 `id_doc_verified` のみ）である一方、バックエンド権限判定（`core/utils.py`）は `VerificationSubmission` の `identify` 承認ベースの `is_verified` を正としている。
   - そのためフロント単体改修では、`listVerifications()`（`/api/verifications/`）の `doc_type === 'identify'` の `status`（`approved` / `pending` / `rejected`）を正規参照する判定ロジックを `frontend/src/utils/unlockStage.js` に集約し、`ProfileChecklist.vue` の `me.id_doc_verified` 依存を解消すること（画面ごとのハードコード分岐を禁止）。あわせて、バックエンド次ステップ提案として `ProfileSerializer` への `is_verified` フィールド追加を完了報告に明記すること。
2. **ぼかし写真（Blurred Photos）コンポーネント表現の統一**
   - 既存の未接続 CSS（`_auth.scss` の `.id-unverified` や `UserCard.vue` 内の `.lciq-blur`）を整理し、`_tokens.scss` の `--photo-blur`（`14px`）を使った共通仕様（`filter: blur(var(--photo-blur)); transform: scale(1.1);` ＋親 `overflow: hidden`）に統一すること。
   - **重要（セキュリティ前提の明記）**：CSS ブラー単独は DevTools で解除可能であるため、未解放ユーザーに対して本当に写真を保護するにはサーバー側での事前ブラー／低解像度画像配信が必要であることをコード内コメントおよび完了報告に明記すること。フロント側ではフラグが未解放のときブラー表示＋下部グラデーション＋小さなロックピル（鍵アイコン＋1 行短文）を表示する構造にすること（全面暗幕は禁止）。
3. **プル型のアンロックボトムシート（`UnlockSheet.vue`）**
   - ロック状態の項目・ぼかし写真・制限中アクションは単純な `disabled` グレーアウトにせず、鍵アイコン付きでタップ時に `UnlockSheet.vue` を開くこと。
   - 文言は制限調（「見られません」）ではなくベネフィット調（「本人確認を完了すると、鮮明な写真とメッセージが解放されます」等）に統一すること。
   - 画面遷移ごとの強制ポップアップ連発は禁止（原則プル型。やむを得ずプッシュ案内を出す場合もセッション 1 回＋「あとで」ボタン＋クールダウン対応）。
4. **LCIQ 未診断・診断促進導線の仕上げ**
   - 自分が LCIQ 未診断のときは、一覧カードでは控えめな `相性を診断` ゴーストバッジ、詳細画面では控えめなサンプル／案内＋「LCIQ 診断で相性を見る」CTA に統一し、テスト採点・合否のような印象を与えないこと。

### 厳守事項・変更禁止範囲
- バックエンドの認証必須仕様（`IsAuthenticated`）や権限チェックをフロント側だけで回避・改変しないこと。バックエンド側の API 拡張が必要な項目（例：事前ブラー画像 URL や未ログイン閲覧解放）は、完了報告に「バックエンド次ステップ提案」として箇条書きでまとめること。
- HEX 色直書き禁止、アイコンは `@tabler/icons-vue` 統一、Tailwind 追加禁止。

### 完了条件・確認観点
- `cd frontend && npm run build` が成功すること。
- `ProfileChecklist.vue` の本人確認完了判定とバックエンド `is_verified` の整合状況が検証・修正（または不足フィールド明記）されていること。
- 解放済みユーザー・未解放ユーザー（本人確認前・LCIQ 未診断）それぞれの表示が破綻せず、押し付け感がないこと。
- 完了後、変更ファイル・`is_verified` 確認結果・バックエンド側で今後対応すべき事項（事前ブラー配信等）を簡潔に報告すること。
```

#### Phase 3-B：オンボーディング＆プロフィール編集・本人確認フォーム（`Onboarding.vue` / `ProfileEdit.vue`）

```text
まず `docs/UI_GUIDE.md` の「フォーム操作性（Form Ergonomics）」「タップターゲット」「ボトムナビ表示制御」の章を確認してください。

今回のタスクは **Phase 3-B（オンボーディング＆プロフィール編集・本人確認提出フォームの仕上げ）** です。
登録直後の離脱を防ぎ、iOS / Android WebView でもストレスなく入力・書類提出ができる清潔なフォーム体験に仕上げてください。

### 対象ファイル
- オンボーディング系:
  - `frontend/src/views/Onboarding.vue`
  - `frontend/src/views/RequiredQuestions.vue`
  - `frontend/src/styles/pages/_onboarding.scss`
- プロフィール編集・写真・書類提出系:
  - `frontend/src/views/ProfileEdit.vue`
  - `frontend/src/components/ImageCropModal.vue`
  - `frontend/src/styles/pages/_profile-edit.scss`
  - `frontend/src/styles/pages/_edit.scss`（参照されている場合のみ）
  - `frontend/src/styles/pages/_form.scss`

### 実装要件
1. **オンボーディング（`Onboarding.vue` / `RequiredQuestions.vue`）のステップ体験改善**
   - 5 ステップ構成と「あとで入力」の既存フローを活かしつつ、ステップ進捗インジケータ（現在位置と残り歩数がすぐ分かる控えめなバー）と 1 画面 1 テーマの余白設計に整えること。
   - 「あとで入力」と「次へ」の主従関係を明確にし、安心感のある誠実なコピーに整えること。
   - PC 閲覧時も 430px 中央シェル内に自然に収まるモーダル／ページ表現にすること。
2. **プロフィール編集・写真 5 枚・証明書提出（`ProfileEdit.vue` / `ImageCropModal.vue`）**
   - 長大な 1 枚フォームの圧迫感を減らすため、セクション分け（写真・基本プロフィール・自己紹介・本人確認書類）を明確にし、清潔なグループカード＋余白で構成すること。
   - **WebView フォーム操作性の厳守**：
     - すべての `input` / `textarea` / `select` を **`font-size: 16px` 以上**（iOS 自動ズーム防止）にすること。
     - 適切な `inputmode` / `autocomplete` / `enterkeyhint` を付与すること。
     - 証明書アップロードは `<input type="file" accept="image/*">` を基本とし、`capture` 属性でカメラを強制しないこと（ライブラリ選択ニーズ・WebView 差対策）。
     - 4 種証明書（`identify` / `single` / `income` / `graduate`）のステータス（未提出・審査中・承認済み・差し戻し）を落ち着いたステータスバッジで分かりやすく表示すること。
     - フォーム入力画面では主 CTA をソフトウェアキーボードと衝突しない位置（原則フロー末尾、または競合しない配置）にし、`FooterNav` と重複させないこと。
   - `ImageCropModal.vue` の操作ボタンも 44×44px 以上・Safe Area 対応・`@tabler/icons-vue` 統一にすること。

### 厳守事項・変更禁止範囲
- プロフィール保存 API・Cloudinary 写真アップロード／クロップ処理・証明書提出 API のペイロード仕様やバリデーションロジックは壊さないこと。
- `router.js` のガード仕様は勝手に変更しないこと。
- HEX 色直書き禁止（`_tokens.scss` 参照）、アイコンは `@tabler/icons-vue` 統一、Tailwind 追加禁止。

### 完了条件・確認観点
- `cd frontend && npm run build` が成功すること。
- すべてのフォーム入力要素が 16px 以上・ボタン類が 44px 以上になっていること。
- 375px / 390px / 1280px（430px シェル）で入力・写真追加・書類提出 UI に崩れや見切れがないこと。
- 完了後、変更ファイル一覧とフォーム操作性（16px・`capture` 未使用・ステータス表示）の確認結果を簡潔に報告すること。
```

---

## 3. 仕上げの「Codex セルフ UI 監査プロンプト」

> **使い方**：Phase 3 まで一通り完了したあと（または各 Phase の区切り）に、このプロンプトをそのまま Codex に渡してください。**最初は「監査レポートの作成のみ（ファイル編集なし）」で走らせ、指摘内容を確認してから必要な項目だけ修正を依頼する**のが安全です。

```text
`docs/UI_GUIDE.md` を厳格な審査基準として、`frontend/src/` 全体の **セルフ UI 監査** を実施してください。

【重要】このターンでは **ファイル編集を行わず、監査レポートの出力のみ** を行ってください。推測で書かず、実際のコード検索・ファイル確認に基づいて、該当ファイルパスと行番号を明記してください。

### 監査チェック項目（全 10 観点）
1. **NG 表現チェック**
   - 昔ながらのポータル風テーブルレイアウト・濃い外枠ボーダー乱用
   - 広告・バナー乱立や過剰なキャンペーン装飾
   - 派手なグラデーション・ネオン調・過剰アニメーション・奇抜なギミック
2. **ハードコード色・トークン逸脱チェック**
   - `frontend/src/styles/global/_tokens.scss` 以外への HEX（`#xxx` / `#xxxxxx`）・`rgb()`・`rgba()`・Bootstrap 素色（`#0d6efd` 等）の直書き残存
   - 信号機カラー（赤/緑）を LCIQ スコア高低に使っている箇所の有無
3. **Tailwind CSS 残骸・不要ライブラリチェック**
   - 未導入の Tailwind ユーティリティクラス残存（例：`MyPage.vue` 等）
   - 未使用の旧 CSS（`src/style.css` 等）や不要な重複スタイルの有無
4. **アイコン統一チェック**
   - `@tabler/icons-vue` 以外のアイコン（Material Symbols / FontAwesome / 独自インライン SVG の乱立）が残っていないか
5. **タップ領域 44px ルールチェック**
   - 戻る・閉じる×・アイコンボタン・タブ・リスト行・チップで 44×44px 未満になり得る箇所、隣接要素間隔 8px 未満の箇所
6. **フォーム操作性（16px ルール＆ WebView 対応）チェック**
   - `input` / `textarea` / `select` で `font-size < 16px` になる箇所（iOS 自動ズームの原因）
   - ファイルアップロードに `capture` 属性が強制されていないか
7. **モバイルシェル（430px）＆ Safe Area・Viewport チェック**
   - `100vh` の残存（`100dvh` / `100svh` 未対応）
   - 固定ヘッダー・`FooterNav`・固定 CTA・ボトムシートでの `env(safe-area-inset-top/bottom)` 漏れ
   - PC 幅（1280px 等）で 430px 中央シェルからはみ出す `position: fixed; width: 100%;` 等の記述
8. **余白・タイポグラフィ・カード情報密度チェック**
   - 一覧カード（`UserCard.vue` / `UserCardMini.vue`）が「テキスト 3 行＋LCIQ バッジ 1 個」を超えて肥大化していないか
   - 数値（スコア・年齢・件数・時刻）の `font-variant-numeric: tabular-nums` 漏れ
   - `FooterNav` や固定バーにコンテンツ最下部が隠れる箇所がないか
9. **段階的アンロック＆ `is_verified` 整合チェック**
   - ロック状態が単純な `disabled` グレーアウトで放置されていないか
   - 遷移ごとの押し付けポップアップになっていないか
   - `ProfileChecklist.vue` 等に旧フィールド `id_doc_verified` 依存が残っていないか
10. **ビルド健全性チェック**
    - `cd frontend && npm run build` の実行結果（エラー・Sass deprecation 警告等）

### 出力フォーマット
以下の形式で報告してください：
1. **総合判定サマリー**（合格項目数 / 要修正 High・Med・Low 件数）
2. **指摘一覧テーブル**（columns: `重要度(High/Med/Low)` / `観点` / `ファイル:行番号` / `現状の問題` / `推奨修正案`）
3. **一括修正提案**：次のターンで修正すべき優先順トップ 5（私が承認したらそのまま修正に入れる単位に整理）
```

> **監査レポート確認後の修正依頼ワンライナー**：  
> 「上記監査レポートの **High 全件と Med のうち #◯〜#◯** を修正してください。修正後に `cd frontend && npm run build` を再実行し、修正内容とビルド結果を報告してください。」

---

## 4. 参考スクショ集めミニガイド（20代後半〜30代真剣婚活 × ベーシック清潔感向け）

EXMATCH の方向性（**Pairs / Omiai 水準の清潔感・誠実さ・ベーシックで長く使える UI**）に合う参考スクショを、迷わず短時間で集めるためのガイドです。

### 4-1. 最初に集めるべき「最小 5 枚セット」
大量に集める必要はありません。まず Phase 1〜2 の基準づくりに効く **5 画面** だけ揃えれば十分です。

| # | 集める画面 | EXMATCH での対応画面 | 注目すべきポイント |
|---|---|---|---|
| 1 | **お相手検索一覧（カードグリッド／フィード）** | `/search`（Phase 1） | 写真比率、カード角丸、余白、1 カード内の文字行数・バッジ数 |
| 2 | **検索フィルター（ボトムシート）** | `/search` フィルター（Phase 1） | シート角丸・ハンドル、選択チップの密度、下部固定 CTA の処理 |
| 3 | **プロフィール詳細画面** | `/users/:uid`（Phase 2-A） | 写真と基本情報の繋ぎ方、脱テーブルの項目リスト、下部 CTA の安定感 |
| 4 | **マイページ／プロフィール充実導線** | `/mypage`（Phase 2-B） | 進捗バーの圧迫感のなさ、設定メニュー行の高さと区切り方 |
| 5 | **トーク一覧 or チャットルーム** | `/chats`・`/chats/:uid`（Phase 2-C） | 吹き出しの配色コントラスト、入力バーの余白、未読バッジの視認性 |

### 4-2. 参考元ごとの「見る場所」と「真似しない場所」

| 参考元 | 強み・見るべき画面 | 真似したいポイント | 真似しないポイント（EXMATCH との違い） |
|---|---|---|---|
| **Pairs（ペアーズ）** | 検索一覧、フィルターシート、プロフィール詳細、本人確認案内 | 白基調の圧倒的な清潔感、顔写真を引き立てる余白、誠実な本人確認ステップ、迷わないボトムナビ | キャンペーンバナー・課金ポップアップの頻度、機能数が多いゆえの細かなタブ増加 |
| **Omiai（オミアイ）** | 検索カード、プロフィール詳細、本人確認・安心安全訴求 | 20代後半〜30代真剣婚活に合う落ち着いたトーン、過剰にポップすぎない文字サイズと配色、誠実な信頼感 | 旧来の情報項目が詰まりがちな箇所（EXMATCH では余白優先で整理） |
| **with（ウィズ）** | 相性・診断結果の見せ方、プロフィール内の価値観・診断カード、オンボーディング | **LCIQ の見せ方の最良参考**。「テスト採点」に見せずポジティブな共通点・会話のきっかけとして提示する見せ方 | 診断バナーの主張が強すぎる配置（カード一覧ではバッジ 1 個に抑える） |
| **Mobbin**（`mobbin.com`） | iOS アプリ横断検索（カテゴリ：`Dating` / `Social`、パターン：`Bottom Sheet` / `Onboarding` / `Empty State` / `Profile`） | ネイティブ iOS アプリ水準の 44px タップ領域・Safe Area・ボトムシート・空状態（Empty State）の洗練された型 | 欧米スワイプ系（Tinder 型）のカジュアル・ナイトライフ調の黒背景・派手グラデ |
| **LINE Design System**（`designsystem.line.me`） | トーク一覧・チャット UI・フォーム・タイポグラフィ・ボトムシート規約 | 日本語 UI の文字サイズ・行間・余白ルール、日本ユーザーが直感的に迷わないリスト行・チャット入力欄・モーダル設計 | LINE 固有のグリーン配色（EXMATCH の `#004C71` / `#F07884` / `#F6AB00` / `#EAF2F4` を維持） |

### 4-3. スクショを集めて Codex に渡すときのコツ
1. **スマホ縦画面（375〜430px 相当）で撮る**：PC 画面のスクショは情報密度の感覚がズレるため、必ずモバイル実機またはモバイル表示で揃えます。
2. **1 回の依頼に添付するのは 1〜2 枚まで**：同じ画面でも別アプリのスクショを 4〜5 枚混ぜると Codex の方向性がブレます。「レイアウト基準 1 枚（＋必要ならボトムシート 1 枚）」がベストです。
3. **ファイル名を分かりやすくしておく**：例 `ref-01-search-pairs.png` / `ref-02-filter-sheet-mobbin.png` / `ref-03-lciq-detail-with.png` のように整理すると、あとで見返しやすいです。
4. **必ず「真似したい 3 点＋変える点」を添える**：本ドキュメント「1. 進め方の基本ルール（ルール 4）」のテンプレートを埋めて渡すことで、**EXMATCH のブランドカラーと清潔感を保ったまま、洗練された余白・操作感だけを取り込めます**。
