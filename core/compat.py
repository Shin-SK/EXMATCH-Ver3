# core/compat.py
"""
相性スコア計算ユーティリティ。
運営が管理画面で定義した「グローバル採点ルール（MatchingRule リスト）」と
候補者プロフィールを照合してスコアを算出する。
"""
from core.models import Block


def _matches(candidate_val: str, desired_val: str, match_type: str) -> bool:
    """候補者の値と希望値が条件に合致するか判定する。"""
    if match_type == "eq":
        return candidate_val == desired_val
    elif match_type == "contains":
        return desired_val in candidate_val
    return False


def score_candidate(viewer_profile, candidate_profile, rules, *, skip_block_check=False) -> dict:
    """
    グローバル採点ルール rules に対して candidate_profile の相性スコアを計算する。

    引数:
        viewer_profile   : UserProfile（閲覧者）
        candidate_profile: UserProfile（候補者）
        rules            : MatchingRule のイテラブル（enabled=True かつ desired_value 非空のみ渡す想定）
        skip_block_check : 呼び出し元で既に双方向ブロック除外済みなら True（一覧時の 2N クエリ回避）

    返却形式:
    {
        "eligible": bool,
        "score": int,
        "reasons": [{"label": str, "detail": str, "points": int}, ...]
    }
    """
    _ineligible = {"eligible": False, "score": 0, "reasons": []}

    # 1) ブロック関係（双方向）
    if not skip_block_check:
        if Block.objects.filter(
            blocker=viewer_profile.user, blocked=candidate_profile.user
        ).exists():
            return _ineligible
        if Block.objects.filter(
            blocker=candidate_profile.user, blocked=viewer_profile.user
        ).exists():
            return _ineligible

    # 2) 性指向フォールバック（ProfilesAPI と同等）
    my_sexual_pref = getattr(viewer_profile, "sexual_object_pref", None)
    if my_sexual_pref and candidate_profile.gender != my_sexual_pref:
        return _ineligible

    # 3) mode="must" ルール評価（1つでも不一致なら除外）
    custom_vals = candidate_profile.custom_values
    rules = list(rules)

    for rule in rules:
        if rule.mode == "must":
            candidate_val = custom_vals.get(rule.field.field_key, "")
            if not _matches(candidate_val, rule.desired_value, rule.match_type):
                return _ineligible

    # eligible 確定 → bonus 加点
    score = 0
    reasons = []
    for rule in rules:
        if rule.mode == "bonus":
            candidate_val = custom_vals.get(rule.field.field_key, "")
            if _matches(candidate_val, rule.desired_value, rule.match_type):
                score += rule.weight
                reasons.append({
                    "label": rule.field.field_label,
                    "detail": "一致",
                    "points": rule.weight,
                })

    # points 降順で上位3件のみ返す
    reasons.sort(key=lambda r: r["points"], reverse=True)
    reasons = reasons[:3]

    return {"eligible": True, "score": score, "reasons": reasons}


def load_global_rules(create=False):
    """
    グローバル採点ルール（有効かつ desired_value 非空）を返す。
    create=False の場合は GET 時に DB 書き込みを発生させない（ルールセット未作成なら []）。
    """
    from core.models import MatchingRuleSet

    if create:
        ruleset, _ = MatchingRuleSet.objects.get_or_create(
            name="default", defaults={"is_active": True}
        )
    else:
        ruleset = MatchingRuleSet.objects.filter(name="default").first()
        if ruleset is None:
            return []
    if not ruleset.is_active:
        return []
    return list(
        ruleset.rules
        .filter(enabled=True, field__category="normal")
        .exclude(desired_value="")
        .select_related("field")
    )


def compat_percent(score, rules):
    """
    bonus ルールの満点（weight 合計）に対する達成率を 0〜100 の int で返す。
    bonus ルールが無い（満点 0）場合は算出不能として None。
    """
    max_points = sum(rule.weight for rule in rules if rule.mode == "bonus")
    if max_points <= 0:
        return None
    return max(0, min(100, round(score * 100 / max_points)))


def compat_summary(viewer_profile, candidate_profile, rules) -> dict:
    """
    プロフィール詳細向けの相性サマリー（score_candidate を再利用）。
    返却: {"compat_score": int(0-100) | None, "compat_reasons": [str, ...最大3件]}
    - 自分自身・対象外（must 不一致/性指向不一致/ブロック）・bonus ルール無し → score は None
    """
    empty = {"compat_score": None, "compat_reasons": []}
    if viewer_profile.user_id == candidate_profile.user_id:
        return empty
    rules = list(rules)
    result = score_candidate(viewer_profile, candidate_profile, rules)
    if not result["eligible"]:
        return empty
    return {
        "compat_score": compat_percent(result["score"], rules),
        "compat_reasons": [reason["label"] for reason in result["reasons"]],
    }
