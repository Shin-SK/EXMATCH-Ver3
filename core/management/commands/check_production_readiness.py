# core/management/commands/check_production_readiness.py
"""
本番デプロイ前の設定・DBマイグレーション・決済・ストレージ・セキュリティを
外部ネットワーク通信なしで一括診断する管理コマンド。

使い方:
    python manage.py check_production_readiness
    python manage.py check_production_readiness --strict   # WARN でも非0終了
"""
from dataclasses import dataclass

from django.conf import settings
from django.core.management.base import BaseCommand, CommandError
from django.db import connections
from django.db.migrations.executor import MigrationExecutor
from django.db.utils import OperationalError

from payments.views import OPTION_MONTHS, PLAN_INFO

LOCAL_HOST_TOKENS = ("localhost", "127.0.0.1", "0.0.0.0")
INSECURE_SECRET_MARKERS = (
    "insecure-dev-key",
    "preview-secret",
    "django-insecure",
    "test-key",
    "changeme",
    "change-me",
)


@dataclass
class CheckResult:
    level: str  # "PASS" | "WARN" | "FAIL"
    category: str
    message: str


def _is_local_host_or_url(value: str) -> bool:
    lower = (value or "").strip().lower()
    return any(tok in lower for tok in LOCAL_HOST_TOKENS)


def _default_db_engine() -> str:
    db_cfg = (getattr(settings, "DATABASES", {}) or {}).get("default", {})
    return str(db_cfg.get("ENGINE", "") or "")


def evaluate_production_readiness() -> list[CheckResult]:
    results: list[CheckResult] = []

    def add(level: str, category: str, message: str):
        results.append(CheckResult(level=level, category=category, message=message))

    # ── a) DEBUG & SECRET_KEY ────────────────────────────────────
    if getattr(settings, "DEBUG", False):
        add("FAIL", "DEBUG", "DEBUG=True です。本番環境では必ず DEBUG=False にしてください。")
    else:
        add("PASS", "DEBUG", "DEBUG=False が設定されています。")

    secret_key = str(getattr(settings, "SECRET_KEY", "") or "")
    secret_lower = secret_key.lower()
    if not secret_key or len(secret_key) < 32 or any(m in secret_lower for m in INSECURE_SECRET_MARKERS):
        add(
            "FAIL",
            "SECRET_KEY",
            "DJANGO_SECRET_KEY が未設定・短すぎる（32文字未満）・または開発用プレースホルダです。",
        )
    else:
        add("PASS", "SECRET_KEY", "SECRET_KEY は本番向けの長さ・値で設定されています。")

    # ── b) ALLOWED_HOSTS / CORS / CSRF / FRONTEND_BASE_URL ───────
    allowed_hosts = list(getattr(settings, "ALLOWED_HOSTS", []) or [])
    non_local_hosts = [h for h in allowed_hosts if h and not _is_local_host_or_url(h) and h != "*"]
    if "*" in allowed_hosts:
        add("FAIL", "ALLOWED_HOSTS", "ALLOWED_HOSTS にワイルドカード '*' が含まれています。")
    elif not non_local_hosts:
        add("FAIL", "ALLOWED_HOSTS", "ALLOWED_HOSTS に本番ドメインが設定されていません（localhost のみ）。")
    elif any(_is_local_host_or_url(h) for h in allowed_hosts):
        add("WARN", "ALLOWED_HOSTS", f"本番ホスト設定済みですが localhost/127.0.0.1 も含まれています: {allowed_hosts}")
    else:
        add("PASS", "ALLOWED_HOSTS", f"本番ホストのみ設定されています: {allowed_hosts}")

    frontend_url = str(getattr(settings, "FRONTEND_BASE_URL", "") or "").strip()
    if not frontend_url:
        add("FAIL", "FRONTEND_BASE_URL", "FRONTEND_BASE_URL が未設定です。")
    elif not frontend_url.startswith("https://") or _is_local_host_or_url(frontend_url):
        add("WARN", "FRONTEND_BASE_URL", f"本番では https:// の公開URLを設定してください（現在: {frontend_url}）。")
    else:
        add("PASS", "FRONTEND_BASE_URL", f"HTTPS 公開URLが設定されています: {frontend_url}")

    for attr in ("CORS_ALLOWED_ORIGINS", "CSRF_TRUSTED_ORIGINS"):
        origins = [str(o) for o in (getattr(settings, attr, []) or []) if o]
        if not origins:
            add("FAIL", attr, f"{attr} が空です。")
        elif any(o.startswith("http://") or _is_local_host_or_url(o) for o in origins):
            add("WARN", attr, f"{attr} に http:// または localhost が含まれています。")
        else:
            add("PASS", attr, f"{attr} は HTTPS 公開オリジンのみで構成されています（{len(origins)}件）。")

    # ── c) データベース & マイグレーション ────────────────────────
    engine = _default_db_engine()
    if "sqlite" in engine.lower():
        add("WARN", "DATABASE", f"SQLite（{engine}）が設定されています。本番環境では PostgreSQL を推奨します。")
    elif not engine:
        add("FAIL", "DATABASE", "DATABASES['default']['ENGINE'] が未設定です。")
    else:
        add("PASS", "DATABASE", f"本番向けDBエンジンが設定されています: {engine}")

    try:
        conn = connections["default"]
        executor = MigrationExecutor(conn)
        plan = executor.migration_plan(executor.loader.graph.leaf_nodes())
        if plan:
            names = ", ".join(f"{m.app_label}.{m.name}" for m, _ in plan[:5])
            add("FAIL", "MIGRATIONS", f"未適用マイグレーションが {len(plan)} 件あります（例: {names}）。")
        else:
            add("PASS", "MIGRATIONS", "すべてのマイグレーションが適用済みです。")
    except OperationalError as exc:
        add("FAIL", "MIGRATIONS", f"DB接続またはマイグレーション状態の確認に失敗しました: {exc.__class__.__name__}")

    # ── d) ストレージ（Cloudinary） ──────────────────────────────
    storages = getattr(settings, "STORAGES", {}) or {}
    default_backend = str((storages.get("default") or {}).get("BACKEND", "") or "")
    if "cloudinary" in default_backend.lower():
        cloud_cfg = getattr(settings, "CLOUDINARY_STORAGE", {}) or {}
        missing_cloud = [k for k in ("CLOUD_NAME", "API_KEY", "API_SECRET") if not cloud_cfg.get(k)]
        if missing_cloud:
            add("FAIL", "STORAGE", f"Cloudinary 認証情報が未設定です: {', '.join(missing_cloud)}")
        else:
            add("PASS", "STORAGE", "Cloudinary ストレージの必須認証情報が揃っています。")
    else:
        add("WARN", "STORAGE", f"Cloudinary 以外のストレージ（{default_backend or '未設定'}）です。永続化設定を確認してください。")

    # ── e) Stripe 設定 ───────────────────────────────────────────
    stripe_sk = str(getattr(settings, "STRIPE_SECRET_KEY", "") or "").strip()
    stripe_pk = str(getattr(settings, "STRIPE_PUBLIC_KEY", "") or "").strip()
    webhook_secret = str(
        getattr(settings, "STRIPE_ENDPOINT_SECRET", "")
        or getattr(settings, "STRIPE_WEBHOOK_SECRET", "")
        or ""
    ).strip()
    price_ids = getattr(settings, "STRIPE_PRICE_IDS", {}) or {}

    if not stripe_sk:
        add("FAIL", "STRIPE", "STRIPE_SECRET_KEY が未設定です（決済チェックアウトが 503 になります）。")
    elif stripe_sk.startswith(("sk_test_", "rk_test_")):
        add("WARN", "STRIPE", "STRIPE_SECRET_KEY がテストモードキーです。本番公開前にライブキーへ切替えてください。")
    else:
        # ライブキー時は Webhook シークレット + 全 Price ID 必須
        stripe_ok = True
        if not webhook_secret:
            add("FAIL", "STRIPE_WEBHOOK", "本番 Stripe キー使用時は STRIPE_ENDPOINT_SECRET の設定が必須です。")
            stripe_ok = False
        option_discount = bool(getattr(settings, "OPTION_DISCOUNT_ACTIVE", False))
        required_price_keys = list(PLAN_INFO.keys()) + [
            f"{opt}_half" if option_discount else opt for opt in OPTION_MONTHS.keys()
        ]
        missing_prices = [
            f"STRIPE_PRICE_{k.upper()}"
            for k in required_price_keys
            if not str(price_ids.get(k, "")).startswith("price_")
        ]
        if missing_prices:
            add(
                "FAIL",
                "STRIPE_PRICES",
                f"本番 Stripe キー使用時に必須の Price ID が未設定/不正です: {', '.join(missing_prices)}",
            )
            stripe_ok = False
        if not stripe_pk or stripe_pk.startswith("pk_test_"):
            add("WARN", "STRIPE_PUBLIC_KEY", "STRIPE_PUBLIC_KEY が未設定またはテストキーです。")
        if stripe_ok:
            add("PASS", "STRIPE", "Stripe ライブキー・Webhook シークレット・全 Price ID が設定されています。")

    # ── f) メール設定 ────────────────────────────────────────────
    email_backend = str(getattr(settings, "EMAIL_BACKEND", "") or "")
    lower_email = email_backend.lower()
    if any(tok in lower_email for tok in ("console", "locmem", "dummy")):
        add("WARN", "EMAIL", f"実送信されない EMAIL_BACKEND が設定されています: {email_backend}")
    else:
        add("PASS", "EMAIL", f"EMAIL_BACKEND が設定されています: {email_backend}")

    if any(tok in lower_email for tok in ("post_office", "smtp")):
        email_host = str(getattr(settings, "EMAIL_HOST", "") or "").strip()
        if not email_host:
            add("FAIL", "EMAIL_HOST", "post_office/SMTP バックエンド使用時は EMAIL_HOST の設定が必須です。")
        elif _is_local_host_or_url(email_host):
            add("WARN", "EMAIL_HOST", f"EMAIL_HOST がローカルホストになっています: {email_host}")
        else:
            add("PASS", "EMAIL_HOST", f"EMAIL_HOST が設定されています: {email_host}")

    from_email = str(getattr(settings, "DEFAULT_FROM_EMAIL", "") or "")
    if not from_email or "localhost" in from_email.lower() or "example." in from_email.lower():
        add("WARN", "EMAIL_FROM", f"DEFAULT_FROM_EMAIL を本番ドメインの送信元へ設定してください（現在: {from_email}）。")
    else:
        add("PASS", "EMAIL_FROM", f"送信元メールアドレスが設定されています: {from_email}")

    contact_email = str(getattr(settings, "CONTACT_EMAIL", "") or "").strip()
    if not contact_email:
        add("FAIL", "CONTACT_EMAIL", "CONTACT_EMAIL が未設定です。")
    elif "localhost" in contact_email.lower() or "example." in contact_email.lower():
        add("WARN", "CONTACT_EMAIL", f"CONTACT_EMAIL を本番ドメインへ設定してください（現在: {contact_email}）。")
    else:
        add("PASS", "CONTACT_EMAIL", f"CONTACT_EMAIL が設定されています: {contact_email}")

    try:
        from django.contrib.sites.models import Site
        site_id = getattr(settings, "SITE_ID", 1)
        site = Site.objects.filter(pk=site_id).first()
        if not site or not site.domain:
            add("WARN", "SITE", f"django.contrib.sites の Site(id={site_id}) が未登録です。")
        elif "example.com" in site.domain.lower() or _is_local_host_or_url(site.domain):
            add("WARN", "SITE", f"Site.domain が開発デフォルトのままです（現在: {site.domain}）。本番ドメインへ更新してください。")
        else:
            add("PASS", "SITE", f"Site.domain が本番ドメインで設定されています: {site.domain}")
    except OperationalError:
        add("WARN", "SITE", "Site テーブルの確認をスキップしました（DB未準備）。")

    # ── g) セキュリティ設定 ──────────────────────────────────────
    if getattr(settings, "ACCOUNT_LOGOUT_ON_GET", False):
        add("FAIL", "SECURITY", "ACCOUNT_LOGOUT_ON_GET=True です。CSRF対策のため False にしてください。")
    else:
        add("PASS", "SECURITY", "ACCOUNT_LOGOUT_ON_GET=False が設定されています。")

    proto = str(getattr(settings, "ACCOUNT_DEFAULT_HTTP_PROTOCOL", "") or "").lower()
    if proto != "https":
        add("WARN", "PROTOCOL", f"ACCOUNT_DEFAULT_HTTP_PROTOCOL='{proto}' です。本番では 'https' を推奨します。")
    else:
        add("PASS", "PROTOCOL", "ACCOUNT_DEFAULT_HTTP_PROTOCOL='https' が設定されています。")

    if not getattr(settings, "DEBUG", False):
        cookie_secure = bool(getattr(settings, "SESSION_COOKIE_SECURE", False)) and bool(
            getattr(settings, "CSRF_COOKIE_SECURE", False)
        )
        hsts = int(getattr(settings, "SECURE_HSTS_SECONDS", 0) or 0)
        if not cookie_secure or hsts < 31536000:
            add("WARN", "HTTPS_HEADERS", "SESSION/CSRF_COOKIE_SECURE または SECURE_HSTS_SECONDS の設定を確認してください。")
        else:
            add("PASS", "HTTPS_HEADERS", "HTTPS 強制・Secure Cookie・HSTS(1年以上)が有効です。")

    return results


class Command(BaseCommand):
    help = "本番ローンチ前の必須設定・マイグレーション・決済・セキュリティをオフラインで一括診断します。"

    def add_arguments(self, parser):
        parser.add_argument(
            "--strict",
            action="store_true",
            help="WARN が1件以上ある場合も非0終了（CommandError）にします。",
        )

    def handle(self, *args, **options):
        strict = bool(options.get("strict"))
        results = evaluate_production_readiness()

        counts = {"PASS": 0, "WARN": 0, "FAIL": 0}
        for item in results:
            counts[item.level] += 1
            line = f"[{item.level}] ({item.category}) {item.message}"
            if item.level == "FAIL":
                self.stdout.write(self.style.ERROR(line))
            elif item.level == "WARN":
                self.stdout.write(self.style.WARNING(line))
            else:
                self.stdout.write(self.style.SUCCESS(line))

        summary = f"診断完了: PASS={counts['PASS']} / WARN={counts['WARN']} / FAIL={counts['FAIL']}"
        self.stdout.write(summary)

        if counts["FAIL"] > 0:
            raise CommandError(f"本番準備チェックに失敗しました（FAIL={counts['FAIL']}件）。")
        if strict and counts["WARN"] > 0:
            raise CommandError(f"--strict モードで警告が検出されました（WARN={counts['WARN']}件）。")
