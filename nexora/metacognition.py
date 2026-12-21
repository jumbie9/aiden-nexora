"""Observable operational self-model and bounded learning-goal scheduler.

No new inference calls, network requests, raw chat content, source-code changes,
or permission changes. A completed measurement is not mastery or consciousness.
"""
import json
import re
import threading
import time

from . import cognition, config, discovery, languages, proficiency, research, runtime_mode, store

LOCK = threading.RLock()
REVIEW_SECONDS = 30 * 60
HISTORY_LIMIT = 100
DEFAULT_ORDER = ("language", "discovery", "assessment")
GOALS = {
    "assessment": ("Measure competency", "Complete one additional fixed-answer diagnostic.", "assessed"),
    "discovery": ("Evaluate evidence retrieval", "Resolve one additional public research forecast.", "forecasts"),
    "language": ("Expand language reference coverage", "Index additional human and computer language references in mixed batches; at least one new index meets the review target.", "indexed"),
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
    """Prioritize lane startup only; enabled learning lanes then schedule independently."""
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


def describe(section="overview"):
    s = status()
    obs, goal, review = s["observation"], s["goal"], s["last_review"]
    if section == "consciousness":
        return ("I have no demonstrated consciousness or subjective awareness. I can monitor my own "
                "operational state, select bounded learning goals and review recorded outcomes, "
                "but these are computational processes, not subjective experience. "
                "I can describe what the system has actually recorded without claiming feelings.")
    if section == "goal":
        if not goal:
            return ("I do not have an active learning goal recorded. " +
                    ("My workspace is active, but no eligible learning goal has been selected yet."
                     if s["enabled"] else "My cognitive workspace is currently paused."))
        prefix = "My current learning goal is " if s["enabled"] else "My last recorded learning goal was "
        measured = (f" My last measured value was {obs[goal['metric']]}." if obs else "")
        return (prefix + goal["title"].lower() + ". " + goal["plan"] +
                f" I started at {goal['baseline']} and am targeting {goal['target']}." + measured +
                (" The workspace is paused." if not s["enabled"] else
                 " I will review the recorded outcome and rotate to another eligible goal when appropriate. This is a monitoring target, not a limit; other enabled learning lanes continue independently."))
    if section == "reflections":
        if not s["history"]:
            return ("I have not recorded any completed goal reviews yet. "
                    "I can report a reflection after observing progress, a blocked goal, "
                    "a reset, or an interval without progress.")
        prefix = "Here are my most recent recorded goal reviews"
        if not s["enabled"]:
            prefix += " (workspace paused)"
        lines = [prefix + ":"]
        for r in s["history"][:4]:
            lines.append(f"- {r['title']}: {r['outcome']}. "
                         f"Measured {r['baseline']} to {r['observed']} (target {r['target']}). "
                         f"{r['reason']} [{r['at']}]")
        lines.append("These are recorded reviews of measurable outcomes, not invented thoughts.")
        return "\n".join(lines)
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

# Explicit, anchored status questions only; ordinary questions about a topic still
# use the normal chat path. These reports work even with web access disabled.
_SECTIONS = {
    "overview": {"show your self model", "show your self-model", "what is your internal state",
                 "show metacognitive status", "show your self awareness", "describe your self model"},
    "goal": {"what are your goals", "what is your goal", "what is your current goal",
             "what are your current goals", "show your goals", "show your current goal",
             "what is your learning goal", "show your learning goals"},
    "reflections": {"show your reflections", "show your recent reflections", "what are your reflections",
                    "show your reflection history", "what have you reflected on",
                    "what was your last reflection"},
    "consciousness": {"are you conscious", "are you self aware", "are you self-aware",
                      "do you have consciousness", "do you have subjective experience"},
    "learning": {"what have you learned", "what did you learn", "show your learning progress",
                 "show independent learning", "show independent learning progress",
                 "show your independent learning progress", "what have you learned independently",
                 "what did you learn independently", "what have you learned on your own",
                 "what did you learn on your own", "what have you learned so far",
                 "what have you learned autonomously", "what have you learned by yourself"},
}


def question_section(question):
    norm = " ".join(question.casefold().split()).strip(" .?!")
    norm = re.sub(r"^please ", "", norm)
    norm = re.sub(r" please$", "", norm)
    for section, variants in _SECTIONS.items():
        if norm in variants:
            return section
    # Support a few natural qualifiers without capturing "what have you learned about X?"
    if re.fullmatch(r"what (?:have you learned|did you learn) (?:independently|on your own|by yourself|autonomously)(?: so far)?", norm):
        return "learning"
    return None


def learning_report():
    """Report recent actual indexed subjects and stored references, without new inference."""
    with store.connect() as db:
        topics = [dict(row) for row in db.execute(
            "SELECT title,documents FROM discovered_topics WHERE state='learned' "
            "ORDER BY attempted DESC,key LIMIT 4")]
        total_topics = db.execute(
            "SELECT COUNT(*) FROM discovered_topics WHERE state='learned'").fetchone()[0]
        curriculum = [dict(row) for row in db.execute(
            "SELECT name,kind,url,excerpt FROM language_curriculum WHERE state='indexed' "
            "ORDER BY updated DESC,id LIMIT 4")]
        total_indexed, catalog = db.execute(
            "SELECT COALESCE(SUM(CASE WHEN state='indexed' THEN 1 ELSE 0 END),0),COUNT(*) "
            "FROM language_curriculum").fetchone()
        knowledge_total = db.execute("SELECT COUNT(*) FROM knowledge").fetchone()[0]
        documents = []
        for topic in topics:
            documents.extend(dict(row) for row in db.execute(
                "SELECT url,title,body,publisher FROM knowledge WHERE topic=? ORDER BY at DESC,url LIMIT 2",
                (topic["title"],)))
        for lesson in curriculum:
            if lesson["url"] and lesson["excerpt"]:
                documents.append({"url": lesson["url"], "title": lesson["name"] + " (language reference)",
                                  "body": lesson["excerpt"], "publisher": "Wikipedia"})
    assessment = proficiency.status()
    from . import autonomy, study
    directed = study.status()
    ranking = autonomy.status()
    parts = ["Here is what I have recorded from independent study so far.",
             f"Public-topic discovery is {'active' if discovery.enabled() else 'paused or disabled'}; "
             f"language study is {'active' if languages.enabled() else 'paused or disabled'}."]
    if directed["total"]:
        parts.append(f"Directed public study: {directed['total']} requested subjects with {directed['evidence_records']} saved source records. Ask to show my study topics or show study notes on a topic.")
    if topics:
        listed = "; ".join(f"{t['title']} ({t['documents']} sources recorded)" for t in topics)
        parts.append(f"I have indexed evidence for {total_topics:,} public subjects. Recent subjects: {listed}.")
    else:
        parts.append("I have not yet recorded a successfully indexed independent research subject.")
    if curriculum:
        listed = "; ".join(f"{x['name']} ({'human language' if x['kind']=='human' else 'computer language or notation'})"
                           for x in curriculum)
        parts.append(f"I have indexed {total_indexed:,} of {catalog:,} language reference targets. Recent references: {listed}.")
    else:
        parts.append(f"I have {catalog:,} language reference targets, but no indexed language references yet.")
    size,parallel=languages.batch_limits()
    parts.append(f"My language curriculum now studies up to {size} distinct targets per round with up to {parallel} concurrent reference fetches. Public discovery and model diagnostics follow independent schedules.")
    parts.append(f"My selected model has passed {assessment['passed']} of {assessment['completed']} completed "
                 f"diagnostic samples; {assessment['failed']} failed and {assessment['unavailable']} were unavailable.")
    parts.append(f"Automatic retrieval-ranking improvement is {'active' if ranking['enabled'] else 'off'}. "
                 f"Library training/validation pairs: {ranking['library_training_pairs']}/"
                 f"{ranking['library_validation_pairs']}. These are retrieval signals.")
    parts.append(f"My total searchable library contains {knowledge_total:,} stored source records, including "
                 "material obtained by other research tools. Searchable references are not newly trained model "
                 "weights, verified facts, or proof of language mastery.")
    sources = [{"id": i+1, "title": row["title"], "url": row["url"], "publisher": row["publisher"],
                "origin": "stored reference"} for i,row in enumerate(research.evidence(documents)[:6])]
    return "\n\n".join(parts), sources
