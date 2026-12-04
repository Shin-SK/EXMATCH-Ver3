from django.db import migrations


DEFAULT_TEMPLATES = {
    "notify_like": ("いいねが届きました", "EXMATCHで新しいいいねが届きました。アプリでご確認ください。"),
    "notify_match": ("マッチが成立しました", "EXMATCHでマッチが成立しました。アプリでご確認ください。"),
    "notify_message": ("新しいメッセージが届きました", "新しいメッセージがあります。本文はアプリでご確認ください。"),
    "id_doc_uploaded": ("本人確認書類を受け付けました", "本人確認書類を受け付けました。審査状況はアプリでご確認ください。"),
    "id_doc_verified": ("本人確認が完了しました", "本人確認が完了しました。アプリでご確認ください。"),
    "verification_uploaded": ("本人確認書類を受け付けました", "書類を受け付けました。審査状況はアプリでご確認ください。"),
    "verification_approved": ("提出書類を承認しました", "書類を承認しました。アプリでご確認ください。"),
    "verification_rejected": ("提出書類をご確認ください", "提出書類を差し戻しました。アプリで確認し、必要に応じて再提出してください。"),
    "report_submitted": ("通報を受け付けました", "通報を受け付けました。運営が内容を確認します。"),
}


def seed_templates(apps, schema_editor):
    templates = apps.get_model("post_office", "EmailTemplate").objects.using(schema_editor.connection.alias)
    for name, (subject, content) in DEFAULT_TEMPLATES.items():
        templates.get_or_create(name=name, language="", defaults={"subject": f"【EXMATCH】{subject}", "content": content})


class Migration(migrations.Migration):
    dependencies = [
        ("notifications", "0001_initial"),
        ("post_office", "0011_models_help_text"),
    ]
    operations = [migrations.RunPython(seed_templates, migrations.RunPython.noop)]
