# EXMATCH UIデザインガイドライン（Codex実装基準書）

最終更新: 2026-12-05  
対象プロダクト: EXMATCH（J-MZ!! / EXMarry エコシステム 真剣婚活マッチングアプリ）  
併用ドキュメント: [RENEWAL_OVERVIEW.md](./RENEWAL_OVERVIEW.md)（社長確認用 刷新サマリー）／ [CODEX_UI_PROMPTS.md](./CODEX_UI_PROMPTS.md)（フェーズ別 Codex 依頼プロンプト集・参考スクショ活用ガイド）

---

## 1. このガイドの目的と技術前提

本書は、**EXMATCH のフロントエンド UI を一貫した品質でモダンに洗練させるための実装基準書**です。  
開発者および Codex が画面・コンポーネントを新規作成・改修する際は、本書を唯一の視覚・操作ルール（Single Source of Truth）として参照してください。

### 1.1 併用ルール（`CODEX_UI_PROMPTS.md` との関係）
- **本書（`docs/UI_GUIDE.md`）**: 色・余白・文字・レイアウト・コンポーネント・NG表現・段階的解放・LCIQ表示の「不変ルール」を定義する。
- **[docs/CODEX_UI_PROMPTS.md](./CODEX_UI_PROMPTS.md)**: 本書のルールに基づき、Phase 0〜Phase 3 を1タスク・1画面ずつ安全に進めるための「実行用プロンプト集」を提供する。

### 1.2 維持する技術スタック（厳守）
現行アーキテクチャをそのまま活かして UI を刷新します。フレームワークの入れ替えは行いません。

| 項目 | 採用技術 | 運用ルール |
|---|---|---|
| フレームワーク | Vue 3.5（`<script setup>`）/ Vue Router 4.5 / Pinia 3.0 | 既存ストア・API連携を破壊せず UI 層を整理 |
| ビルド / PWA | Vite 7.1 / `vite-plugin-pwa` | モバイル Web および将来の iOS/Android WebView ラッパー両対応 |
| CSS基盤 | **Bootstrap 5.3.7 + Dart Sass (`sass`)** | SCSS 分割構成（`frontend/src/styles/`）を整理して継続利用 |
| **Tailwind CSS** | **未使用（導入禁止）** | Tailwind ユーティリティクラスを書かない。`MyPage.vue` 等の残骸クラスは改修時に撤去する |
| アイコン | **`@tabler/icons-vue` に完全統一** | Material Symbols Outlined / Font Awesome 5 の残存定義は段階廃止 |
| 画像・カルーセル | `@splidejs/vue-splide`, `vue-advanced-cropper`, `Avatar.vue` | 既存コンポーネントの見た目をトークン準拠へ刷新 |

> **禁止事項**: 未使用テンプレート残骸（`frontend/src/style.css`、`SearchSidebar.vue` 等）への新規依存や、Bootstrap と競合する CSS フレームワークの追加は禁止します。

---

## 2. デザインコンセプト・トーン＆マナー

### 2.1 ターゲットとポジショニング
- **ターゲット**: 20代後半〜30代を中心とする真剣な婚活ユーザー
- **目指す印象**: **清潔感・信頼感・誠実さ**（Pairs / Omiai のような王道・安心感のあるベースライン）
- **ブランド方針**: **「既存 EXMATCH / EXMarry のブランドらしさを踏襲しつつ、モダンに洗練させる」**
  - 既存の信頼感あるネイビー（`#004C71`）、温かみのあるコーラルピンク（`#F07884`）、LCIQのアンバー（`#F6AB00`）、爽やかな淡ブルーグレー（`#EAF2F4`）を核として継承する。
  - ただし、彩度の使いすぎ・枠線過多・余白の不統一を解消し、「白と静かなニュートラル面の上に、写真と必要最小限の情報が整然と並ぶ」引き算の設計へ移行する。

### 2.2 5つのデザイン原則
1. **写真が主役、UIは黒子**: プロフィール写真が自然かつ誠実に引き立つよう、周囲の装飾・枠線・背景色を極力抑える。
2. **余白で整理する（線で囲まない）**: 情報を仕切るときは濃い枠線ではなく、一貫した余白（8px/12px/16px/24px）と控えめな背景差・極細ヘアラインでグルーピングする。
3. **1画面1主役アクション**: 各画面・各カードで最も重要な行動（いいね、詳細を見る、本人確認を提出 等）を1つに絞り、視線と指の迷いをなくす。
4. **モバイルアプリ品質の操作感**: PCでもWebページではなく「スマホアプリを使っている感覚」を維持し、ボトムナビ・ボトムシート・44pxタップ領域・自然なスクロールを徹底する。
5. **誠実で押し付けがましくない導線**: 未確認・未入力ユーザーに対して「制限・禁止」の圧をかけず、ベネフィット訴求とプル型（タップ時表示）の案内で自然に次のステップへ導く。

### 2.3 絶対NGルール（Codex厳守）
以下の表現・実装は、いかなる画面・コンポーネントでも**禁止**します。

| カテゴリ | 禁止事項（NG） | 正しい代替（OK） |
|---|---|---|
| 古いポータル感 | 濃い枠線（`1px solid #ccc` 等）の多用、プロフィール詳細の重い `<table>` 罫線グリッド、背景ドット柄（`@mixin dotBg`）、強い黒影（`@mixin shadow`） | 白カード＋余白設計、定義リスト風の整然としたキー/バリュー行＋極細区切り線（`--border-subtle`） |
| バナー・広告感 | 派手な告知バナーの乱立、ページ遷移ごとの強制ポップアップ、点滅・過剰な「NEW!/お得!」バッジ | マイページ最上部の静かな進捗カード、タップ時のみ開くボトムシート（プッシュ案内は1セッション最大1回＋閉じる可） |
| 派手な流行表現 | 強い多色グラデーション、グラスモーフィズム（過度な透過ぼかし）、ネオン発色、過剰なバウンス/ホバー演出 | タイムレスでベーシックなフラット＋微細エレベーション、写真下部のみ可読性確保の控えめ暗グラデーション |
| ハードコード色 | Vue SFC や SCSS 内への `#0d6efd`, `#111`, `#555`, `#f5f7f9`, `#edf4f7` 等の生カラー直書き | すべて `var(--...)` セマンティックトークンを使用 |
| アイコン混在 | Material Symbols（`@mixin gi`）、Font Awesome（`@mixin fa`）、絵文字アイコンのUI部品利用 | `@tabler/icons-vue`（線幅 `stroke-width="1.75"` 基調）へ統一 |
| レイアウト破綻 | PC全幅への引き伸ばし、横スクロール発生、`100vh` 単独指定、キーボードで隠れる固定ボタン | `max-width: 430px` 中央シェル、`100dvh` + `safe-area`、フロー末尾またはキーボード配慮CTA |

---

## 3. デザイントークン＆マルチブランド設計

### 3.1 EXMATCH カラー役割と配色比率
全体の配色比率は **ベース（白・淡ニュートラル）75〜80% ： テキスト・境界 15% ： ブランド・アクセント 5〜10%** を目安にします。

| 役割 | ベース色 | 具体的な使いどころ | 使用上の注意 |
|---|---|---|---|
| **Primary（信頼ネイビー）** | `#004C71` | 主要CTAボタン、アクティブタブ、見出し強調、選択中チップ、リンク | EXMATCH の軸。1画面内の主役アクションに使用 |
| **Accent（コーラルピンク）** | `#F07884`（文字/高コントラスト用 `#D95866` / 濃文字 `#B83B4B`） | 「いいね！」アクション、マッチング成立、好意・温かみの強調 | 汎用ボタンやエラー表示には使わない。白文字を載せる小さいボタンではコントラスト確保のため `--brand-accent-strong`（`#D95866`）またはソフト背景（`#FDF1F2`）＋濃文字（`#B83B4B`）を使い分ける |
| **LCIQ（アンバー）** | `#F6AB00`（文字用 `#8F5E00` / ソフト面 `#FFF7E0`） | LCIQスコア・相性バッジ・LCIQ診断導線専用 | **LCIQ以外の警告・装飾に使わない**。白背景に `#F6AB00` 文字は視認性が低いため、テキストには必ず `--lciq-text`（`#8F5E00`）または `#FFF7E0` 背景＋濃文字を使う |
| **Surface Tint（淡ブルーグレー）** | `#EAF2F4` | 選択中タブ背景、情報ボックス、本人確認済みハイライト、検索条件チップ背景 | 広範囲の全面塗りではなく、控えめな面アクセントに限定 |
| **Canvas / Surface** | Canvas `#F5F7F9` / Surface `#FFFFFF` / PC背景 `#EAECEF` | 画面背景、カード面、PC表示時の外側背景 | カードは原則 `#FFFFFF`。背景 `#F5F7F9` との繊細な明度差で立体感を出す |

### 3.2 セマンティックトークン定義（`frontend/src/styles/global/_tokens.scss`）
Phase 0 で `frontend/src/styles/global/_tokens.scss` を新設し、`frontend/src/styles/main.scss` の先頭（`@use "global/tokens";`）で読み込みます。  
将来の **TOKYOMOTION（40代以上ハイクラス向け）** や **女性版（`womens`）** への展開を見据え、`<html data-brand="exmatch">` の属性切替だけで HTML 構造を変えずリスキンできる設計にします。

```scss
// frontend/src/styles/global/_tokens.scss

:root,
[data-brand="exmatch"] {
  /* === Surface & Canvas === */
  --bg-backdrop: #eaecef;          // PC表示時の430pxシェル外側背景
  --bg-canvas: #f5f7f9;            // アプリ内の基本背景
  --bg-surface: #ffffff;           // カード・ボトムナビ・シート面
  --bg-elevated: #ffffff;          // 浮き上がるモーダル・ドロップダウン面
  --bg-subtle: #f1f4f7;            // フォーム入力欄・補助面
  --bg-tint: #eaf2f4;              // EXMATCH 淡ブルーグレー面（旧 $lb）
  --bg-overlay: rgba(15, 23, 42, 0.48); // シート・モーダル背景暗幕

  /* === Text === */
  --text-primary: #182230;         // 見出し・本文主テキスト（コントラスト比 > 14:1）
  --text-secondary: #4e5d70;       // 補助情報・サブタイトル（コントラスト比 > 6.5:1）
  --text-muted: #768496;           // 注釈・日時・プレースホルダ（コントラスト比 >= 4.5:1 を意識）
  --text-inverse: #ffffff;         // 濃色ボタン・写真暗グラデ上の文字

  /* === Brand & Accent（既存EXMATCH色を正として継承） === */
  --brand-primary: #004c71;        // 旧 $mc / $primary
  --brand-primary-hover: #003a57;
  --brand-primary-active: #002e45;
  --brand-primary-soft: #eaf2f4;   // 選択チップ・アクティブタブ面
  --brand-accent: #f07884;         // 旧 $pink（いいねアイコン・装飾・ソフト強調）
  --brand-accent-strong: #d95866;  // 白文字を載せる「いいね」CTA用（視認性強化）
  --brand-accent-soft: #fdf1f2;    // 淡ピンク背景
  --brand-accent-text: #b83b4b;    // 淡ピンク上の濃文字

  /* === LCIQ Dedicated === */
  --lciq-main: #f6ab00;            // 旧 $lciq（ゲージ・ドット・アイコン強調）
  --lciq-soft: #fff7e0;            // LCIQピル背景
  --lciq-border: #f3d58a;          // LCIQピル枠（控えめ）
  --lciq-text: #8f5e00;            // 白/淡黄面上でAAコントラストを満たす濃アンバー
  --lciq-bar-fill: var(--brand-primary); // 相性バーは誠実なネイビー基調（信号機色禁止）
  --lciq-bar-track: #e4eaf0;

  /* === Border === */
  --border-subtle: #edf1f5;        // リスト区切り線・カードの極細線
  --border-default: #dce3ea;       // 入力枠・チップ枠・セクション区切り
  --border-strong: #bcc7d3;        // フォーカス・選択強化枠

  /* === Semantic Status === */
  --status-success: #2f7d4c;       // 本人確認済み・完了（旧 $green を高コントラスト洗練）
  --status-success-soft: #edf7f0;
  --status-warning: #a16207;       // 審査中・注意
  --status-warning-soft: #fef9e7;
  --status-danger: #c43640;        // エラー・未読ドット・削除
  --status-danger-soft: #fdf0f1;

  /* === Typography === */
  --font-sans: -apple-system, BlinkMacSystemFont, "Hiragino Sans", "Hiragino Kaku Gothic ProN", "Noto Sans JP", "Yu Gothic", sans-serif;
  --font-display: var(--font-sans);

  --text-xs: 0.6875rem;   // 11px（ボトムナビラベル・極小注釈）
  --text-sm: 0.75rem;     // 12px（バッジ・補助メタ情報）
  --text-md: 0.875rem;    // 14px（本文標準・カードテキスト）
  --text-base: 1rem;      // 16px（入力欄必須・重要本文・セクション見出し小）
  --text-lg: 1.125rem;    // 18px（ページタイトル・カード主見出し）
  --text-xl: 1.25rem;     // 20px（画面主見出し・スコア強調）
  --text-2xl: 1.5rem;     // 24px（数値サマリー・完了見出し）

  /* === Spacing Scale（4pxベース） === */
  --space-1: 4px;
  --space-2: 8px;
  --space-3: 12px;
  --space-4: 16px;
  --space-5: 20px;
  --space-6: 24px;
  --space-8: 32px;
  --space-10: 40px;

  /* === Radius === */
  --radius-sm: 8px;       // 入力欄・小ボタン・サムネ
  --radius-md: 12px;      // 標準カード・アラート
  --radius-lg: 16px;      // 写真カード・大パネル
  --radius-sheet: 20px;   // ボトムシート上部角丸
  --radius-pill: 9999px;  // ピル型ボタン・バッジ・タグ

  /* === Elevation / Shadow（最小限・清潔感重視） === */
  --shadow-none: none;
  --shadow-card: 0 1px 3px rgba(15, 23, 42, 0.05), 0 4px 12px rgba(15, 23, 42, 0.04);
  --shadow-floating: 0 6px 20px rgba(15, 23, 42, 0.10);
  --shadow-sheet: 0 -8px 28px rgba(15, 23, 42, 0.14);

  /* === App Shell & Mobile Ergonomics === */
  --shell-max-w: 430px;
  --safe-top: env(safe-area-inset-top, 0px);
  --safe-bottom: env(safe-area-inset-bottom, 0px);
  --header-h: 52px;
  --bottom-nav-h: 58px;
  --tap-min: 44px;
  --cta-h: 48px;
  --photo-blur: 14px;

  /* === Motion === */
  --ease-standard: cubic-bezier(0.2, 0.8, 0.2, 1);
  --dur-fast: 150ms;
  --dur-base: 220ms;
  --dur-sheet: 280ms;

  /* === Bootstrap 5.3 連携ブリッジ === */
  --bs-primary: var(--brand-primary);
  --bs-primary-rgb: 0, 76, 113;
  --bs-body-bg: var(--bg-canvas);
  --bs-body-color: var(--text-primary);
  --bs-body-font-family: var(--font-sans);
  --bs-border-color: var(--border-default);
  --bs-link-color: var(--brand-primary);
  --bs-link-hover-color: var(--brand-primary-hover);
  --bs-secondary-color: var(--text-secondary);
  --bs-danger: var(--status-danger);
  --bs-success: var(--status-success);
  --bs-warning: var(--status-warning);
}
```

### 3.3 信頼リング専用トークン（Trust Ring）＆ マルチブランド土台
EXMATCH の差別化軸である「信頼ランク（`trust_tier`: `none` / `navy` / `coral` / `gold`）」は、アイコン周りのリング・ピル表現として `_tokens.scss` の専用トークンで一元管理します（直書きHEX禁止）。

| ランク | 意味 | 視覚方針 |
|---|---|---|
| `none` | ライト登録直後 | リング装飾なし（クリーンなニュートラル枠のみ） |
| `navy` | 基本プロフィール完了 | ブランドネイビー（`--brand-primary` 系）の端正なリング |
| `coral` | 基本プロフ ＋ LCIQ診断 ＋ 本人確認承認 | 温かみのあるコーラル（`--brand-accent` 系）のリング |
| `gold` | 上記すべて ＋ 独身証明書承認 | 品格あるゴールドリング＆「フル確認済」ピル（過度な発光・派手な装飾は禁止） |

> **マルチブランド方針メモ**: 将来展開（TOKYOMOTION / 女性版等）に備え、`[data-brand="..."]` によるセマンティックトークン切替土台のみ `_tokens.scss` に維持します。実証実装はいったん保留とし、現行フェーズでは EXMATCH 本体の品質・体験に集中します。

```scss
/* 将来展開：TOKYOMOTION（40代以上ハイクラス向け・静謐ラグジュアリー） */
[data-brand="tokyomotion"] {
  --bg-backdrop: #0b0d11;
  --bg-canvas: #12151b;
  --bg-surface: #1a1e26;
  --bg-elevated: #222732;
  --bg-subtle: #252b36;
  --bg-tint: rgba(201, 169, 110, 0.12);
  --text-primary: #f4f1ea;
  --text-secondary: #b9b4a8;
  --text-muted: #8a857b;
  --text-inverse: #12151b;
  --brand-primary: #c9a96e;
  --brand-primary-hover: #d8bc86;
  --brand-primary-soft: rgba(201, 169, 110, 0.14);
  --brand-accent: #c9a96e;
  --brand-accent-strong: #c9a96e;
  --border-subtle: #262b36;
  --border-default: #323846;
  --font-display: "Hiragino Mincho ProN", "Shippori Mincho", "YuMincho", serif;
  --radius-sm: 6px;
  --radius-md: 10px;
  --radius-lg: 12px;
  --shadow-card: 0 4px 16px rgba(0, 0, 0, 0.28);
  --bs-primary-rgb: 201, 169, 110;
}

/* 将来展開：女性版（柔らかな安心感・ウォームニュートラル） */
[data-brand="womens"] {
  --bg-canvas: #faf8f7;
  --bg-tint: #f8eff1;
  --brand-primary: #9c4a5b;
  --brand-primary-hover: #833c4b;
  --brand-primary-soft: #f9edf0;
  --brand-accent: #d97282;
  --brand-accent-strong: #c25668;
  --bs-primary-rgb: 156, 74, 91;
}
```

### 3.4 既存 SCSS 整理ルール（Phase 0 対象）
現行コードベースで確認されている以下の負債を Phase 0 で段階整理します。
- `frontend/src/styles/bootstrap.scss`: `$primary: #004C71`, `$pink: #f07884`, `$lciq: #F6AB00` は維持しつつ、実行時テーマは `_tokens.scss` の `--bs-*` で上書き可能にする。
- `frontend/src/styles/global/_global.scss`:
  - 重複定義されている `$green`（6行目 `#706C00` と 12行目 `#80b567`）を整理し、新規コードでは `$mc` / `$lb` 等の生SCSS変数ではなく CSS 変数 `var(--...)` を参照する。
  - `.container { max-width: 1024px !important; }` は **スマホ中央シェル（430px）と衝突するため撤去またはアプリシェル内で上書き** する。
  - `body section { margin-bottom: 40px; }` や `body a { color: $black; }` のような影響範囲の広すぎるグローバル要素指定は段階的に廃止し、コンポーネント単位で制御する。
  - `html { scrollbar-width: none; }` による全スクロールバー非表示はアクセシビリティおよびPCデバッグ性を損なうため、必要な横スクロール要素（チップ帯など）のユーティリティクラスに限定する。
  - `@import url("...Material+Symbols+Outlined")`, `@mixin gi`, `@mixin fa`, `@mixin dotBg`, `@mixin shadow` は非推奨（新規使用禁止、参照箇所撤去後に削除）。
  - 外部Webフォント（Typekit `lpz2crc.css`、`Patrick Hand`）はアプリ画面UIでは使わない（LPロゴ等で必要な場合のみ対象ページに限定）。
- `frontend/src/styles/global/_override.scss`: `#f5f7f9`, `#eef1f5`, `#555` 等のハードコードをすべて `var(--...)` に置換し、`.form-control` / `.form-select` に `font-size: 1rem`（16px）と `min-height: 44px` を標準適用する。
- `frontend/index.html` / `frontend/vite.config.js`: `<meta name="theme-color" content="#111111" />` および PWA マニフェストの `theme_color` を `#FFFFFF`（クリーンな白ベースUIと統一）へ変更し、`index.html` に `<html lang="ja" data-brand="exmatch">` を付与する。

---

## 4. タイポグラフィ・余白・角丸・影・アイコンの数値基準

### 4.1 タイポグラフィスケール
可読性と落ち着きを両立するため、日本語システムフォントを標準とし、サイズ展開を明確に制限します。

| 用途 | トークン | サイズ | Weight | Line-Height | 備考 |
|---|---|---|---|---|---|
| 数値サマリー・完了見出し | `--text-2xl` | `24px` (`1.5rem`) | `700` | `1.3` | 数値には `font-variant-numeric: tabular-nums;` |
| 画面タイトル（H1） | `--text-xl` | `20px` (`1.25rem`) | `700` | `1.35` | 1画面に1つ。左揃え基本 |
| セクション見出し / 名前 | `--text-lg` | `18px` (`1.125rem`) | `700` | `1.4` | プロフィール詳細の名前等 |
| 入力欄・重要本文・サブ見出し | `--text-base` | `16px` (`1rem`) | `400` / `600` | `1.5` | **`input` / `select` / `textarea` は16px必須** |
| 標準本文・カード内本文 | `--text-md` | `14px` (`0.875rem`) | `400` / `500` | `1.6` | 自己紹介・説明文・ボタン標準 |
| バッジ・メタ情報・ラベル | `--text-sm` | `12px` (`0.75rem`) | `500` / `600` | `1.4` | 年齢/居住地サブ情報、日付、フォームラベル |
| ボトムナビ・最小キャプション | `--text-xs` | `11px` (`0.6875rem`) | `500` / `600` | `1.2` | **10px未満の文字は原則禁止** |

- **文字組ルール**:
  - 長文（自己紹介・案内文）は `line-height: 1.65`、1段落4〜5行以内を目安に読みやすく配置する。
  - スコア・年齢・金額・件数・時刻は必ず `font-variant-numeric: tabular-nums;` を指定して桁ズレを防ぐ。
  - 既存の `@mixin fs(...)` による過剰な流体サイズ変動（`clamp` で30px超になる等）はアプリ画面では使用しない。

### 4.2 スペーシングスケール（4pxグリッド）
すべての余白は **4の倍数** に限定し、中途半端な値（`7px`, `13px`, `15px`, `18px` 等）を禁止します。

| 用途 | トークン | 数値 |
|---|---|---|
| アイコンとラベルの隙間・極小要素間 | `--space-1` | `4px` |
| チップ間・バッジ間・ラベルと入力欄の間 | `--space-2` | `8px` |
| リスト内要素間・コンパクトカード間 | `--space-3` | `12px` |
| **画面の左右余白（標準ガター）・カード内側パディング** | `--space-4` | `16px` |
| フォーム項目間・中程度の区切り | `--space-5` | `20px` |
| **セクション間の標準余白** | `--space-6` | `24px` |
| 大きなブロック間・ボトムの逃げ余白 | `--space-8` | `32px` |
| 画面最下部の安全余白（下部ナビとの分離） | `--space-10` | `40px` |

### 4.3 角丸・影の使い分け
- **角丸（Radius）**:
  - 入力欄・チェックボックス枠・小型タグ：`--radius-sm` (`8px`)
  - 標準カード・設定リストグループ・アラート：`--radius-md` (`12px`)
  - ユーザープロフィール写真カード・メインビジュアル：`--radius-lg` (`16px`)
  - ボトムシート上部左右：`--radius-sheet` (`20px 20px 0 0`)
  - ボタン（主/副CTA）・ピルバッジ・検索チップ：`--radius-pill` (`9999px`)
- **影（Shadow）と境界線**:
  - 基本カードは `background: var(--bg-surface); border: 1px solid var(--border-subtle); box-shadow: var(--shadow-card);` のごく控えめな表現に統一。
  - カードの中にさらに影付きカードを入れ子にする（二重カード）のは禁止。内側は `var(--bg-subtle)` のフラット面または極細区切り線で表現する。

### 4.4 アイコン統一ルール（`@tabler/icons-vue`）
- すべてのUIアイコンは **`@tabler/icons-vue`** を使用する。
- デフォルトの線幅は **`stroke-width="1.75"`**（選択・強調時は `2`、または対応する `Filled` アイコンを使用）。
- サイズ基準：
  - インライン・バッジ内：`14px` または `16px`
  - ボタン・リスト行：`18px` または `20px`
  - ボトムナビ・ヘッダーアクション：`22px` または `24px`
  - エンプティステート装飾：`40px`〜`48px`（色は `--text-muted`）
- 装飾目的のアイコンには必ず `aria-hidden="true"` を付け、アイコンのみのボタンには `aria-label` を必須付与する。

---

## 5. モバイルファースト・アプリシェル＆WebView対応

### 5.1 スマホ幅中央シェル（`max-width: 430px`）
EXMATCH は **完全モバイルファーストのアプリ型UI** です。PCブラウザで開いた場合も、中央にスマホ幅のアプリシェルを配置して操作体験とレイアウト品質を100%一致させます。

```scss
/* アプリシェルの基本構造（MainLayout.vue / _layout.scss） */
.app-backdrop {
  min-height: var(--app-h);
  background: var(--bg-backdrop);
  display: flex;
  justify-content: center;
}

.app-shell {
  position: relative;
  width: 100%;
  max-width: var(--shell-max-w); /* 430px */
  height: var(--app-h);
  background: var(--bg-canvas);
  display: flex;
  flex-direction: column;
  overflow: hidden;

  @media (min-width: 480px) {
    box-shadow: 0 0 0 1px var(--border-default), 0 12px 40px rgba(15, 23, 42, 0.08);
  }
}
```

- **固定要素のシェル幅拘束（重要）**:
  - `FooterNav`（`.app-footer-fixed`）、ボトムシート、フローティングCTA、トーストは、PC表示時に画面全幅へ広がらないよう **`width: 100%; max-width: var(--shell-max-w); left: 50%; transform: translateX(-50%);`**（または `.app-shell` 基準のレイアウト）で必ず `430px` 内に収める。
  - 公開LP（`/home`）のみ必要に応じてPC幅を許容する場合でも、ログイン後のアプリ領域（`/search`, `/users/:uid`, `/mypage`, `/chats`, `/matches`, `/profile/edit`, `/onboarding` 等）は例外なく `430px` シェルを適用する。

### 5.2 Viewport・Safe Area・WebView ベースライン
将来の iOS / Android WebView（Capacitor 等）アプリ化を見据え、以下を厳守します。

1. **Viewport メタタグ**: `frontend/index.html` の `<meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover">` を維持する。
2. **`--app-h` のフォールバック順序修正**: 現行 `_layout.scss` は `100svh` が `100dvh` の後に書かれており `100dvh` が無効化されているため、以下の順序へ修正する。
   ```scss
   :root { --app-h: 100vh; }
   @supports (height: 100svh) { :root { --app-h: 100svh; } }
   @supports (height: 100dvh) { :root { --app-h: 100dvh; } }
   ```
3. **Safe Area の正しい適用**:
   - `#app { margin-top: env(safe-area-inset-top); }` は上部余白の背景色がズレる原因となるため廃止し、**スティッキーヘッダーの上部 `padding-top: var(--safe-top)`** および **ボトムナビ／ボトムシート／フッターCTAの下部 `padding-bottom: var(--safe-bottom)`** で吸収する。
4. **WebView ネイティブ感の確保**:
   - ルートスクロール領域に `overscroll-behavior-y: none;`（意図しないバウンス・プルリフレッシュ衝突を防止）。
   - タップ可能要素に `-webkit-tap-highlight-color: transparent;`。
   - ナビゲーション・ボタン・タブ・バッジに `user-select: none;`（長押し時のテキスト選択誤爆を防止）。

### 5.3 トップヘッダー＆ボトムナビゲーション
- **トップヘッダー（ページヘッダー）**:
  - 高さ `52px + var(--safe-top)`、背景 `var(--bg-surface)`、下端 `1px solid var(--border-subtle)`。
  - 左：戻るボタン（詳細・編集画面のみ、44×44px）またはページタイトル、中央/左：簡潔なタイトル、右：補助アクション1〜2個まで（検索フィルターボタン等）。
- **ボトムナビゲーション（`FooterNav.vue` — 案A・王道4タブ構成）**:
  - タブ数は **4個固定** とし、真剣婚活アプリの王道導線へ統一する：
    1. **`探す`**（`/search`）：おすすめ横スナップ＋1カラム大判縦フィード
    2. **`いいね`**（`/likes`）：`LikesHub.vue`（もらったいいね / 送ったいいね / マッチを3セグメントで統合）
    3. **`チャット`**（`/chats`）：トーク一覧（未読バッジ `99+` 上限表示）
    4. **`マイページ`**（`/mypage`）：信頼ランク・進捗チェックリスト＋旧サイドメニューの全導線（足あと・ブロック・プロフ編集・LCIQガイド・プラン・お問い合わせ・規約・ログアウト）を統合
  - 旧ドロワーメニュー（`SideMenu.vue` / `SlideOver.vue`）は廃止し、迷いやすい二階層ナビを解消する。未定義URLは専用の `NotFound.vue`（`/:pathMatch(.*)*`）で安全に案内する。
  - 高さ：`calc(var(--bottom-nav-h) + var(--safe-bottom))`（コンテンツ領域 `58px`）。
  - 各タブは **22〜24px アイコン＋11px の短い日本語ラベル** の縦並び（アイコン単独禁止）。
  - 未読バッジは `--status-danger` のコンパクトピル、上限表記は `99+`。
  - アクティブ状態はアイコン・文字色を `--brand-primary`、控えめなアクティブ表現（`--brand-primary-soft` の小ピルまたは太字＋色変更）にし、非アクティブは `--text-muted` でコントラスト差を明確にする。
  - **非表示ルール**: フォーム入力集中画面（`/onboarding`, `/onboarding/required`, `/profile/edit`, `/plan/checkout`, `/chats/:uid` のチャットルーム入力画面）では `MainLayout.vue` のフォーカスルート判定でボトムナビを隠し、下部CTAや入力バーとの競合を防ぐ。

### 5.4 タップターゲット（44pxルール）とボトムシート基準
- **タップ領域**:
  - すべてのインタラクティブ要素（戻るボタン、×閉じる、アイコンボタン、リスト行、チェックボックス行、タブ）は **最小 `44×44px`** を確保する。見た目が小さいアイコン（20px 等）は `padding` または擬似要素でヒット領域を広げる。
  - 主要CTAボタンの高さは **`48px`〜`52px`**。
  - 隣接するタップ要素の間隔は **最低 `8px`**（誤タップ防止）。
- **共通ボトムシート基盤（Phase 0 で整備：`frontend/src/components/BottomSheet.vue`）**:
  - 検索フィルター、アンロック案内、軽確認ダイアログ、オプション選択は中央モーダルより **ボトムシート** を標準とする。
  - 視覚仕様：
    - 幅：`100%`（`max-width: var(--shell-max-w)` 中央揃え）
    - 角丸：`var(--radius-sheet) var(--radius-sheet) 0 0`（`20px`）
    - 上部中央にドラッグハンドル（幅 `36px` × 高さ `4px`、角丸 `9999px`、色 `var(--border-strong)`）
    - 最大高さ：`85dvh`（ヘッダーとフッターCTAを固定し、中身のみ `overflow-y: auto; overscroll-behavior: contain;`）
    - 下部余白：`calc(16px + var(--safe-bottom))`
    - 閉じ方：背景オーバーレイタップ・右上閉じるボタン（44×44px）・`Esc` キーのすべてに対応。表示中は背面スクロールをロックする。

### 5.5 フォーム操作性（Form Ergonomics）
- **`16px` 下限ルール**: すべての `input`, `textarea`, `select` は **`font-size: 1rem`（16px）以上** とする（iOS Safari / WebView の自動ズーム防止）。
- **キーボード最適化属性**:
  - メール：`type="email" inputmode="email" autocomplete="email"`
  - 認証コード：`inputmode="numeric" autocomplete="one-time-code"`
  - 数値（身長・年収等）：`inputmode="numeric"`
  - 検索欄：`type="search" enterkeyhint="search"`
- **ステップ分割**: 登録・オンボーディング・プロフィール補完は長大1ページフォームを避け、1画面1テーマのステップ形式＋途中保存を基本とする。
- **証明書・写真アップロード**: `<input type="file" accept="image/*">` を標準とし、`capture` 属性でカメラ起動を強制しない（ライブラリ選択ニーズおよびWebView差異への対策）。選択後はプレビューと「撮り直す / 選び直す」確認を必ず挟む。
- **CTA配置**: フォーム送信ボタンはソフトウェアキーボードと衝突しないよう原則**フロー末尾**に配置する。やむを得ず下部固定する場合はキーボード展開時に被らない配慮（`visualViewport` 対応または非固定化）を行う。

---

## 6. 主要UIコンポーネント設計基準

### 6.1 ユーザーカード密度制限（`UserCard.vue` / `UserCardMini.vue`）
一覧画面での比較のしやすさと清潔感を守るため、カードに詰め込む情報量に明確な上限を設けます。

#### `UserCard.vue`（検索・マッチ一覧の主役カード）
- **レイアウト（確定方針）**:
  - `/search` は **最上部に「あなたへのおすすめ」（大きめスナップ横スクロール・幅76%で次カードがチラ見え、フィルタ適用中は自動非表示）** を配置し、その下の会員一覧は **1カラム全幅の大判縦フィード（`grid-template-columns: 1fr; gap: 20px;`）** を基本基準とする（写真が主役で静かにグッとくる大判ビジュアルを縦に気持ちよく閲覧できる設計。マイページ等の狭幅グリッド向けに `variant="compact"` / コンテナクエリ自動順応を併用）。
- **写真エリア**:
  - アスペクト比 **`4:5`** で統一し、`object-fit: cover; object-position: center top;`（顔が切れないように上部基準）。角丸 `--radius-lg`（`16px`）。
  - 写真上に重ねてよいバッジは **最大2個まで**（左上＝LCIQ/相性ピル1個、右上＝本人確認済みまたは `trust_tier === 'gold'` 信頼バッジ）。全面を覆う帯・スタンプ・テキストの多段重ねは禁止。
  - **信頼リング・ゴールド会員表現**: `trust_tier === 'gold'`（基本プロフ＋LCIQ＋本人確認＋独身証明すべて完了）は、品格あるゴールドリング／繊細なゴールドフレーム＋控えめな「フル確認済」ピルで「全部入れている信頼できる人」を表現する。
  - **一覧カード内でSplideの過剰な装飾矢印やLCIQ拡大モーダルを出さない**（タップで詳細 `/users/:uid` へスムーズ遷移させる）。
- **テキストエリア（厳格に最大3行構成）**:
  1. **1行目**: `ニックネーム`（1行省略 `text-overflow: ellipsis`）＋ `年齢・居住地`（`29歳・東京`、`tabular-nums`）
  2. **2行目**: 人柄が伝わる一言PR（大判カードでは最大2行省略、コンパクト表示では1行省略）
  3. **3行目**: 44px〜48pxタップ領域の落ち着いた主アクション（いいね！ / いいね済み / メッセージを送る）
- **公開LP（`/home`）の基準**:
  - ファーストビューは「2人が歩いて未来が見える」KVビジュアルを主役に据え、控えめな暗グラデーション上に誠実なキャッチコピーと48px CTAを配置。所属会員プレビューはブラー写真（`blur(14px) scale(1.1)`）＋CSS無限マーキーによる滑らかな横オートスクロール（`prefers-reduced-motion` 配慮）で表現する。
- **絶対禁止**: カード内にレーダーチャート、6因子バー、長い自己紹介文、複数の派手なボタンを詰め込まない。

#### `UserCardMini.vue`（マイページおすすめ・いいねハブ・一覧用）
- 清潔感のある円形アバター（`Avatar.vue` の `trustTier` リング対応）＋名前・年齢＋LCIQコンパクトピル1個＋（おすすめ時のみ）相性理由1行に抑える。

#### `ProfileCard.vue`（プロフィール詳細・マイページ用）
- 写真比率 `4:5`、複数枚写真は下部インジケータードットまたは整理されたサムネイルストリップで切替。
- 写真下部オーバーレイは `linear-gradient(to top, rgba(15, 23, 42, 0.62) 0%, rgba(15, 23, 42, 0) 48%)` の控えめな暗グラデのみとし、名前・年齢・居住地・認証バッジを端正に配置する。

### 6.2 ボタン階層（Button Hierarchy）
1画面・1エリアでの優先度を明確にします。ボタンはすべて `min-height: 44px`（主要CTAは `48px`）、ピル型（`--radius-pill`）または控えめ角丸（`--radius-md`）で画面内統一します。

| 種類 | 用途 | スタイル基準 |
|---|---|---|
| **Primary CTA** | 検索実行、保存、本人確認を提出、メッセージ送信 | 背景 `var(--brand-primary)`、文字 `var(--text-inverse)`、枠なし、高さ `48px`、太字 `600` |
| **Like / Accent CTA** | 「いいね！」送信（好意アクション専用） | 背景 `var(--brand-accent-strong)`、文字 `var(--text-inverse)`、`IconHeart` 併記、高さ `48px` |
| **Secondary CTA** | サブアクション（条件をクリア、あとで入力、キャンセル） | 背景 `var(--bg-surface)`、枠 `1px solid var(--border-default)`、文字 `var(--text-primary)` |
| **Soft / Tonal CTA** | 補助導線（LCIQを診断する、条件を変更） | 背景 `var(--brand-primary-soft)`、文字 `var(--brand-primary)`、枠なし |
| **Ghost / Text** | リンク的アクション（スキップ、詳細を見る） | 背景透過、文字 `var(--text-secondary)` または `var(--brand-primary)`、ヒット領域 `44px` 確保 |
| **Destructive** | ブロック、退会、写真削除 | 原則 Ghost または Outline に `var(--status-danger)` を適用し、誤操作防止の確認ボトムシートを挟む |

### 6.3 バッジ・ピル・チップ
- **本人確認バッジ**: 既存の4段階認証（`identify` / `single` / `income` / `graduate` に応じた `blue` / `pink` / `silver` / `gold`）の概念は尊重しつつ、小さすぎず主張しすぎないサイズ（`16〜20px`）で `@tabler/icons-vue`（例：`IconRosetteDiscountCheckFilled` / `IconShieldCheck`）または既存 `/img/cb-*.svg` を統一サイズで表示する。
- **フィルターチップ**: 未選択＝白背景＋`1px solid var(--border-default)`、選択中＝`var(--brand-primary-soft)` 背景＋`1px solid var(--brand-primary)`＋`var(--brand-primary)` 太字。最小高さ `36px`（周囲余白含めタップしやすく、`gap: 8px`）。

### 6.4 プロフィール詳細・チャット・一覧画面の整理
- **プロフィール詳細（`UserProfileDetail.vue`）**:
  - 構成順序：`ProfileCard`（写真＋基本情報）→ 自己紹介カード → **LCIQ相性レポート** → 基本プロフィール（キー/バリューの2列定義リスト、濃い枠線や `<table>` 禁止、項目間は `--border-subtle` の極細線のみ）→ 下部固定アクションバー（「いいね！」or「メッセージを送る」、`safe-area-inset-bottom` 配慮）。
- **チャット一覧（`Chats.vue`）＆トーク画面（`ChatRoom.vue`）**:
  - 一覧行の高さは最低 `72px`、アバター `48〜52px`、名前＋最新メッセージ1行省略＋時刻（右寄せ `--text-muted`）＋未読バッジ。
  - トーク吹き出し：自分＝`var(--brand-primary)` 背景＋白文字、相手＝`var(--bg-surface)`＋`1px solid var(--border-subtle)`＋`var(--text-primary)`。過度な装飾や派手な壁紙は入れない。
- **状態表現（Empty / Loading / Error）**:
  - **Empty State**: 40〜48px の落ち着いた Tabler アイコン＋短い見出し＋1行説明＋次の1アクションCTA（例：「検索条件を緩める」）。
  - **Loading State**: 画面全体を白紙にせず、カード形状に合わせた控えめなスケルトン（`--bg-subtle` の淡いシマー）または中央スピナー。
  - **Error State**: `var(--status-danger-soft)` 背景＋`var(--status-danger)` アイコン・テキストで穏やかに原因とリトライ手段を提示する。

---

## 7. 段階的機能解放（Progressive Unlock）UI設計

EXMATCH は「最小限の入力ですぐにお相手探し（`/search`）を閲覧開始でき、ぼかし写真の鮮明化・メッセージ送信・プラスプロフィール閲覧などのアクション起点でプロフィール補完・本人確認へ自然にアンロックしていく」体験を目指します。

### 7.1 状態駆動の原則（`unlockStage` / `capabilities` / `trust_tier`）
- 画面ごとに `if (!me.id_doc_verified)` のような条件分岐を散在させない。
- サーバー側 `core/unlock.py` を単一ソースとし、フロントエンドは共通ヘルパー `frontend/src/utils/unlockStage.js`（`useUnlockState`）で以下を一元判定する：
  - **機能解放ステージ（`unlock.stage`）**:
    - `Lv0`: ライト登録直後（`/search` 閲覧・いいね可／写真ブラー・メッセージ未解放）
    - `Lv1`: 基本プロフィール完了（本人確認待ち）
    - `Lv2`: 本人確認承認済み（`is_verified === true`：写真ぼかし解除・メッセージ送信・プラスプロフィール閲覧可能）
  - **信頼ランク（`trust_tier` — アイコン周りのリングで成長を可視化）**:
    - `none`（ライト登録直後） → `navy`（基本プロフ完了） → `coral`（LCIQ診断＋本人確認承認） → **`gold`（独身証明書承認＝「全部入れている信頼できる人」）**
- **コピーライティング原則**: 「見られません」「禁止されています」といった制限・拒絶表現は避け、**「入力・提出するほどおすすめの命中率と信頼度が上がります」「本人確認を完了すると、鮮明な写真とトークが解放されます」** のようにベネフィットで伝える。

### 7.2 ぼかし写真（Blurred Photos）の仕様
- **CSS表現**:
  ```scss
  .photo-blurred-wrap {
    position: relative;
    overflow: hidden; /* ぼかし端の白抜け防止（必須） */
  }
  .photo-blurred-img {
    filter: blur(var(--photo-blur)); /* 14px */
    transform: scale(1.1);           /* 端の滲みカット */
    pointer-events: none;
  }
  ```
  - 現行の `src/styles/pages/_auth.scss`（`blur(5px)`）や `UserCard.vue` の `.lciq-blur`（`blur(10px)`）のバラつきを廃止し、**`--photo-blur: 14px` + `scale(1.1)`** に統一する。
- **セキュリティ前提（重要）**:
  - CSS の `filter: blur()` 単独はブラウザの DevTools で解除可能であるため、**本番の未解放ユーザーに対してはサーバー側（Django / Cloudinary 変換パラメータ等）で事前ブラーまたは低解像度画像を配信する前提**とする。フロントエンド側のCSSブラーはあくまで視覚演出・統一感の補助と位置づける。
- **オーバーレイ表現**:
  - 写真全面を暗い幕で覆わない（一覧画面が重く不気味になるため）。
  - 下端に控えめなグラデーション＋小さなロックピル（`IconLock` 14px＋「本人確認で鮮明に表示」の1行短文）のみを配置する。

### 7.3 ロック状態（Locked States）の操作設計
- ロック中のボタンや詳細項目を単純な `disabled` グレーアウトにしない（なぜ押せないか分からず離脱原因になるため）。
- 鍵アイコン（`IconLock`）を添えたタップ可能なトリガーとして実装し、タップした瞬間に **アンロック案内ボトムシート** を開く。
- 未解放のテキスト項目（詳細プロフィールや自己紹介後半など）は、ダミーのマスク表現（角丸グレーバー）＋鍵アイコン＋「本人確認で閲覧できます」で統一する。

### 7.4 進捗バー＆アンロック導線の配置ルール
- **進捗バーの設置場所**:
  - **マイページ（`/mypage`）最上部の `ProfileChecklist.vue`** と、必要に応じて **検索画面上部の折りたたみ可能なコンパクトカード1枚** のみに限定する。
  - **全画面常駐の固定進捗バーは禁止**（画面領域を圧迫し、広告バナー感が出るため）。
- **進捗カードの構成**:
  - タイトル：「あとNステップで写真・トークを解放」
  - 進捗バー：高さ `6〜8px`、角丸 `--radius-pill`、トラック `--border-subtle`、塗り `--brand-primary`
  - **次にやる1アクションだけの明確なCTA**（例：「基本プロフを入力（約1分）」→ 完了後は自動的に「本人確認書類を提出」へ切替）。
  - 100%到達後は完了トーストを表示し、進捗カードを自動的に非表示化する。
- **モーダル・バナーの頻度制限**:
  - **原則プル型**: ぼかし写真やロック中ボタンをタップした時だけ、ボトムシートで解放条件と最短CTAを表示する（全画面モーダルは避ける）。
  - **プッシュ型案内の厳格制限**: ページ遷移ごとのポップアップ連発は禁止。自動表示が必要な場合も **1セッション最大1回**、「あとで」または閉じるボタンを必ず設置し、`localStorage` 等でクールダウン（24時間非表示）を設ける。

### 7.5 バックエンド連携契約（実装済み・単一ソース構造）
段階的機能解放と信頼ランクは、サーバー側 **`core/unlock.py`** を唯一の正本（Single Source of Truth）として以下の API 契約でフロントエンドと完全整合しています。
- **`/api/me/`（`MeSerializer`）**:
  - `is_verified`（`identify` 承認済みの正規フラグ）、`identify_status`（`'none' | 'pending' | 'approved' | 'rejected'`）、`unlock`（`stage`, `capabilities`, `missing_basic_fields`, `next_step`）、および `trust_tier`（`'none' | 'navy' | 'coral' | 'gold'`）・`trust_label` を返却。
  - フロントエンドは `frontend/src/utils/unlockStage.js`（`useUnlockState`）で一元参照し、旧 `id_doc_verified` の直接参照は全廃済み。
- **`/api/profiles/`・`/api/profiles/<uid>/`・`/api/recommendations/`・`/api/chats/`**:
  - `viewer_photo_blurred`（閲覧者単位のブラー要否）、`trust_tier` / `trust_label`（信頼リング表示用）、および詳細・おすすめ時の `compat_score` / `compat_reasons` を返却（`prefetch_related` により N+1 クエリゼロ）。
- **今後のルール調整の容易さ**:
  - 写真ブラー解除条件やゴールドリング条件・テキスト相互開示ルールを変更する際は、`core/unlock.py` の定義を更新するだけで全API・全画面に一貫反映される。

---

## 8. LCIQ・相性スコア表示ルール

LCIQ（50問・6因子：認識力・表現力・楽転力・共感力・魅了力・継続力）は EXMATCH 独自の強みです。「テストの採点・合否」や「点数による格付け」に見せず、**「二人の関係づくりを助けるポジティブな相性ガイド」** として上品に見せます。

### 8.1 一覧カード（`UserCard.vue` / `UserCardMini.vue`）での表示
- 1カードに載せる LCIQ 情報は **「コンパクトピル1個」のみ**（レーダーチャートや6因子は絶対に入れない）。
- **表示形式**:
  - 相性スコアがある場合：`相性 86%`（または LCIQ 単体スコア表示時は `LCIQ 82`）。数値は必ず `tabular-nums`。
  - スタイル：背景 `var(--lciq-soft)`（`#FFF7E0`）、枠 `1px solid var(--lciq-border)`、文字 `var(--lciq-text)`（`#8F5E00`）、極小アイコンまたはドット（`var(--lciq-main)`）。従来の大きなベタ塗り黄色丸バッジより、カード全体の清潔感に調和させる。
  - 自分が未診断の場合：スコアの代わりに控えめなゴーストピル `相性を診断` を表示し、診断導線（`/h2lciq` 等）へ案内する。

### 8.2 プロフィール詳細画面（`UserProfileDetail.vue`）での3層レポート
現行 `UserProfileDetail.vue` には LCIQ / 相性表示が未実装のため、Phase 2〜3 で専用セクション **「LCIQ相性レポート」** を白カード1枚に整理して新設します。

1. **第1層：サマリー**
   - 総合相性スコア（または LCIQ スコア）を大きめ数値（`--text-2xl` / `tabular-nums`）＋シンプルな円形ゲージまたは水平バーで表示。
   - 1行のポジティブな自然言語要約（例：「価値観のすり合わせがしやすい相性」）。
2. **第2層：6因子の可視化（データがある場合）**
   - `375px〜430px` 幅でのラベル切れと可読性低下を防ぐため、**「6本の水平バー（因子名＋バー＋短い補足）」を基本推奨** とする。
   - レーダーチャートを併用する場合も、固定比率SVG＋凡例分離＋下部テキスト補完を必須とし、文字被りをゼロにする。
3. **第3層：会話のきっかけ**
   - 相性が良い上位1〜2因子（または現行 API の `compat_reasons` 最大3件）をハイライトし、初回メッセージの話題ヒントへつなげる。

### 8.3 配色・フォールバック・API差分ルール
- **信号機カラー（赤/緑）の禁止**: スコアが高い＝緑、低い＝赤のような評価・警告色は絶対に使わない。ブランドプライマリ（`--brand-primary`）の濃淡とニュートラル色、および LCIQ 専用アンバー（`--lciq-main` / `--lciq-soft`）のみで品よく表現する。
- **未診断フォールバック**:
  - 相手が未診断：「お相手はLCIQ未診断です」と簡潔・フラットに表示（減点感を出さない）。
  - 自分が未診断：ぼかし付きのサンプルプレビュー＋「LCIQ診断（50問）で相性を見る」Soft CTA を1つだけ配置する。
- **現行APIとの段階整合メモ**:
  - 現行 `PublicProfileSerializer`（一覧・詳細）は `lciq_score` のみ返却し、`compat_score` / `compat_reasons` はマイページの「おすすめ」API 側、`lciq_image_url` は `/api/me/` のみに含まれる。
  - そのためフロントエンド実装では、**① `compat_score` / 6因子データがある場合は3層フル表示、② 現状 `lciq_score` のみの場合はサマリーカード＋LCIQ解説ミニリンクへ自然にフォールバック** する設計にし、API拡張時にそのまま3層レポートへ昇格できるようにしておく。

---

## 9. 段階的ロールアウト計画（Phase 0〜Phase 3・完了履歴）

> **ステータス（2026-12-05 同期）**: Phase 0〜Phase 3 および総仕上げ（レガシー負債掃討・案A 4タブナビ＆`LikesHub.vue` 統合・信頼リング `trust_tier` 導入・`NotFound.vue`・API堅牢化）は **実装完了済み** です。今後の機能追加・調整時も本書のルールを保守基準として遵守してください（社長確認用サマリーは [RENEWAL_OVERVIEW.md](./RENEWAL_OVERVIEW.md) を参照）。

すべてのUI改修は一気に全画面を書き換えず、以下の4フェーズで進めます。各フェーズの具体的な依頼文は [docs/CODEX_UI_PROMPTS.md](./CODEX_UI_PROMPTS.md) と完全に対応しています。

### Phase 0: 共通基盤整備（デザインシステム＆モバイルシェル）
- **ゴール**: 全画面の土台となるトークン・シェル・アイコン・ボトムシートを整え、以降の画面改修がブレない状態にする。
- **主な対象ファイル**:
  - 新規：`frontend/src/styles/global/_tokens.scss`、`frontend/src/components/BottomSheet.vue`（共通ボトムシート）
  - 改修：`frontend/src/styles/main.scss`、`frontend/src/styles/bootstrap.scss`、`frontend/src/styles/global/_global.scss`、`frontend/src/styles/global/_override.scss`、`frontend/src/styles/parts/_layout.scss`、`frontend/src/styles/parts/_footer.scss`、`frontend/index.html`、`frontend/vite.config.js`、`frontend/src/layouts/MainLayout.vue`、`frontend/src/components/FooterNav.vue`
- **完了条件**:
  - `data-brand="exmatch"` とセマンティックトークンが機能し、Bootstrap の `--bs-*` と整合している。
  - PC表示で `max-width: 430px` 中央シェルが崩れず、`FooterNav` も `430px` 内に収まる。
  - `100svh` → `100dvh` の順序と `safe-area-inset` が正しく機能する。
  - Material Symbols / Font Awesome の新規依存を断ち、主要共通部品が `@tabler/icons-vue` 化されている。

### Phase 1: 代表1画面の基準確定（`/search`）
- **ゴール**: EXMATCH の顔である「探す」画面を、ガイドライン準拠の**リファレンス（お手本）画面**として仕上げ、見た目・余白・密度・操作感の基準を確定する。
- **主な対象ファイル**:
  - `frontend/src/views/Search.vue`、`frontend/src/components/UserCard.vue`、`frontend/src/styles/pages/_search.scss`
- **完了条件**:
  - 最上部の「あなたへのおすすめ」（横スナップカード）と1カラム大判縦フィードの `UserCard` が「写真4:5・バッジ最大2個・テキスト最大3行・LCIQピル1個」を厳守している。
  - 検索フィルターが共通ボトムシート（`BottomSheet.vue`）で快適に開閉・絞り込みでき、16px入力・44pxタップを満たす。
  - ハードコード色・古い枠線・過剰な影がゼロである。

### Phase 2: 主要画面への横展開
- **ゴール**: Phase 1 で確定したビジュアル言語を、利用頻度の高いコア画面へ1画面ずつ横展開する。
- **主な対象ファイル**:
  - プロフィール詳細：`frontend/src/views/UserProfileDetail.vue`、`frontend/src/components/ProfileCard.vue`、`frontend/src/styles/pages/_profile-detail.scss`
  - マイページ：`frontend/src/views/MyPage.vue`、`frontend/src/components/ProfileChecklist.vue`、`frontend/src/components/UserCardMini.vue`、`frontend/src/styles/pages/_mypage.scss`（残存 Tailwind クラス撤去含む）
  - トーク・マッチ系：`frontend/src/views/Chats.vue`、`frontend/src/views/ChatRoom.vue`、`frontend/src/views/Matches.vue`、`frontend/src/views/LikesReceived.vue`、`frontend/src/views/LikesSent.vue`、`frontend/src/views/Footprints.vue`、`frontend/src/styles/pages/_chat.scss`、`frontend/src/styles/pages/_mini-list.scss` 等
- **完了条件**:
  - プロフィール詳細の重いテーブル罫線・古い枠線が排除され、定義リスト風レイアウト＋下部アクションバーへ刷新されている。
  - `UserProfileDetail.vue` に LCIQ セクション（フォールバック込み）が追加されている。
  - チャット・マイページ・マッチ一覧で、カード・余白・ボタン階層・文字サイズが Phase 1 と完全に統一されている。

### Phase 3: 段階的機能解放＆LCIQ導線の仕上げ
- **ゴール**: ライト登録→プロフィール補完→本人確認→機能解放の一連のフローと、LCIQ体験を抜け漏れなく仕上げる。
- **主な対象ファイル**:
  - 段階解放・ブラー連携：`frontend/src/utils/unlockStage.js`、`frontend/src/components/UserCard.vue`、`frontend/src/components/UserCardMini.vue`、`frontend/src/components/ProfileCard.vue`、`frontend/src/views/UserProfileDetail.vue`、`frontend/src/components/UnlockSheet.vue`（アンロック案内用ボトムシート）、進捗カード（`frontend/src/components/ProfileChecklist.vue`）
  - オンボーディング・編集：`frontend/src/views/Onboarding.vue`、`frontend/src/views/ProfileEdit.vue`、`frontend/src/styles/pages/_onboarding.scss`、`frontend/src/styles/pages/_profile-edit.scss`
- **完了条件**:
  - 未確認ユーザー（`!is_verified`）に対する写真ブラー（`--photo-blur: 14px` + `scale(1.1)` + サーバー側ブラー前提の設計）とロックピル→ボトムシート導線が接続されている。
  - `ProfileChecklist.vue` の完了判定が旧 `me.id_doc_verified` ではなく、`listVerifications()`（`/api/verifications/`）の `doc_type === 'identify'`（`approved` / `pending` / `rejected`）を正規参照してバックエンドの `is_verified` 仕様と整合している（将来 `/api/me/` への `is_verified` 追加にも対応可能）。
  - `Onboarding.vue` / `ProfileEdit.vue` の入力欄がすべて 16px 以上・44px タップ・画像アップロードプレビュー付き（`capture` 強制なし）で動作し、ボトムナビと競合しない。

---

## 10. コンポーネント別 実装＆レビューチェックリスト（Codex セルフ監査基準）

改修完了時・PR作成前には、以下の全項目を機械的かつ視覚的に確認してください。

### A. トークン・カラー・ブランド（全体）
- [ ] 新規・改修ファイルに生の HEX / RGB カラー直書きがない（すべて `var(--...)` を参照）
- [ ] EXMATCH ブランド色（`#004C71` / `#F07884` / `#F6AB00` / `#EAF2F4`）が役割どおりに使われ、信号機カラーや派手なグラデーションが混入していない
- [ ] 文字と背景のコントラストが十分（特に `#F6AB00` や `#F07884` を細い文字色にそのまま使っていない）
- [ ] `<html data-brand="tokyomotion">` 等へ切り替えた際に色が追従する（ハードコード色による取り残しがない）
- [ ] Tailwind CSS クラスを新規記述しておらず、改修対象ファイルの残骸も除去済み

### B. レイアウト・モバイルシェル・WebView
- [ ] `375px`（iPhone SE/標準幅）、`390px`、`430px`、および `1280px`（PC幅）のすべてで横スクロールが発生しない
- [ ] PC表示時、アプリ本体・固定ヘッダー・`FooterNav`・ボトムシートがすべて中央 `max-width: 430px` 内に収まっている
- [ ] `100vh` 単独指定がなく、`100svh` → `100dvh` の順で指定されている
- [ ] 固定ヘッダー／ボトムナビ／ボトムシート／下部CTAに `env(safe-area-inset-top/bottom)` が考慮されている
- [ ] フォーム入力画面・チャットルーム画面でボトムナビが下部CTAや入力欄と衝突していない

### C. タイポグラフィ・余白・アイコン
- [ ] 余白が 4px グリッド（4/8/12/16/20/24/32/40px）に沿っており、画面左右ガターは `16px`
- [ ] `10px` 未満の極小文字が存在しない
- [ ] すべての `input` / `textarea` / `select` が `font-size: 16px`（`1rem`）以上
- [ ] 数値（年齢・相性%・件数・金額）に `font-variant-numeric: tabular-nums` が付いている
- [ ] アイコンが `@tabler/icons-vue` に統一され、Material Symbols / Font Awesome / UI用途の絵文字が残っていない

### D. タップ操作・ボトムシート・フォーム
- [ ] すべてのタップ可能要素（戻る・×・アイコンボタン・タブ・チェック行）が `44×44px` 以上のヒット領域を持ち、隣接間隔が `8px` 以上ある
- [ ] 主要CTAボタンの高さが `48px` 以上で、1画面内の主役ボタンが明確に1つへ絞られている
- [ ] ボトムシートにドラッグハンドル・角丸 `20px`・`max-height: 85dvh`・内部スクロール・背景タップ＆Esc閉じが実装されている
- [ ] 画像アップロード `<input type="file" accept="image/*">` に `capture` 属性が強制されておらず、プレビュー確認がある

### E. カード・段階的解放・LCIQ
- [ ] `UserCard` が「写真4:5・写真上バッジ最大2個・テキスト最大3行・LCIQピル1個」の上限を守っている
- [ ] 古いポータル風の濃い枠線・重い `<table>` 罫線・`@mixin dotBg`・`@mixin shadow`・広告風バナーが存在しない
- [ ] ブラー写真に `filter: blur(var(--photo-blur))`（`14px`）と `transform: scale(1.1)`、親 `overflow: hidden` が適用され、全面暗幕ではなく下端ロックピルになっている
- [ ] ロック要素が `disabled` 放置ではなく、タップでアンロック用ボトムシートを開くトリガーになっている
- [ ] 進捗バーが全画面常駐ではなくマイページ最上部（または折りたたみ可能カード）のみに配置されている
- [ ] `ProfileChecklist.vue` の本人確認完了判定が `is_verified` と整合している（Phase 3）
- [ ] LCIQ詳細表示が未診断フォールバックを持ち、信号機カラーを使わずポジティブに表現されている
