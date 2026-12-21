"""Observable operational self-model and bounded learning-goal scheduler.

No new inference calls, network requests, raw chat content, source-code changes,
or permission changes. A completed measurement is not mastery or consciousness.
"""
import json
import threading
import time

from . import cognition, config, discovery, languages, proficiency, runtime_mode, store

LOCK = threading.RLock()
REVIEW_SECONDS = 30 * 60
HISTORY_LIMIT = 100
DEFAULT_ORDER = ("language", "discovery", "assessment")
GOALS = {
    "assessment": ("Measure competency", "Complete one additional fixed-answer diagnostic.", "assessed"),
    "discovery": ("Evaluate evidence retrieval", "Resolve one additional public research forecast.", "forecasts"),
    "language": ("Expand language reference coverage", "Index one additional language reference.", "indexed"),
}


def init():
    with store.connect() as db:
        db.execute("""CREATE TABLE IF NOT EXISTS metacognitive_state(
            id INTEGER PRIMARY KEY CHECK(id=1), data TEXT NOT NULL
        )""")


def _empty():
    return {"observation": None, "goal": None, "last_review": None,
            "history": [], "last_selected": {}, "selection_count": 0}


def read():
    with LOCK, store.connect() as db:
        row = db.execute("SELECT data FROM metacognitive_state WHERE id=1").fetchone()
    return {**_empty(), **json.loads(row[0])} if row else _empty()


def _save(state):
    with store.connect() as db:
        db.execute("INSERT OR REPLACE INTO metacognitive_state(id,data) VALUES (1,?)",
                   (json.dumps(state, ensure_ascii=False),))


def measure():
    """Read existing local counters and configured metadata; perform no inference."""
    backend = runtime_mode.status()
    assessment = proficiency.status()
    counts = languages.counts()
    indexed = sum(row["indexed"] for row in counts.values())
    catalog = sum(sum(row.values()) for row in counts.values())
    remaining = max(0, assessment["daily_limit"] - assessment["daily_used"])
    with store.connect() as db:
        knowledge = db.execute("SELECT COUNT(*) FROM knowledge").fetchone()[0]
        forecasts, successes = db.execute(
            "SELECT COALESCE(SUM(trials),0),COALESCE(SUM(successes),0) FROM cognitive_origin_stats"
        ).fetchone()
    return {
        "at": store.now(), "provider": backend["provider"], "model": backend["model"],
        "assessment_model": assessment["model"], "profile": config.PROFILE,
        "storage": config.STORAGE_MODE, "knowledge": knowledge,
        "indexed": indexed, "catalog": catalog, "assessed": assessment["completed"],
        "cases": assessment["cases"], "passed": assessment["passed"],
        "failed": assessment["failed"], "unavailable": assessment["unavailable"],
        "forecasts": forecasts, "retrieval_successes": successes,
        "assessment_budget_remaining": remaining,
        "eligible": {
            "language": bool(languages.enabled() and indexed < catalog),
            "assessment": bool(assessment["enabled"] and remaining > 0
                               and assessment["completed"] < assessment["cases"]),
            "discovery": bool(discovery.enabled()),
        },
    }


def _identity(obs):
    return (obs.get("provider"), obs.get("model"), obs.get("assessment_model"))


def _choose(state, obs, now):
    """Favor unselected/least recently selected eligible workers; gaps break ties."""
    gaps = {
        "assessment": 1 - obs["assessed"] / max(1, obs["cases"]),
        "discovery": 1 / (1 + obs["forecasts"]),
        "language": 1 - obs["indexed"] / max(1, obs["catalog"]),
    }
    eligible = [k for k in GOALS if obs["eligible"].get(k, False)]
    if not eligible:
        return None
    last = state["last_selected"]
    key = min(eligible, key=lambda k: (last.get(k, 0), -gaps[k], list(GOALS).index(k)))
    title, plan, metric = GOALS[key]
    state["selection_count"] += 1
    last[key] = state["selection_count"]
    return {"key": key, "title": title, "plan": plan, "metric": metric,
            "baseline": obs[metric], "target": obs[metric] + 1, "started": now,
            "model_identity": list(_identity(obs))}


def _review(goal, obs, now):
    metric = goal["metric"]
    value = obs[metric]
    if value < goal["baseline"] or (goal["key"] == "assessment" and
                                     goal.get("model_identity") != list(_identity(obs))):
        outcome, reason = "reset", "The counter or assessment model changed; no progress attributed."
    elif value >= goal["target"]:
        outcome = "progress observed"
        reason = {
            "assessment": "An assessment was completed, not proof of correctness or fluency.",
            "language": "A reference was indexed, not proof of language mastery.",
            "discovery": "A forecast was resolved, not proof that retrieved claims are true.",
        }[goal["key"]]
    elif not obs["eligible"].get(goal["key"], False):
        outcome, reason = "blocked", "The configured worker or its remaining budget is unavailable."
    elif now - goal["started"] >= REVIEW_SECONDS:
        outcome, reason = "no progress", "No target increase was observed within the review interval."
    else:
        return None
    return {"at": obs["at"], "key": goal["key"], "title": goal["title"], "outcome": outcome,
            "baseline": goal["baseline"], "observed": value, "target": goal["target"], "reason": reason}


def _view(state, enabled):
    return {"enabled": bool(enabled), "status": "active" if enabled else "paused",
            "observation": state["observation"], "goal": state["goal"],
            "last_review": state["last_review"], "history": state["history"][:12]}


def tick(now=None):
    """Collect one observation and review/select a goal; never execute the goal."""
    now = time.time() if now is None else now
    with LOCK:
        state = read()
        if not cognition.enabled():
            return _view(state, False)
        obs = measure()
        # A pause during measurement must not save a new observation.
        if not cognition.enabled():
            return _view(state, False)
        goal = state["goal"]
        if goal:
            review = _review(goal, obs, now)
            if review:
                state["last_review"] = review
                state["history"] = ([review] + state["history"])[:HISTORY_LIMIT]
                goal = None
        if goal is None:
            goal = _choose(state, obs, now)
        state["observation"] = obs
        state["goal"] = goal
        _save(state)
        return _view(state, True)


def status():
    return _view(read(), cognition.enabled())


def worker_order():
    """Change scheduling order only; each existing worker still checks eligibility."""
    order = list(DEFAULT_ORDER)
    if not cognition.enabled():
        return order
    goal = read()["goal"]
    if goal and goal["key"] in order:
        order.remove(goal["key"])
        order.insert(0, goal["key"])
    return order


def context():
    if not cognition.enabled():
        return {}
    state = read()
    return {"observation": state["observation"], "goal": state["goal"],
            "last_review": state["last_review"],
            "note": "Measured application counters, not proof of consciousness, fluency or accuracy."}


def describe():
    s = status()
    obs, goal, review = s["observation"], s["goal"], s["last_review"]
    parts = ["My operational self-model is " + ("active." if s["enabled"] else "paused.")]
    if obs:
        parts.append(f"Last measured: {obs['at']}. Indexed {obs['indexed']}/{obs['catalog']} language references; "
                     f"{obs['passed']}/{obs['assessed']} completed assessments passed; "
                     f"{obs['forecasts']} research forecasts resolved, {obs['retrieval_successes']} retrieved evidence.")
    else:
        parts.append("No observation has been recorded yet.")
    if goal:
        parts.append(f"Recorded goal: {goal['title']}. {goal['plan']} Baseline {goal['baseline']}; target {goal['target']}.")
    else:
        parts.append("No eligible goal is recorded.")
    if review:
        parts.append(f"Latest reflection: {review['outcome']}. {review['reason']}")
    parts.append("These are operational measurements, not subjective experience. They do not establish consciousness.")
    return " ".join(parts)
